#!/usr/bin/env python3
"""Train the history-free LightGBM tool-latency predictor and export its phase hints.

``lgbm_tac`` is train_latency_model.py's LightGBM without the session-history
features: it sees the tool name, the call's arguments (input length, the
round's parallel fan-out, tool index) and context (provider, model, context
tokens, round position).  Everything else is shared with train_latency_model.py:
the query, the replay-session exclusion, the 80/20 session split, the
quantiles, the hyperparameters and the phase composition.

    python train_latency_variants.py --db syfi_coding_trace.duckdb \
        --replay-trace tracelab_complete_sessions_261.json \
        --metrics tracelab_latency_variants_261_metrics.json \
        --predictions tracelab_phase_quantiles_261_variants.json

The predictions replay with ``--hint-mode lgbm_tac_p90``.  LightGBM training is
multi-threaded and not bit-for-bit reproducible, so a rerun gives slightly
different quantiles; the committed predictions are the ones the GPU runs used.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

import train_latency_model as tlm

HISTORY = ("n_prev_same", "prev_same_log", "mean_prev_same_log", "prev_any_log", "n_prev_any")
CATEGORICAL = ("tool_name", "provider", "model")
# Column order matters for LightGBM's feature sampling; this order produced the committed predictions.
NUMERIC = ("log_input_chars", "n_tools_in_round", "tool_index", "log_context_tokens", "round_position")
assert set(NUMERIC) | set(HISTORY) == set(tlm.NUMERIC)


def lgbm_tac_quantiles(train, frames, categories) -> list[np.ndarray]:
    """train_latency_model's LightGBM with the history features removed (its module-level lists are swapped in)."""
    saved = tlm.CATEGORICAL, tlm.NUMERIC
    tlm.CATEGORICAL, tlm.NUMERIC = CATEGORICAL, NUMERIC
    try:
        models = tlm.train_models(train, categories)
        return [tlm.predict_quantiles(models, frame, categories) for frame in frames]
    finally:
        tlm.CATEGORICAL, tlm.NUMERIC = saved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--replay-trace", type=Path, action="append", required=True)
    parser.add_argument("--metrics", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()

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

    held_q, replay_q = lgbm_tac_quantiles(train, [holdout, replay], categories)
    truth = holdout["latency_s"].to_numpy()
    result = tlm.evaluate("lgbm_tac", held_q, truth)
    long = truth > 10
    p90 = held_q[:, tlm.ALPHAS.index(0.9)]
    rank = lambda values: pd.Series(values).rank().to_numpy()  # noqa: E731
    result["spearman_p90"] = float(np.corrcoef(rank(p90), rank(truth))[0, 1])
    result["spearman_p90_calls_over_10s"] = float(np.corrcoef(rank(p90[long]), rank(truth[long]))[0, 1])

    table, global_q = tlm.tool_empirical_table(train)
    by_call = {
        (int(rpk), int(ti)): k for k, (rpk, ti) in enumerate(zip(replay["round_pk"], replay["tool_index"]))
    }
    predictions, missing = {}, 0
    for trace in traces:
        for session in trace["sessions"]:
            for round_row in session["rounds"]:
                tools = round_row["tools"]
                if not tools:
                    continue
                parts = []
                for tool in tools:
                    offset = float(tool["emitted_offset_ms"] or 0.0) / 1000.0
                    k = by_call.get((int(round_row["round_pk"]), int(tool["tool_index"])))
                    if k is None:
                        missing += 1
                        parts.append((offset, table.get(tool["tool_name"], global_q)))
                    else:
                        parts.append((offset, replay_q[k]))
                predictions[str(round_row["round_pk"])] = {"lgbm_tac": tlm.phase_quantiles(parts)}

    metrics = {
        "train_calls": len(train),
        "holdout_calls": len(holdout),
        "holdout_sessions": len(holdout_ids),
        "replay_tool_calls_missing_features": missing,
        "results": [result],
    }
    args.metrics.write_text(json.dumps(metrics, indent=2) + "\n")
    args.predictions.write_text(json.dumps(predictions, indent=1, sort_keys=True) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
