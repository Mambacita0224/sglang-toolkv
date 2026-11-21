#!/usr/bin/env python3
"""Train a feature-based tool-latency quantile model on TraceLab and export
per-phase wait quantiles for the replay traces.

Every feature is observable when the tool call is emitted: tool name, argument
length, model/provider, context size, the round's parallel fan-out, and
latencies of *already returned* calls in the same session.  Replay sessions
are excluded from training; the remaining sessions are split 80/20 by session
for evaluation.

Outputs
  --metrics: held-out quality of the model vs per-tool baselines.
  --predictions: {round_pk: {"lgbm": [[p, s], ...], "tool_empirical": [[p, s], ...]}}
      phase-level quantiles of max_i(emitted_offset_i + latency_i), for every
      tool round of the replay traces.  "tool_empirical" uses only the tool
      name (per-tool empirical quantiles) and isolates what the features add.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd

ALPHAS = (0.1, 0.25, 0.5, 0.75, 0.9)
HUMAN_TOOLS = ("askuserquestion", "request_user_input")
CATEGORICAL = ("tool_name", "provider", "model")
NUMERIC = (
    "log_input_chars",
    "log_context_tokens",
    "n_tools_in_round",
    "tool_index",
    "round_position",
    "n_prev_same",
    "prev_same_log",
    "mean_prev_same_log",
    "prev_any_log",
    "n_prev_any",
)

QUERY = """
SELECT r.session_id, r.round_pk, r.round_index, r.ingest_seq, r.provider, r.model,
       r.input_tokens_total, tc.tool_index, tc.tool_name, tc.input_chars,
       tc.emitted_at, tc.result_at,
       count(*) OVER (PARTITION BY tc.round_pk) AS n_tools_in_round
FROM tool_calls AS tc JOIN rounds AS r USING (round_pk)
WHERE tc.emitted_at IS NOT NULL AND tc.result_at IS NOT NULL
  AND r.session_id IS NOT NULL AND r.session_id <> ''
  AND lower(tc.tool_name) NOT IN (?, ?)
  AND epoch_ms(tc.result_at - tc.emitted_at) BETWEEN 0 AND 3600 * 1000
"""


def load_calls(db: Path) -> pd.DataFrame:
    with duckdb.connect(str(db), read_only=True) as connection:
        frame = connection.execute(QUERY, list(HUMAN_TOOLS)).fetchdf()
    frame["latency_s"] = (frame["result_at"] - frame["emitted_at"]).dt.total_seconds().clip(lower=0.0)
    frame["log_latency"] = np.log(frame["latency_s"].clip(lower=0.01))
    frame["log_input_chars"] = np.log1p(frame["input_chars"].fillna(0))
    frame["log_context_tokens"] = np.log1p(frame["input_tokens_total"].fillna(0))
    return frame.sort_values(["session_id", "emitted_at", "tool_index"]).reset_index(drop=True)


def add_history_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Session-history features from calls whose result arrived before this emission."""
    columns = {name: np.full(len(frame), np.nan) for name in
               ("n_prev_same", "prev_same_log", "mean_prev_same_log", "prev_any_log", "n_prev_any", "round_position")}
    for _, group in frame.groupby("session_id", sort=False):
        idx = group.index.to_numpy()
        emitted = group["emitted_at"].to_numpy()
        result = group["result_at"].to_numpy()
        names = group["tool_name"].to_numpy()
        logs = group["log_latency"].to_numpy()
        rounds = group["round_pk"].to_numpy()
        order = np.argsort(result, kind="stable")
        done_pointer = 0
        same_sum, same_count, same_last = defaultdict(float), defaultdict(int), {}
        any_last, any_count = np.nan, 0
        round_ids: dict[int, int] = {}
        for k, row in enumerate(idx):
            while done_pointer < len(order) and result[order[done_pointer]] <= emitted[k]:
                j = order[done_pointer]
                same_sum[names[j]] += logs[j]
                same_count[names[j]] += 1
                same_last[names[j]] = logs[j]
                any_last, any_count = logs[j], any_count + 1
                done_pointer += 1
            name = names[k]
            columns["n_prev_same"][row] = same_count[name]
            columns["prev_same_log"][row] = same_last.get(name, np.nan)
            columns["mean_prev_same_log"][row] = (
                same_sum[name] / same_count[name] if same_count[name] else np.nan
            )
            columns["prev_any_log"][row] = any_last
            columns["n_prev_any"][row] = any_count
            columns["round_position"][row] = round_ids.setdefault(rounds[k], len(round_ids))
    for name, values in columns.items():
        frame[name] = values
    return frame


