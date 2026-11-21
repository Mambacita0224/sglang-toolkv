"""Summarize toolkv_modal_rerun.py results downloaded from the toolkv-rerun-results volume.

    modal volume get toolkv-rerun-results nov19 ./toolkv_rerun_nov19
    python toolkv_rerun_summarize.py ./toolkv_rerun_nov19
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

# workload -> (summary group, field names for recomputed, hit, mean TTFT, p95 TTFT)
GROUPS = {
    "controlled": [
        ("all", "recomputed_tokens", "cache_hit_ratio", "resume_ttft_mean_s", "resume_ttft_p95_s"),
    ],
    "trajectory": [
        ("all_resumes", "recomputed_tokens", "cache_hit_ratio", "ttft_mean_s", "ttft_p95_s"),
        ("long_tool_resumes", "recomputed_tokens", "cache_hit_ratio", "ttft_mean_s", "ttft_p95_s"),
    ],
}


def mean_sd(values: list[float]) -> str:
    if not values:
        return "-"
    if len(values) == 1:
        return f"{values[0]:.4g}"
    return f"{statistics.mean(values):.4g} +/- {statistics.stdev(values):.2g} [{min(values):.4g}, {max(values):.4g}]"


def output_hashes(result: dict, workload: str) -> list[str]:
    if workload == "controlled":
        return [row["output_sha256"] for row in result["sessions"]]
    return [row["output_sha256"] for session in result["sessions"] for row in session["rounds"]]


def main(root: Path) -> None:
    for workload, groups in GROUPS.items():
        rep_dirs = sorted((root / workload).glob("rep*"))
        if not rep_dirs:
            continue
        results: dict[str, list[dict]] = {}
        for rep_dir in rep_dirs:
            for path in sorted(rep_dir.glob("*.json")):
                if path.name == "status.json":
                    continue
                results.setdefault(path.stem, []).append(json.loads(path.read_text()))
        print(f"\n=== {workload}: {len(rep_dirs)} reps ===")
        for group, recomputed, hit, mean_ttft, p95_ttft in groups:
            print(f"\n[{group}]  policy | n | recomputed tokens | cache hit | mean TTFT s | p95 TTFT s")
            for policy, runs in results.items():
                summaries = [run["summary"][group] for run in runs]
                print(
                    f"{policy:13s} | {len(runs)} | "
                    + " | ".join(
                        mean_sd([summary[field] for summary in summaries])
                        for field in (recomputed, hit, mean_ttft, p95_ttft)
                    )
                )
        reference = results.get("lru", [])
        print("\noutput hashes identical to lru (same rep):")
        for policy, runs in results.items():
            matches = []
            for run in runs:
                base = next(
                    (r for r in reference if r["rerun"]["rep"] == run["rerun"]["rep"]), None
                )
                if base is None:
                    continue
                ours, theirs = output_hashes(run, workload), output_hashes(base, workload)
                matches.append(f"{sum(a == b for a, b in zip(ours, theirs))}/{len(ours)}")
            print(f"  {policy:13s} {' '.join(matches)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
