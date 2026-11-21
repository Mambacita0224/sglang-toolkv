#!/usr/bin/env python3
"""Screen tool-wait predictors offline before spending GPU time on them.

Replays recorded timelines (one GPU result file per seed) through
``offline_sim`` with the ToolKV score fed by each predictor's hinted wait
instead of the true one.  Predictors learn online in phase-start order, as the
real replay does.

    python predictor_screen.py ../../toolkv_p0_results/main/lru_s{1,2,3}_cap200000.json \
        --prior tracelab_latency_prior.json --capacity 200000 --capacity 150000
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import statistics
from pathlib import Path

from latency_predictor import ToolLatencyPredictor, phase_wait_s
from offline_sim import Cache, simulate  # noqa: F401  (Cache documents the model)

POLICIES = ("toolkv_oracle", "toolkv_remaining")


def load_rows(path: Path) -> tuple[list[dict], list[dict]]:
    data = json.loads(path.read_text())
    return data["sessions"], data


def timeline_with_tools(sessions: list[dict]) -> tuple[list[dict], list[tuple[float, int, int, list]]]:
    from offline_sim import _session_timeline

    timeline, phases = [], []
    for index, session in enumerate(sessions):
        built = _session_timeline(session)
        for position, row in enumerate(session["rounds"]):
            phase = row["preceding_tool_phase"]
            if phase:
                start = phase.get("phase_start_s", built["rounds"][position]["start"] - phase["actual_wait_s"])
                tools = [
                    {"tool_name": t["tool_name"],
                     "emitted_offset_ms": t["planned_emitted_offset_ms"],
                     "result_offset_ms": t["planned_result_offset_ms"]}
                    for t in phase["tools"]
                ]
                phases.append((start, index, position, tools))
        timeline.append(built)
    phases.sort(key=lambda item: item[0])
    return timeline, phases


def make_predictors(prior_path: Path | None) -> dict:
    prior = json.loads(prior_path.read_text()) if prior_path else None

    def quantile_predictor(key: str):
        table = {name: stats[key] for name, stats in (prior or {}).get("tools", {}).items()}
        fallback = statistics.median(table.values()) if table else 10.0

        def predict(tools, _state):
            return max(
                float(t["emitted_offset_ms"] or 0) / 1000 + max(table.get(t["tool_name"], fallback), 0.01)
                for t in tools
            )

        return predict

    def online(weight: float, use_prior: bool):
        state = ToolLatencyPredictor(prior=prior if use_prior else None, prior_weight=weight)

        def predict(tools, observe):
            if observe:
                for t in tools:
                    state.observe(t["tool_name"], max(t["result_offset_ms"] - t["emitted_offset_ms"], 0) / 1000)
                return None
            return state.predict_phase_s(tools)

        return predict

    predictors = {
        "oracle": lambda tools, _o: phase_wait_s(tools),
        "constant_10s": lambda tools, _o: 10.0,
        "gm_online": online(5.0, use_prior=False),
    }
    if prior:
        predictors.update(
            {
                "gm_prior_w5 (batch1)": online(5.0, use_prior=True),
                "gm_prior_w50": online(50.0, use_prior=True),
                "prior_p50": quantile_predictor("p50_s"),
                "prior_p90": quantile_predictor("p90_s"),
            }
        )
    return predictors


def hinted_timeline(timeline, phases, predictor) -> tuple[list[dict], float]:
    hinted = copy.deepcopy(timeline)
    errors = []
    for _, index, position, tools in phases:
        guess = max(predictor(tools, False), 0.001)
        truth = max(phase_wait_s(tools), 0.001)
        hinted[index]["rounds"][position]["wait_s"] = guess
        errors.append(abs(math.log(guess / truth)))
        predictor(tools, True)
    return hinted, statistics.mean(errors)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument("--prior", type=Path, default=None)
    parser.add_argument("--capacity", type=int, action="append", required=True)
    args = parser.parse_args()

    rows: dict[tuple, list[float]] = {}
    errors: dict[str, list[float]] = {}
    baselines: dict[int, list[float]] = {}
    for path in args.results:
        sessions, _ = load_rows(path)
        timeline, phases = timeline_with_tools(sessions)
        for capacity in args.capacity:
            baselines.setdefault(capacity, []).append(
                simulate(timeline, capacity, "session_lru")["long_tool_resumes"]["recomputed"]
            )
        for name, predictor in make_predictors(args.prior).items():
            hinted, error = hinted_timeline(timeline, phases, predictor)
            errors.setdefault(name, []).append(error)
            for capacity in args.capacity:
                for policy in POLICIES:
                    recomputed = simulate(hinted, capacity, policy)["long_tool_resumes"]["recomputed"]
                    rows.setdefault((capacity, name, policy), []).append(recomputed)

    print("| capacity | predictor | score | mean abs log err | long-resume recompute | vs session_lru |")
    print("|---:|---|---|---:|---:|---:|")
    for (capacity, name, policy), values in rows.items():
        base = statistics.mean(baselines[capacity])
        mean = statistics.mean(values)
        print(
            f"| {capacity:,} | {name} | {policy.removeprefix('toolkv_')} | "
            f"{statistics.mean(errors[name]):.2f} | {mean:,.0f} | {100 * (1 - mean / base):+.1f}% |"
        )


if __name__ == "__main__":
    main()
