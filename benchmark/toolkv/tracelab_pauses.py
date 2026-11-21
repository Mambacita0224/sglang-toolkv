#!/usr/bin/env python3
"""Reproduce the ToolKV pause statistic from TraceLab v0.0.1.

A pause is one LLM round containing at least one tool call.  Its wall time is
measured from the earliest tool emission to the latest tool result so parallel
tool calls count as one agent pause.  Human-interaction rounds and pauses over
one hour are excluded.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb


HUMAN_TOOLS = ("askuserquestion", "request_user_input")


QUERY = """
WITH pauses AS (
    SELECT
        tc.round_pk,
        epoch_ms(max(tc.result_at) - min(tc.emitted_at)) AS pause_ms,
        max(
            CASE
                WHEN lower(tc.tool_name) IN (?, ?) THEN 1
                ELSE 0
            END
        ) AS has_human_tool
    FROM tool_calls AS tc
    GROUP BY tc.round_pk
), filtered AS (
    SELECT
        p.round_pk,
        p.pause_ms,
        greatest(
            coalesce(r.input_tokens_total, 0) + coalesce(r.output_tokens, 0),
            0
        ) AS kv_tokens
    FROM pauses AS p
    JOIN rounds AS r USING (round_pk)
    WHERE p.has_human_tool = 0
      AND p.pause_ms <= ?
)
SELECT
    count(*) AS pauses,
    count(*) FILTER (WHERE pause_ms > 0) AS positive_pauses,
    count(*) FILTER (WHERE pause_ms > ?) AS long_pauses,
    100.0 * count(*) FILTER (WHERE pause_ms > ?) / count(*)
        AS long_pause_count_pct,
    100.0 * sum(pause_ms) FILTER (WHERE pause_ms > ?) / sum(pause_ms)
        AS long_pause_time_pct,
    100.0 * sum(pause_ms * kv_tokens) FILTER (WHERE pause_ms > ?)
        / sum(pause_ms * kv_tokens) AS long_pause_kv_memory_time_pct,
    quantile_cont(pause_ms / 1000.0, 0.50) AS pause_p50_s,
    quantile_cont(pause_ms / 1000.0, 0.90) AS pause_p90_s,
    quantile_cont(pause_ms / 1000.0, 0.99) AS pause_p99_s
FROM filtered
"""

SAMPLE_QUERY = """
WITH pauses AS (
    SELECT
        tc.round_pk,
        epoch_ms(max(tc.result_at) - min(tc.emitted_at)) AS pause_ms,
        max(
            CASE
                WHEN lower(tc.tool_name) IN (?, ?) THEN 1
                ELSE 0
            END
        ) AS has_human_tool
    FROM tool_calls AS tc
    GROUP BY tc.round_pk
)
SELECT
    p.round_pk,
    p.pause_ms / 1000.0 AS pause_seconds,
    greatest(
        coalesce(r.input_tokens_total, 0) + coalesce(r.output_tokens, 0),
        0
    ) AS recorded_context_tokens
FROM pauses AS p
JOIN rounds AS r USING (round_pk)
WHERE p.has_human_tool = 0
  AND p.pause_ms > ?
  AND p.pause_ms <= ?
ORDER BY hash(p.round_pk, ?)
LIMIT ?
"""


def analyze(db_path: Path, long_seconds: float, max_seconds: float) -> dict:
    long_ms = int(long_seconds * 1000)
    max_ms = int(max_seconds * 1000)
    with duckdb.connect(str(db_path), read_only=True) as connection:
        row = connection.execute(
            QUERY,
            [*HUMAN_TOOLS, max_ms, long_ms, long_ms, long_ms, long_ms],
        ).fetchone()
        columns = [column[0] for column in connection.description]
    result = dict(zip(columns, row))
    result.update(
        database=str(db_path),
        pause_definition="earliest tool emission to latest tool result in one LLM round",
        excluded_human_tools=list(HUMAN_TOOLS),
        long_threshold_seconds=long_seconds,
        maximum_pause_seconds=max_seconds,
        kv_memory_time_proxy="(input_tokens_total + output_tokens) * pause_seconds",
    )
    return result


def sample_pauses(
    db_path: Path,
    long_seconds: float,
    max_seconds: float,
    sample_size: int,
    seed: int,
) -> list[dict]:
    with duckdb.connect(str(db_path), read_only=True) as connection:
        rows = connection.execute(
            SAMPLE_QUERY,
            [
                *HUMAN_TOOLS,
                int(long_seconds * 1000),
                int(max_seconds * 1000),
                seed,
                sample_size,
            ],
        ).fetchall()
        columns = [column[0] for column in connection.description]
    return [dict(zip(columns, row)) for row in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--long-seconds", type=float, default=10.0)
    parser.add_argument("--max-seconds", type=float, default=3600.0)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sample-size", type=int, default=0)
    parser.add_argument("--sample-seed", type=int, default=42)
    parser.add_argument("--sample-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.db, args.long_seconds, args.max_seconds)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    print(rendered, end="")
    if args.sample_size:
        if args.sample_output is None:
            parser.error("--sample-output is required with --sample-size")
        samples = sample_pauses(
            args.db,
            args.long_seconds,
            args.max_seconds,
            args.sample_size,
            args.sample_seed,
        )
        args.sample_output.parent.mkdir(parents=True, exist_ok=True)
        args.sample_output.write_text(json.dumps(samples, indent=2) + "\n")
        print(f"sampled {len(samples)} pauses to {args.sample_output}")


if __name__ == "__main__":
    main()