def to_matrix(frame: pd.DataFrame, categories: dict[str, list[str]]) -> pd.DataFrame:
    matrix = frame[list(NUMERIC)].copy()
    for name in CATEGORICAL:
        matrix[name] = pd.Categorical(frame[name].astype(str), categories=categories[name])
    return matrix


def train_models(train: pd.DataFrame, categories) -> dict[float, lgb.Booster]:
    features = to_matrix(train, categories)
    models = {}
    for alpha in ALPHAS:
        models[alpha] = lgb.train(
            {
                "objective": "quantile",
                "alpha": alpha,
                "learning_rate": 0.05,
                "num_leaves": 63,
                "min_data_in_leaf": 50,
                "feature_fraction": 0.9,
                "verbose": -1,
                "seed": 0,
            },
            lgb.Dataset(features, label=train["log_latency"], categorical_feature=list(CATEGORICAL)),
            num_boost_round=400,
        )
    return models


def predict_quantiles(models, frame, categories) -> np.ndarray:
    features = to_matrix(frame, categories)
    logs = np.column_stack([models[a].predict(features) for a in ALPHAS])
    return np.exp(np.maximum.accumulate(logs, axis=1))  # enforce non-crossing


def tool_empirical_table(train: pd.DataFrame) -> tuple[dict[str, np.ndarray], np.ndarray]:
    table = {
        name: np.quantile(group["latency_s"].clip(lower=0.01), ALPHAS)
        for name, group in train.groupby("tool_name")
        if len(group) >= 20
    }
    return table, np.quantile(train["latency_s"].clip(lower=0.01), ALPHAS)


def evaluate(name: str, quantiles: np.ndarray, truth: np.ndarray) -> dict:
    median = quantiles[:, ALPHAS.index(0.5)]
    p90 = quantiles[:, ALPHAS.index(0.9)]
    log_error = np.abs(np.log(median.clip(min=0.01)) - np.log(truth.clip(min=0.01)))
    rank_pred = pd.Series(median).rank().to_numpy()
    rank_true = pd.Series(truth).rank().to_numpy()
    pinball = 0.0
    for k, alpha in enumerate(ALPHAS):
        diff = np.log(truth.clip(min=0.01)) - np.log(quantiles[:, k].clip(min=0.01))
        pinball += np.mean(np.maximum(alpha * diff, (alpha - 1) * diff))
    return {
        "predictor": name,
        "p50_mean_abs_log_error": float(log_error.mean()),
        "p50_within_2x": float((log_error <= math.log(2)).mean()),
        "p90_coverage": float((truth <= p90).mean()),
        "spearman_p50": float(np.corrcoef(rank_pred, rank_true)[0, 1]),
        "mean_log_pinball": float(pinball / len(ALPHAS)),
    }


def tool_cdf(quantiles: np.ndarray):
    """Piecewise-linear CDF through (0, 0) and the quantile knots, exponential tail."""
    xs = np.concatenate([[0.0], quantiles])
    ps = np.concatenate([[0.0], ALPHAS])
    s4, s5 = 1 - ALPHAS[-2], 1 - ALPHAS[-1]
    theta = max(xs[-1] - xs[-2], 1e-3) / math.log(s4 / s5)

    def cdf(x: np.ndarray) -> np.ndarray:
        inside = np.interp(x, xs, ps)
        tail = 1 - s5 * np.exp(-(x - xs[-1]) / theta)
        return np.where(x <= xs[-1], np.where(x < 0, 0.0, inside), tail)

    return cdf


