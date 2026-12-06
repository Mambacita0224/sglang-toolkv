#!/usr/bin/env python3
"""Create a derived replay trace with long-wait sessions removed.

The input trace is never modified.  A session is excluded when any tool phase
would make the replay wait longer than ``--max-wait-seconds``.  Filtering at
the session boundary preserves complete trajectories and leaves the retained
ground-truth latency values unchanged.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path


def phase_wait_ms(round_row: dict) -> float:
    return max(
        (float(tool.get("result_offset_ms") or 0.0) for tool in round_row.get("tools", [])),
        default=0.0,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-wait-seconds", required=True, type=float)
    args = parser.parse_args()

    if args.input.resolve() == args.output.resolve():
        parser.error("--output must differ from --input")
    if args.max_wait_seconds <= 0:
        parser.error("--max-wait-seconds must be positive")

    payload = json.loads(args.input.read_text())
    max_wait_ms = args.max_wait_seconds * 1000.0
    kept = []
    removed = []

    for index, session in enumerate(payload["sessions"]):
        worst_wait_ms = max(
            (phase_wait_ms(round_row) for round_row in session["rounds"]),
            default=0.0,
        )
        if worst_wait_ms > max_wait_ms:
            removed.append(
                {
                    "session_index": index,
                    "session_id": session["session_id"],
                    "max_phase_wait_seconds": worst_wait_ms / 1000.0,
                }
            )
        else:
            kept.append(session)

    result = copy.deepcopy(payload)
    result["sessions"] = kept
    result["summary"] = {
        "sessions": len(kept),
        "rounds": sum(session["round_count"] for session in kept),
        "tool_calls": sum(session["tool_call_count"] for session in kept),
        "resumable_long_pauses": sum(
            session["resumable_long_pause_count"] for session in kept
        ),
    }
    result["filter"] = {
        "method": "drop_complete_session_if_any_phase_wait_exceeds_threshold",
        "source_trace": str(args.input),
        "max_wait_seconds_inclusive": args.max_wait_seconds,
        "source_sessions": len(payload["sessions"]),
        "kept_sessions": len(kept),
        "removed_sessions": len(removed),
        "removed": removed,
    }
    if "selection" in result:
        result["selection"]["post_filter_max_wait_seconds_inclusive"] = (
            args.max_wait_seconds
        )
        result["selection"]["post_filter_kept_sessions"] = len(kept)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"summary": result["summary"], "filter": {
        key: value for key, value in result["filter"].items() if key != "removed"
    }}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
