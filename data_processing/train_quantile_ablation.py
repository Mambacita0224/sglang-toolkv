#!/usr/bin/env python3
"""Train both LightGBM tool-latency predictors with extra tail quantiles for the
quantile ablation, and export their phase hints.

Same data, replay-session exclusion, 80/20 session split, hyperparameters and
phase composition as train_latency_model.py (``lgbm``, all features) and
train_latency_variants.py (``lgbm_tac``, no session history).  The only change
is the quantile grid, which adds 0.95 and 0.99 so that p95/p99 hints exist and
the survival tail is fitted beyond p90.

    python train_quantile_ablation.py --db syfi_coding_trace.duckdb \
        --replay-trace tracelab_complete_sessions_261.json \
        --metrics tracelab_latency_qabl_261_metrics.json \
        --predictions tracelab_phase_quantiles_261_qabl.json

Outputs
  --metrics: per-quantile held-out coverage and pinball loss for lgbm,
      lgbm_tac and the per-tool empirical table, plus the summary metrics of
      train_latency_model.evaluate.
  --predictions: {round_pk: {"lgbm": knots, "lgbm_tac": knots,
      "tool_empirical": knots}} with knots at EXTENDED_ALPHAS.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np

import train_latency_model as tlm
import train_latency_variants as tlv

EXTENDED_ALPHAS = (0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99)


def per_quantile_metrics(name: str, quantiles: np.ndarray, truth: np.ndarray) -> dict:
    log_truth = np.log(truth.clip(min=0.01))
    long = truth > 10
    rows = {}
    for k, alpha in enumerate(EXTENDED_ALPHAS):
        diff = log_truth - np.log(quantiles[:, k].clip(min=0.01))
        rows[f"p{round(alpha * 100)}"] = {
            "coverage": float((truth <= quantiles[:, k]).mean()),
            "coverage_calls_over_10s": float((truth[long] <= quantiles[long, k]).mean()),
            "log_pinball": float(np.mean(np.maximum(alpha * diff, (alpha - 1) * diff))),
        }
    return {"predictor": name, **tlm.evaluate(name, quantiles, truth), "per_quantile": rows}


def export_phases(traces, replay, by_source, table, global_q) -> tuple[dict, int]:
    index = {(int(rpk), int(ti)): k for k, (rpk, ti) in enumerate(zip(replay["round_pk"], replay["tool_index"]))}
    predictions, missing = {}, 0
    for trace in traces:
        for session in trace["sessions"]:
            for round_row in session["rounds"]:
                if not round_row["tools"]:
                    continue
                parts = {source: [] for source in (*by_source, "tool_empirical")}
                for tool in round_row["tools"]:
                    offset = float(tool["emitted_offset_ms"] or 0.0) / 1000.0
                    empirical = table.get(tool["tool_name"], global_q)
                    k = index.get((int(round_row["round_pk"]), int(tool["tool_index"])))
                    missing += k is None
                    for source, values in by_source.items():
                        parts[source].append((offset, empirical if k is None else values[k]))
                    parts["tool_empirical"].append((offset, empirical))
                predictions[str(round_row["round_pk"])] = {
                    source: tlm.phase_quantiles(items) for source, items in parts.items()
                }
    return predictions, missing


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--replay-trace", type=Path, action="append", required=True)
    parser.add_argument("--metrics", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()

    # Every tlm helper reads the module-level grid at call time.
    tlm.ALPHAS = EXTENDED_ALPHAS

    # Same data and split as train_latency_model.main().
    traces = [json.loads(path.read_text()) for path in args.replay_trace]
    replay_ids = {s["session_id"] for trace in traces for s in trace["sessions"]}
    frame = tlm.add_history_features(tlm.load_calls(args.db))
    categories = {name: sorted(frame[name].astype(str).unique()) for name in tlm.CATEGORICAL}
    pool = sorted(set(frame["session_id"]) - replay_ids)
    random.Random(0).shuffle(pool)
    holdout_ids = set(pool[: len(pool) // 5])
    is_replay = frame["session_id"].isin(replay_ids)
    is_holdout = frame["session_id"].isin(holdout_ids)
    train, holdout, replay = frame[~is_replay & ~is_holdout], frame[is_holdout], frame[is_replay]

    models = tlm.train_models(train, categories)
    lgbm = [tlm.predict_quantiles(models, part, categories) for part in (holdout, replay)]
    lgbm_tac = tlv.lgbm_tac_quantiles(train, [holdout, replay], categories)
    table, global_q = tlm.tool_empirical_table(train)

    truth = holdout["latency_s"].to_numpy()
    empirical = np.vstack([table.get(name, global_q) for name in holdout["tool_name"]])
    predictions, missing = export_phases(
        traces, replay, {"lgbm": lgbm[1], "lgbm_tac": lgbm_tac[1]}, table, global_q
    )
    metrics = {
        "alphas": list(EXTENDED_ALPHAS),
        "train_calls": len(train),
        "holdout_calls": len(holdout),
        "holdout_sessions": len(holdout_ids),
        "replay_tool_calls_missing_features": missing,
        "results": [
            per_quantile_metrics("lgbm", lgbm[0], truth),
            per_quantile_metrics("lgbm_tac", lgbm_tac[0], truth),
            per_quantile_metrics("tool_empirical", empirical, truth),
        ],
    }
    args.metrics.write_text(json.dumps(metrics, indent=2) + "\n")
    args.predictions.write_text(json.dumps(predictions, indent=1, sort_keys=True) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