def phase_quantiles(tools: list[tuple[float, np.ndarray]]) -> list[list[float]]:
    """Quantiles of max_i(offset_i + latency_i), latencies assumed independent."""
    upper = max(offset + q[-1] * 20 for offset, q in tools) + 1.0
    grid = np.concatenate([[0.0], np.geomspace(1e-3, upper, 4000)])
    joint = np.ones_like(grid)
    for offset, q in tools:
        joint *= tool_cdf(q)(grid - offset)
    return [[alpha, float(np.interp(alpha, joint, grid))] for alpha in ALPHAS]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--replay-trace", type=Path, action="append", required=True)
    parser.add_argument("--metrics", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()

    traces = [json.loads(path.read_text()) for path in args.replay_trace]
    replay_ids = {s["session_id"] for trace in traces for s in trace["sessions"]}
    frame = add_history_features(load_calls(args.db))
    categories = {name: sorted(frame[name].astype(str).unique()) for name in CATEGORICAL}

    pool = sorted(set(frame["session_id"]) - replay_ids)
    random.Random(0).shuffle(pool)
    holdout_ids = set(pool[: len(pool) // 5])
    is_replay = frame["session_id"].isin(replay_ids)
    is_holdout = frame["session_id"].isin(holdout_ids)
    train, holdout = frame[~is_replay & ~is_holdout], frame[is_holdout]

    models = train_models(train, categories)
    table, global_q = tool_empirical_table(train)
    truth = holdout["latency_s"].to_numpy()
    empirical = np.vstack([table.get(name, global_q) for name in holdout["tool_name"]])
    metrics = {
        "train_calls": len(train),
        "holdout_calls": len(holdout),
        "holdout_sessions": len(holdout_ids),
        "results": [
            evaluate("lgbm_features", predict_quantiles(models, holdout, categories), truth),
            evaluate("tool_empirical", empirical, truth),
        ],
        "feature_importance_p50": dict(
            zip(
                models[0.5].feature_name(),
                map(float, models[0.5].feature_importance(importance_type="gain")),
            )
        ),
    }

    # Phase-level quantiles for the replay rounds, using the replay sessions'
    # own (causal) history features.
    replay = frame[is_replay]
    replay_q = predict_quantiles(models, replay, categories)
    by_call = {
        (int(rpk), int(ti)): (replay_q[k], table.get(name, global_q))
        for k, (rpk, ti, name) in enumerate(zip(replay["round_pk"], replay["tool_index"], replay["tool_name"]))
    }
    predictions, missing = {}, 0
    for trace in traces:
        for session in trace["sessions"]:
            for round_row in session["rounds"]:
                tools = round_row["tools"]
                if not tools:
                    continue
                lgbm, emp = [], []
                for tool in tools:
                    offset = float(tool["emitted_offset_ms"] or 0.0) / 1000.0
                    key = (int(round_row["round_pk"]), int(tool["tool_index"]))
                    if key not in by_call:
                        missing += 1
                        fallback = table.get(tool["tool_name"], global_q)
                        lgbm.append((offset, fallback))
                        emp.append((offset, fallback))
                        continue
                    lgbm.append((offset, by_call[key][0]))
                    emp.append((offset, by_call[key][1]))
                predictions[str(round_row["round_pk"])] = {
                    "lgbm": phase_quantiles(lgbm),
                    "tool_empirical": phase_quantiles(emp),
                }
    metrics["replay_tool_calls_missing_features"] = missing
    args.metrics.write_text(json.dumps(metrics, indent=2) + "\n")
    args.predictions.write_text(json.dumps(predictions, indent=1, sort_keys=True) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
