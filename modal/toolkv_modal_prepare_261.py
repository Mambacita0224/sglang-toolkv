"""Create a separate 261-session ToolKV replay dataset and predictors on Modal.

This leaves the existing 10/30-session traces and their predictor artifacts
untouched.  The generated prior and LightGBM models exclude all 261 replay
sessions, preventing test-session leakage.

Usage:
    modal run toolkv_modal_prepare_261.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

import modal


REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLKV_DIR = REPO_ROOT / "data_processing"
DATA_DIR = TOOLKV_DIR / "data"
DB_URL = (
    "https://github.com/uw-syfi/TraceLab/releases/download/v0.0.1/"
    "syfi_coding_trace.duckdb"
)
DB_SHA256 = "97715265367cc72376475f5d444c8e1900b88cab1482aa7b9a742894d9f15619"

TRACE = "tracelab_complete_sessions_261.json"
PRIOR = "tracelab_latency_prior_261_holdout.json"
METRICS = "tracelab_latency_model_261_metrics.json"
QUANTILES = "tracelab_phase_quantiles_261.json"


image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "duckdb==1.1.3",
        "lightgbm==4.5.0",
        "pandas==2.2.3",
        "numpy==2.1.3",
    )
    .add_local_dir(
        TOOLKV_DIR,
        remote_path="/toolkv",
        ignore=["**/__pycache__/**", "**/*.pyc"],
    )
)

app = modal.App("toolkv-prepare-261")


def _download_database() -> Path:
    db = Path("/tmp/syfi_coding_trace.duckdb")
    urllib.request.urlretrieve(DB_URL, db)
    digest = hashlib.sha256(db.read_bytes()).hexdigest()
    if digest != DB_SHA256:
        raise RuntimeError(f"checksum mismatch: {digest}")
    return db


@app.function(image=image, cpu=8, memory=32 * 1024, timeout=90 * 60)
def prepare() -> tuple[str, str, str, str]:
    db = _download_database()
    trace_path = Path("/tmp") / TRACE
    prior_path = Path("/tmp") / PRIOR
    metrics_path = Path("/tmp") / METRICS
    quantiles_path = Path("/tmp") / QUANTILES

    subprocess.run(
        [
            "python3",
            "/toolkv/tracelab_trajectories.py",
            "--db",
            str(db),
            "--output",
            str(trace_path),
            "--sample-size",
            "261",
            "--sample-seed",
            "42",
            "--min-pause-seconds",
            "10",
            "--max-pause-seconds",
            "3600",
            "--max-context-tokens",
            "32768",
            "--require-resume",
        ],
        check=True,
    )

    subprocess.run(
        [
            "python3",
            "/toolkv/export_latency_prior.py",
            "--db",
            str(db),
            "--exclude-trace",
            str(trace_path),
            "--output",
            str(prior_path),
        ],
        check=True,
    )

    subprocess.run(
        [
            "python3",
            "/toolkv/train_latency_model.py",
            "--db",
            str(db),
            "--replay-trace",
            str(trace_path),
            "--metrics",
            str(metrics_path),
            "--predictions",
            str(quantiles_path),
        ],
        check=True,
    )

    return tuple(
        path.read_text()
        for path in (trace_path, prior_path, metrics_path, quantiles_path)
    )


@app.local_entrypoint()
def main() -> None:
    trace, prior, metrics, quantiles = prepare.remote()
    outputs = {
        TRACE: trace,
        PRIOR: prior,
        METRICS: metrics,
        QUANTILES: quantiles,
    }
    for name, content in outputs.items():
        path = DATA_DIR / name
        path.write_text(content)
        print(f"saved {path}")

    trace_summary = json.loads(trace)
    model_summary = json.loads(metrics)
    print(json.dumps(trace_summary["selection"], indent=2, sort_keys=True))
    print(json.dumps(trace_summary["summary"], indent=2, sort_keys=True))
    print(
        json.dumps(
            {
                "train_calls": model_summary["train_calls"],
                "holdout_calls": model_summary["holdout_calls"],
                "holdout_sessions": model_summary["holdout_sessions"],
            },
            indent=2,
            sort_keys=True,
        )
    )
