#!/usr/bin/env python3
"""Hint quality of every prior/lgbm/lgbm_tac quantile on the replay trace's own tool phases.

Uses the same hint code as the replay (HintSource), so the numbers describe
exactly the T-hat each GPU arm sends.

    python quantile_quality.py --trace tracelab_complete_sessions_261_replayable_max300s.json \
        --prior tracelab_latency_prior_261_holdout_q.json \
        --phase-quantiles tracelab_phase_quantiles_261_qabl.json
"""

from __future__ import annotations

import argparse
import math
import statistics
from pathlib import Path

from latency_predictor import QUANTILE_LEVELS, HintSource, phase_wait_s, read_json

LONG_PAUSE_S = 10.0


def phases(trace: dict) -> list[tuple[int, list[dict]]]:
    return [
        (row["round_pk"], row["tools"])
        for session in trace["sessions"]
        for row in session["rounds"][:-1]
        if row["tools"]
    ]


def quality(mode: str, items, prior: Path, quantiles: Path) -> dict:
    hints = HintSource(mode, seed=0, time_scale=1.0, prior_path=prior, phase_quantiles_path=quantiles)
    rows = []
    for round_pk, tools in items:
        truth = max(phase_wait_s(tools), 0.001)
        rows.append((truth, hints.expected_wait_s(tools, round_pk)))
    out = {}
    for scope, subset in (("all", rows), ("long", [r for r in rows if r[0] > LONG_PAUSE_S])):
        ratios = [math.log(guess / truth) for truth, guess in subset]
        out[scope] = {
            "n": len(subset),
            "coverage": statistics.mean(guess >= truth for truth, guess in subset),
            "median_ratio": math.exp(statistics.median(ratios)),
            "within_2x": statistics.mean(abs(r) <= math.log(2) for r in ratios),
        }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--phase-quantiles", type=Path, required=True)
    args = parser.parse_args()

    items = phases(read_json(args.trace))
    print("| predictor | q | coverage (all) | coverage (>10s) | median guess/true (>10s) | within 2x (>10s) |")
    print("|---|---:|---:|---:|---:|---:|")
    for source in ("prior", "lgbm_tac", "lgbm"):
        for q in QUANTILE_LEVELS:
            result = quality(f"{source}_p{q}", items, args.prior, args.phase_quantiles)
            a, b = result["all"], result["long"]
            print(
                f"| {source} | p{q} | {a['coverage']:.0%} | {b['coverage']:.0%} | "
                f"{b['median_ratio']:.2f}x | {b['within_2x']:.0%} |"
            )
    print(f"\n{len(items)} tool phases, {result['long']['n']} longer than {LONG_PAUSE_S:.0f}s")


if __name__ == "__main__":
    main()
