#!/usr/bin/env python3
"""Export a held-out per-tool latency prior from TraceLab for the predicted hint.

Sessions in the replay trace are excluded so the predictor never sees the
latencies it is asked to predict.

    python export_latency_prior.py --db syfi_coding_trace.duckdb \
        --exclude-trace tracelab_complete_sessions_261.json \
        --output tracelab_latency_prior_261_holdout.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

QUERY = """
WITH lat AS (
    SELECT
        tc.tool_name,
        greatest(epoch_ms(tc.result_at - tc.emitted_at), 0) / 1000.0 AS latency_s
    FROM tool_calls AS tc
    JOIN rounds AS r USING (round_pk)
    WHERE tc.result_at IS NOT NULL AND tc.emitted_at IS NOT NULL
      AND r.session_id NOT IN (SELECT unnest(?::VARCHAR[]))
      AND epoch_ms(tc.result_at - tc.emitted_at) <= 3600 * 1000
)
SELECT
    tool_name,
    count(*) AS n,
    avg(ln(greatest(latency_s, 0.01))) AS log_mean,
    quantile_cont(latency_s, 0.5) AS p50_s,
    quantile_cont(latency_s, 0.75) AS p75_s,
    quantile_cont(latency_s, 0.9) AS p90_s,
    quantile_cont(latency_s, 0.95) AS p95_s,
    quantile_cont(latency_s, 0.99) AS p99_s
FROM lat
GROUP BY tool_name
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--exclude-trace", type=Path, action="append", default=[])
    parser.add_argument("--min-count", type=int, default=5)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    excluded = sorted(
        {
            session["session_id"]
            for path in args.exclude_trace
            for session in json.loads(path.read_text())["sessions"]
        }
    )
    with duckdb.connect(str(args.db), read_only=True) as connection:
        rows = connection.execute(QUERY, [excluded]).fetchall()
    tools = {
        name: {
            "n": n, "log_mean": log_mean,
            "p50_s": p50, "p75_s": p75, "p90_s": p90, "p95_s": p95, "p99_s": p99,
        }
        for name, n, log_mean, p50, p75, p90, p95, p99 in rows
        if n >= args.min_count
    }
    total = sum(stats["n"] for stats in tools.values())
    payload = {
        "schema_version": "toolkv.latency-prior.v1",
        "excluded_sessions": len(excluded),
        "global": {
            "n": total,
            "log_mean": sum(s["n"] * s["log_mean"] for s in tools.values()) / total,
        },
        "tools": tools,
    }
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"saved {len(tools)} tools ({total} calls) to {args.output}")


if __name__ == "__main__":
    main()
