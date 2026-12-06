"""Generate independent LightGBM P95 artifacts for the 261-session trace.

Usage:
    modal run toolkv_modal_prepare_p95.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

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
METRICS = "tracelab_latency_model_261_p95_metrics.json"
QUANTILES = "tracelab_phase_quantiles_261_p95.json"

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

app = modal.App("toolkv-prepare-p95")


def _download_database() -> Path:
    db = Path("/tmp/syfi_coding_trace.duckdb")
    urllib.request.urlretrieve(DB_URL, db)
    digest = hashlib.sha256(db.read_bytes()).hexdigest()
    if digest != DB_SHA256:
        raise RuntimeError(f"checksum mismatch: {digest}")
    return db


@app.function(image=image, cpu=8, memory=32 * 1024, timeout=90 * 60)
def prepare() -> tuple[str, str]:
    db = _download_database()
    metrics_path = Path("/tmp") / METRICS
    quantiles_path = Path("/tmp") / QUANTILES
    subprocess.run(
        [
            "python3",
            "/toolkv/train_latency_model_p95.py",
            "--db",
            str(db),
            "--replay-trace",
            f"/toolkv/data/{TRACE}",
            "--metrics",
            str(metrics_path),
            "--predictions",
            str(quantiles_path),
        ],
        check=True,
    )
    return metrics_path.read_text(), quantiles_path.read_text()


@app.local_entrypoint()
def main() -> None:
    metrics, quantiles = prepare.remote()
    for name, content in ((METRICS, metrics), (QUANTILES, quantiles)):
        path = DATA_DIR / name
        path.write_text(content)
        print(f"saved {path}")

    summary = json.loads(metrics)
    print(
        json.dumps(
            {
                "train_calls": summary["train_calls"],
                "holdout_calls": summary["holdout_calls"],
                "holdout_sessions": summary["holdout_sessions"],
            },
            indent=2,
            sort_keys=True,
        )
    )
