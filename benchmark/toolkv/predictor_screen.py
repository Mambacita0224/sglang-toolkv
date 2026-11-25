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

from latency_predictor import QUANTILE_LEVELS, ToolLatencyPredictor, phase_wait_s, read_json
from offline_sim import Cache, simulate  # noqa: F401  (Cache documents the model)

POLICIES = ("toolkv_oracle", "toolkv_remaining", "toolkv_survival")


def load_rows(path: Path) -> tuple[list[dict], list[dict]]:
    data = read_json(path)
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
                # The phase was emitted by the previous round, which keys the quantiles.
                emitting_round = session["rounds"][position - 1]["round_pk"]
                phases.append((start, index, position, tools, emitting_round))
        timeline.append(built)
    phases.sort(key=lambda item: item[0])
    return timeline, phases


def make_predictors(prior_path: Path | None, quantiles_path: Path | None = None) -> dict:
    prior = json.loads(prior_path.read_text()) if prior_path else None
    phase_quantiles = json.loads(quantiles_path.read_text()) if quantiles_path else {}

    def quantile_model(source: str, target: float):
        # Returns (point estimate, quantile knots); the knots feed survival scoring.
        def predict(tools, observe, round_pk=None):
            if observe:
                return None
            knots = phase_quantiles[str(round_pk)][source]
            point = next(s for p, s in knots if abs(p - target) < 1e-9)
            return point, knots

        return predict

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
    if phase_quantiles:
        sample = next(iter(phase_quantiles.values()))
        for source, label in (("lgbm", "lgbm"), ("lgbm_tac", "lgbm_tac"), ("tool_empirical", "tooldist")):
            if source not in sample:
                continue
            levels = {round(p * 100) for p, _ in sample[source]}
            for q in QUANTILE_LEVELS:
                if q in levels:
                    predictors[f"{label}_p{q}"] = quantile_model(source, q / 100)
    if prior:
        predictors.update(
            {
                "gm_prior_w5 (batch1)": online(5.0, use_prior=True),
                "gm_prior_w50": online(50.0, use_prior=True),
            }
        )
        stats = next(iter(prior["tools"].values()))
        for q in QUANTILE_LEVELS:
            if f"p{q}_s" in stats:
                predictors[f"prior_p{q}"] = quantile_predictor(f"p{q}_s")
    return predictors


def hinted_timeline(timeline, phases, predictor) -> tuple[list[dict], float]:
    hinted = copy.deepcopy(timeline)
    errors = []
    for _, index, position, tools, round_pk in phases:
        try:
            output = predictor(tools, False, round_pk)
        except TypeError:
            output = predictor(tools, False)
        guess, knots = output if isinstance(output, tuple) else (output, None)
        guess = max(guess, 0.001)
        truth = max(phase_wait_s(tools), 0.001)
        hinted[index]["rounds"][position]["wait_s"] = guess
        hinted[index]["rounds"][position]["wait_quantiles"] = knots
        errors.append(abs(math.log(guess / truth)))
        try:
            predictor(tools, True, round_pk)
        except TypeError:
            predictor(tools, True)
    return hinted, statistics.mean(errors)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument("--prior", type=Path, default=None)
    parser.add_argument("--phase-quantiles", type=Path, default=None)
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
        for name, predictor in make_predictors(args.prior, args.phase_quantiles).items():
            hinted, error = hinted_timeline(timeline, phases, predictor)
            errors.setdefault(name, []).append(error)
            for capacity in args.capacity:
                for policy in POLICIES:
                    if policy == "toolkv_survival" and not any(
                        r.get("wait_quantiles") for s in hinted for r in s["rounds"]
                    ):
                        continue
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
