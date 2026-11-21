#!/usr/bin/env python3
"""Export complete, replayable TraceLab session structures.

The public TraceLab database does not contain prompt or tool-result text.  This
export therefore preserves round/token shapes and the complete public tool
timeline, while declaring that replay content must be synthesized to the
recorded token lengths.
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb


HUMAN_TOOLS = ("askuserquestion", "request_user_input")


ROUND_FIELDS = (
    "round_pk",
    "ingest_seq",
    "provider",
    "project",
    "session_id",
    "session_file",
    "round_index",
    "round_id",
    "model",
    "input_tokens_total",
    "prefix_tokens",
    "newly_append_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "current_input_event_count",
    "current_user_message_count",
    "current_tool_result_count",
    "current_user_message_chars",
    "current_tool_result_chars",
    "current_input_chars",
    "first_input_event_type",
)

TOOL_FIELDS = (
    "tool_index",
    "tool_name",
    "tool_call_id",
    "emitted_at",
    "result_at",
    "tool_wall_latency_ms",
    "tool_internal_latency_ms",
    "is_error",
    "input_chars",
    "result_chars",
)

TIMING_FIELDS = (
    "event_index",
    "event_type",
    "source",
    "timestamp",
    "tool_call_id",
    "tool_index",
    "tool_name",
    "is_error",
    "result_chars",
    "content_chars",
)


def as_iso(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat(timespec="milliseconds")
    return value


def elapsed_ms(value: datetime | None, origin: datetime | None) -> float | None:
    if value is None or origin is None:
        return None
    return round((value - origin).total_seconds() * 1000.0, 3)


def query_session_ids(
    connection: duckdb.DuckDBPyConnection,
    *,
    min_pause_ms: int,
    max_pause_ms: int,
    max_context_tokens: int,
    require_resume: bool,
) -> tuple[list[str], int]:
    """Return eligible session ids and the pre-resume-filter population size."""
    rows = connection.execute(
        """
        WITH round_pause AS (
            SELECT
                tc.round_pk,
                epoch_ms(max(tc.result_at) - min(tc.emitted_at)) AS pause_ms,
                max(
                    CASE WHEN lower(tc.tool_name) IN (?, ?) THEN 1 ELSE 0 END
                ) AS has_human_tool
            FROM tool_calls AS tc
            GROUP BY tc.round_pk
        ), ordered AS (
            SELECT
                r.session_id,
                r.input_tokens_total,
                r.output_tokens,
                row_number() OVER (
                    PARTITION BY r.session_id
                    ORDER BY r.round_index, r.ingest_seq
                ) AS session_position,
                count(*) OVER (PARTITION BY r.session_id) AS session_rounds,
                p.pause_ms,
                p.has_human_tool
            FROM rounds AS r
            LEFT JOIN round_pause AS p USING (round_pk)
            WHERE r.session_id IS NOT NULL AND r.session_id <> ''
        ), populations AS (
            SELECT
                session_id,
                max(input_tokens_total) AS max_context_tokens,
                max(input_tokens_total + greatest(coalesce(output_tokens, 0), 1))
                    AS max_sequence_tokens,
                max(
                    CASE
                        WHEN has_human_tool = 0
                         AND pause_ms > ? AND pause_ms <= ?
                        THEN 1 ELSE 0
                    END
                ) AS has_long_pause,
                max(
                    CASE
                        WHEN session_position < session_rounds
                         AND has_human_tool = 0
                         AND pause_ms > ? AND pause_ms <= ?
                        THEN 1 ELSE 0
                    END
                ) AS has_resumable_long_pause
            FROM ordered
            GROUP BY session_id
        )
        SELECT session_id, has_resumable_long_pause
        FROM populations
        WHERE max_sequence_tokens <= ? AND has_long_pause = 1
        ORDER BY session_id
        """,
        [
            *HUMAN_TOOLS,
            min_pause_ms,
            max_pause_ms,
            min_pause_ms,
            max_pause_ms,
            max_context_tokens,
        ],
    ).fetchall()
    full_population = len(rows)
    if require_resume:
        return [session_id for session_id, resumable in rows if resumable], full_population
    return [session_id for session_id, _ in rows], full_population


def fetch_dicts(
    connection: duckdb.DuckDBPyConnection,
    query: str,
    params: list[Any],
) -> list[dict[str, Any]]:
    result = connection.execute(query, params)
    columns = [column[0] for column in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def export_session(
    connection: duckdb.DuckDBPyConnection,
    session_id: str,
    *,
    min_pause_ms: int,
    max_pause_ms: int,
) -> dict[str, Any]:
    rounds = fetch_dicts(
        connection,
        f"SELECT {', '.join(ROUND_FIELDS)} FROM rounds "
        "WHERE session_id = ? ORDER BY round_index, ingest_seq",
        [session_id],
    )
    exported_rounds = []
    for position, round_row in enumerate(rounds):
        round_pk = int(round_row["round_pk"])
        tools = fetch_dicts(
            connection,
            f"SELECT {', '.join(TOOL_FIELDS)} FROM tool_calls "
            "WHERE round_pk = ? ORDER BY tool_index",
            [round_pk],
        )
        timing_events = fetch_dicts(
            connection,
            f"SELECT {', '.join(TIMING_FIELDS)} FROM timing_events "
            "WHERE round_pk = ? ORDER BY event_index",
            [round_pk],
        )

        emitted = [tool["emitted_at"] for tool in tools if tool["emitted_at"]]
        results = [tool["result_at"] for tool in tools if tool["result_at"]]
        phase_start = min(emitted) if emitted else None
        phase_end = max(results) if results else None
        phase_span_ms = elapsed_ms(phase_end, phase_start)

        exported_tools = []
        for tool in tools:
            exported_tools.append(
                {
                    **{key: as_iso(tool[key]) for key in TOOL_FIELDS},
                    "emitted_offset_ms": elapsed_ms(tool["emitted_at"], phase_start),
                    "result_offset_ms": elapsed_ms(tool["result_at"], phase_start),
                }
            )

        prefix_tokens = int(round_row["prefix_tokens"] or 0)
        append_tokens = int(round_row["newly_append_tokens"] or 0)
        input_tokens = int(round_row["input_tokens_total"] or 0)
        if prefix_tokens + append_tokens != input_tokens:
            raise ValueError(
                f"round {round_pk}: prefix + append != total input tokens"
            )

        has_human_tool = any(
            str(tool["tool_name"]).lower() in HUMAN_TOOLS for tool in tools
        )
        has_next_round = position + 1 < len(rounds)
        is_long_pause = bool(
            phase_span_ms is not None
            and min_pause_ms < phase_span_ms <= max_pause_ms
            and not has_human_tool
        )
        exported_rounds.append(
            {
                **{key: as_iso(round_row[key]) for key in ROUND_FIELDS},
                "session_position": position,
                "has_next_round": has_next_round,
                "tool_phase": {
                    "start_at": as_iso(phase_start),
                    "end_at": as_iso(phase_end),
                    "span_ms": phase_span_ms,
                    "has_human_tool": has_human_tool,
                    "is_long_pause": is_long_pause,
                    "is_resumable_long_pause": is_long_pause and has_next_round,
                },
                "tools": exported_tools,
                "timing_events": [
                    {key: as_iso(event[key]) for key in TIMING_FIELDS}
                    for event in timing_events
                ],
                "synthetic_replay": {
                    "prefix_tokens": prefix_tokens,
                    "append_tokens": append_tokens,
                    "prompt_tokens": input_tokens,
                    "decode_tokens": max(int(round_row["output_tokens"] or 0), 1),
                    "content": "deterministic synthetic tokens generated at replay time",
                },
            }
        )

    return {
        "session_id": session_id,
        "provider": rounds[0]["provider"],
        "model": rounds[0]["model"],
        "round_count": len(exported_rounds),
        "tool_call_count": sum(len(row["tools"]) for row in exported_rounds),
        "max_context_tokens": max(
            int(row["input_tokens_total"] or 0) for row in exported_rounds
        ),
        "max_sequence_tokens": max(
            int(row["input_tokens_total"] or 0)
            + max(int(row["output_tokens"] or 0), 1)
            for row in exported_rounds
        ),
        "resumable_long_pause_count": sum(
            bool(row["tool_phase"]["is_resumable_long_pause"])
            for row in exported_rounds
        ),
        "rounds": exported_rounds,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--sample-size", type=int, default=10)
    parser.add_argument("--sample-seed", type=int, default=42)
    parser.add_argument("--min-pause-seconds", type=float, default=10.0)
    parser.add_argument("--max-pause-seconds", type=float, default=3600.0)
    parser.add_argument("--max-context-tokens", type=int, default=32768)
    parser.add_argument(
        "--require-resume",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Require a qualifying long pause before a later round.",
    )
    args = parser.parse_args()

    if args.sample_size <= 0:
        parser.error("--sample-size must be positive")
    min_pause_ms = int(args.min_pause_seconds * 1000)
    max_pause_ms = int(args.max_pause_seconds * 1000)

    with duckdb.connect(str(args.db), read_only=True) as connection:
        eligible, pre_resume_population = query_session_ids(
            connection,
            min_pause_ms=min_pause_ms,
            max_pause_ms=max_pause_ms,
            max_context_tokens=args.max_context_tokens,
            require_resume=args.require_resume,
        )
        if len(eligible) < args.sample_size:
            raise ValueError(
                f"requested {args.sample_size} sessions but only {len(eligible)} qualify"
            )
        selected_ids = random.Random(args.sample_seed).sample(
            sorted(eligible), args.sample_size
        )
        sessions = [
            export_session(
                connection,
                session_id,
                min_pause_ms=min_pause_ms,
                max_pause_ms=max_pause_ms,
            )
            for session_id in selected_ids
        ]

    payload = {
        "schema_version": "toolkv.tracelab-trajectories.v1",
        "source_database": str(args.db.resolve()),
        "selection": {
            "sample_seed": args.sample_seed,
            "sample_method": "python random.Random(seed).sample(sorted(session_ids), n)",
            "sample_size": args.sample_size,
            "minimum_pause_seconds_exclusive": args.min_pause_seconds,
            "maximum_pause_seconds_inclusive": args.max_pause_seconds,
            "excluded_human_tools": list(HUMAN_TOOLS),
            "maximum_sequence_tokens": args.max_context_tokens,
            "sequence_length_definition": "input_tokens_total + max(output_tokens, 1)",
            "require_later_round_after_long_pause": args.require_resume,
            "population_before_resume_requirement": pre_resume_population,
            "eligible_population": len(eligible),
        },
        "replay_contract": {
            "round_order": "round_index, then ingest_seq",
            "child_join_key": "round_pk",
            "tool_parallelism": (
                "schedule each tool at emitted_offset_ms and complete it at "
                "result_offset_ms"
            ),
            "synthetic_content": (
                "generate deterministic, session-private token sequences matching each "
                "round's prefix_tokens and newly_append_tokens"
            ),
            "raw_text_available": False,
        },
        "summary": {
            "sessions": len(sessions),
            "rounds": sum(session["round_count"] for session in sessions),
            "tool_calls": sum(session["tool_call_count"] for session in sessions),
            "resumable_long_pauses": sum(
                session["resumable_long_pause_count"] for session in sessions
            ),
        },
        "sessions": sessions,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(json.dumps(payload["selection"], indent=2, sort_keys=True))
    print(json.dumps(payload["summary"], indent=2, sort_keys=True))
    print(f"saved {args.output}")


if __name__ == "__main__":
    main()
