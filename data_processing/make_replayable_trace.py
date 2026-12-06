#!/usr/bin/env python3
"""Normalize impossible cross-round prefixes in a trajectory replay trace.

Some TraceLab sessions report a next-round cached prefix longer than the
previous round's complete input plus output.  A sequential synthetic replay
cannot materialize those extra cached tokens.  This tool preserves the round's
total input length while moving the impossible prefix excess into newly
appended tokens.  The source trace is never modified.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def normalize(trace: dict) -> list[dict]:
    repairs = []
    for session in trace["sessions"]:
        previous = None
        for round_row in session["rounds"]:
            if previous is not None:
                available = int(previous["input_tokens_total"] or 0) + max(
                    int(previous["output_tokens"] or 0), 1
                )
                prefix = int(round_row["prefix_tokens"] or 0)
                total = int(round_row["input_tokens_total"] or 0)
                if prefix > available:
                    repaired_prefix = min(available, total)
                    repaired_append = total - repaired_prefix
                    repairs.append(
                        {
                            "session_id": session["session_id"],
                            "previous_round_pk": previous["round_pk"],
                            "round_pk": round_row["round_pk"],
                            "original_prefix_tokens": prefix,
                            "repaired_prefix_tokens": repaired_prefix,
                            "original_append_tokens": int(
                                round_row["newly_append_tokens"] or 0
                            ),
                            "repaired_append_tokens": repaired_append,
                        }
                    )
                    round_row["prefix_tokens"] = repaired_prefix
                    round_row["newly_append_tokens"] = repaired_append
                    synthetic = round_row.get("synthetic_replay")
                    if synthetic is not None:
                        synthetic["prefix_tokens"] = repaired_prefix
                        synthetic["append_tokens"] = repaired_append
            previous = round_row
    return repairs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    trace = json.loads(args.source.read_text())
    repairs = normalize(trace)
    trace["replay_normalization"] = {
        "source": args.source.name,
        "rule": (
            "When next prefix exceeds previous input plus output, cap prefix "
            "at the available previous context and move the excess to append."
        ),
        "repair_count": len(repairs),
        "repairs": repairs,
    }
    args.output.write_text(json.dumps(trace, indent=2, sort_keys=True) + "\n")
    print(json.dumps(trace["replay_normalization"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
