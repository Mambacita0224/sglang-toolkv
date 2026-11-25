#!/usr/bin/env python3
"""Aggregate ToolKV replay results across seeds and compare arms with CIs.

Accepts per-job files from ``toolkv_modal_p0.py`` and the older combined
``{"results": {policy: replay_result}}`` files (treated as seed 0, oracle).

    python analyze_p0.py ../../toolkv_p0_results/*.json --baseline session_refs
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

from latency_predictor import read_json

SCOPES = ("all_rounds", "all_resumes", "long_tool_resumes")
# Two-sided 95% t quantiles by degrees of freedom; normal beyond the table.
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(quantile * len(ordered)) - 1)]


def load_runs(paths: list[Path]) -> list[dict]:
    runs = []
    for path in paths:
        data = read_json(path)
        if "job" in data:
            runs.append(_run_record(data, data["job"], path))
        elif "results" in data:
            for policy, result in data["results"].items():
                job = {
                    "policy": policy,
                    "hint_mode": "oracle" if policy == "toolkv" else "none",
                    "seed": 0,
                    "max_total_tokens": None,
                    "tag": f"{path.stem}:{policy}",
                }
                runs.append(_run_record(result, job, path))
    return runs


def _run_record(result: dict, job: dict, path: Path) -> dict:
    rounds = [row for session in result["sessions"] for row in session["rounds"]]
    return {
        "arm": arm_name(job),
        "config": (job.get("max_total_tokens"), bool(job.get("deterministic"))),
        "seed": job["seed"],
        "repeat": job.get("repeat"),
        "tag": job.get("tag", path.stem),
        "rounds": rounds,
        "gsm8k": result.get("gsm8k"),
        "max_total_num_tokens": result.get("server_info", {}).get("max_total_num_tokens"),
    }


def arm_name(job: dict) -> str:
    mode = job.get("hint_mode", "none")
    if mode in (None, "none"):
        return job["policy"]
    score = job.get("score_mode", "exp")
    name = f"{job['policy']}:{mode}" + ("" if score == "exp" else f"~{score}")
    if job.get("server_env", {}).get("SGLANG_USE_RETENTION_MAX_AGGREGATION") in ("1", "true", "True"):
        name += "+maxagg"
    return name


def scope_rows(rounds: list[dict], scope: str) -> list[dict]:
    if scope == "all_rounds":
        return rounds
    resumes = [row for row in rounds if row["preceding_tool_phase"]]
    if scope == "all_resumes":
        return resumes
    return [
        row
        for row in resumes
        if row["preceding_tool_phase"]["is_long_pause"]
        and not row["preceding_tool_phase"]["has_human_tool"]
    ]


def metrics(rows: list[dict]) -> dict:
    prompt = sum(row["prompt_tokens"] for row in rows)
    cached = sum(row["cached_tokens"] for row in rows)
    ttfts = [row["ttft_s"] for row in rows]
    return {
        "hit": cached / prompt if prompt else float("nan"),
        "recomputed": sum(row["recomputed_tokens"] for row in rows),
        "full_prefix": (
            sum(row["cached_tokens"] >= row["planned_prefix_tokens"] for row in rows) / len(rows)
            if rows
            else float("nan")
        ),
        "ttft_mean": statistics.mean(ttfts) if ttfts else float("nan"),
        "ttft_p95": percentile(ttfts, 0.95) or float("nan"),
    }


def mean_ci(values: list[float]) -> tuple[float, float]:
    if len(values) < 2:
        return values[0], float("nan")
    t = T95.get(len(values) - 1, 1.96)
    return statistics.mean(values), t * statistics.stdev(values) / math.sqrt(len(values))


def fmt(value: float, half: float, kind: str) -> str:
    if kind == "pct":
        text = f"{100 * value:.2f}%"
        return text if math.isnan(half) else f"{text} ± {100 * half:.2f}"
    if kind == "int":
        text = f"{value:,.0f}"
        return text if math.isnan(half) else f"{text} ± {half:,.0f}"
    text = f"{value:.3f}"
    return text if math.isnan(half) else f"{text} ± {half:.3f}"


def summary_table(runs: list[dict], scope: str) -> str:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for run in runs:
        if run["repeat"] in (None, 1):
            groups[(run["config"], run["arm"])].append(metrics(scope_rows(run["rounds"], scope)))
    lines = [
        f"### {scope}",
        "",
        "| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for (config, arm), items in sorted(groups.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        cells = []
        for key, kind in (
            ("hit", "pct"), ("recomputed", "int"), ("full_prefix", "pct"),
            ("ttft_mean", "s"), ("ttft_p95", "s"),
        ):
            cells.append(fmt(*mean_ci([item[key] for item in items]), kind))
        cap = config[0] or "full"
        lines.append(f"| {cap}{' det' if config[1] else ''} | {arm} | {len(items)} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _by_session(rows: list[dict]) -> dict[int, list[dict]]:
    sessions: dict[int, list[dict]] = defaultdict(list)
    for row in rows:
        sessions[row["session_index"]].append(row)
    return sessions


def paired_comparison(
    runs: list[dict], *, baseline: str, scope: str, iterations: int, rng: random.Random
) -> str:
    """Cluster bootstrap over (seed, session) pairs of the total recompute reduction."""
    by_key = {(run["config"], run["arm"], run["seed"]): run for run in runs if run["repeat"] in (None, 1)}
    lines = [
        f"### paired vs {baseline} ({scope}, recomputed tokens)",
        "",
        "| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    arms = sorted({(config, arm) for config, arm, _ in by_key if arm != baseline}, key=str)
    for config, arm in arms:
        clusters = []
        seeds_won = 0
        seeds = 0
        p95_deltas = []
        for (cfg, name, seed), run in by_key.items():
            if cfg != config or name != arm or (config, baseline, seed) not in by_key:
                continue
            base_rows = scope_rows(by_key[(config, baseline, seed)]["rounds"], scope)
            arm_rows = scope_rows(run["rounds"], scope)
            base_sessions, arm_sessions = _by_session(base_rows), _by_session(arm_rows)
            for session_index in base_sessions.keys() & arm_sessions.keys():
                clusters.append(
                    (
                        sum(r["recomputed_tokens"] for r in base_sessions[session_index]),
                        sum(r["recomputed_tokens"] for r in arm_sessions[session_index]),
                    )
                )
            base_metrics, arm_metrics = metrics(base_rows), metrics(arm_rows)
            seeds += 1
            seeds_won += arm_metrics["recomputed"] < base_metrics["recomputed"]
            p95_deltas.append(arm_metrics["ttft_p95"] - base_metrics["ttft_p95"])
        if not clusters:
            continue
        point = 1 - sum(a for _, a in clusters) / max(sum(b for b, _ in clusters), 1)
        samples = []
        for _ in range(iterations):
            draw = [clusters[rng.randrange(len(clusters))] for _ in clusters]
            base_total = sum(b for b, _ in draw)
            samples.append(1 - sum(a for _, a in draw) / base_total if base_total else 0.0)
        samples.sort()
        low, high = samples[int(0.025 * iterations)], samples[int(0.975 * iterations) - 1]
        cap = config[0] or "full"
        lines.append(
            f"| {cap}{' det' if config[1] else ''} | {arm} | {seeds} | {100 * point:.1f}% | "
            f"[{100 * low:.1f}%, {100 * high:.1f}%] | {seeds_won}/{seeds} | "
            f"{statistics.mean(p95_deltas):+.3f} |"
        )
    return "\n".join(lines)


def determinism_table(runs: list[dict]) -> str:
    """Output-hash agreement between runs of the same config (repeats) and across arms."""
    lines = [
        "### output agreement (fraction of rounds with identical output hash)",
        "",
        "| run A | run B | agreement |",
        "|---|---|---:|",
    ]

    def hashes(run):
        return {(r["session_index"], r["session_position"]): r["output_sha256"] for r in run["rounds"]}

    pairs = []
    repeats: dict[tuple, list[dict]] = defaultdict(list)
    for run in runs:
        if run["repeat"] is not None:
            repeats[(run["config"], run["arm"], run["seed"])].append(run)
    for group in repeats.values():
        group.sort(key=lambda run: run["repeat"])
        pairs += [(group[0], other) for other in group[1:]]
    by_seed: dict[tuple, list[dict]] = defaultdict(list)
    for run in runs:
        if run["repeat"] in (None, 1):
            by_seed[(run["config"], run["seed"])].append(run)
    for group in by_seed.values():
        reference = next((run for run in group if run["arm"] in ("lru", "stock_lru")), None)
        if reference:
            pairs += [(reference, run) for run in group if run is not reference]
    for left, right in pairs:
        a, b = hashes(left), hashes(right)
        shared = a.keys() & b.keys()
        agree = sum(a[k] == b[k] for k in shared) / len(shared) if shared else float("nan")
        lines.append(f"| {left['tag']} | {right['tag']} | {100 * agree:.1f}% |")
    gsm = [(run["tag"], run["gsm8k"]) for run in runs if run["gsm8k"]]
    if gsm:
        lines += ["", "### GSM8K (sgl-eval, 200 examples, temp 0, thinking off)", ""]
        lines += [f"- {tag}: {json.dumps(result)[:300]}" for tag, result in gsm]
    return "\n".join(lines)


def hint_quality_table(runs: list[dict]) -> str:
    lines = [
        "### hint quality (toolkv arms, all resumes)",
        "",
        "| cap | arm | seed | hinted | mean abs log error | within 2x |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for run in sorted(runs, key=lambda r: (str(r["config"][0]), r["arm"], r["seed"])):
        errors = [
            abs(row["preceding_tool_phase"]["hint_log_error"])
            for row in run["rounds"]
            if row["preceding_tool_phase"] and row["preceding_tool_phase"].get("hint_log_error") is not None
        ]
        if errors:
            within = sum(error <= math.log(2) for error in errors) / len(errors)
            lines.append(
                f"| {run['config'][0] or 'full'} | {run['arm']} | {run['seed']} | {len(errors)} | "
                f"{statistics.mean(errors):.2f} | {100 * within:.0f}% |"
            )
    return "\n".join(lines) if len(lines) > 4 else ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path)
    parser.add_argument("--baseline", action="append", default=None)
    parser.add_argument("--bootstrap", type=int, default=5000)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    runs = load_runs(args.results)
    rng = random.Random(0)
    caps = sorted({str(run["max_total_num_tokens"]) for run in runs})
    sections = [f"# ToolKV P0 results\n\n{len(runs)} runs; server max_total_num_tokens: {', '.join(caps)}"]
    sections += [summary_table(runs, scope) for scope in SCOPES]
    for baseline in args.baseline or ["session_refs", "lru"]:
        for scope in ("all_resumes", "long_tool_resumes"):
            sections.append(
                paired_comparison(runs, baseline=baseline, scope=scope, iterations=args.bootstrap, rng=rng)
            )
    sections.append(hint_quality_table(runs))
    sections.append(determinism_table(runs))
    report = "\n\n".join(section for section in sections if section) + "\n"
    if args.output:
        args.output.write_text(report)
    print(report)


if __name__ == "__main__":
    main()
