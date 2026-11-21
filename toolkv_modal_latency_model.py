"""Train the feature-based tool-latency quantile model on a Modal CPU container.

Downloads TraceLab v0.0.1 (checked against its published SHA-256), trains
benchmark/toolkv/train_latency_model.py, and writes the metrics and the replay
phase quantiles back into benchmark/toolkv/.

    modal run toolkv_modal_latency_model.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

import modal

REPO_ROOT = Path(__file__).resolve().parent
DB_URL = "https://github.com/uw-syfi/TraceLab/releases/download/v0.0.1/syfi_coding_trace.duckdb"
DB_SHA256 = "97715265367cc72376475f5d444c8e1900b88cab1482aa7b9a742894d9f15619"
TRACES = ("tracelab_complete_sessions_10.json", "tracelab_complete_sessions_30.json")
METRICS = "tracelab_latency_model_metrics.json"
PREDICTIONS = "tracelab_phase_quantiles.json"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("duckdb==1.1.3", "lightgbm==4.5.0", "pandas==2.2.3", "numpy==2.1.3")
    .add_local_dir(REPO_ROOT / "benchmark/toolkv", remote_path="/toolkv", ignore=["**/__pycache__/**"])
)
app = modal.App("toolkv-latency-model")


@app.function(image=image, cpu=8, memory=32 * 1024, timeout=60 * 60)
def train() -> tuple[str, str]:
    db = Path("/tmp/syfi_coding_trace.duckdb")
    urllib.request.urlretrieve(DB_URL, db)
    digest = hashlib.sha256(db.read_bytes()).hexdigest()
    if digest != DB_SHA256:
        raise RuntimeError(f"checksum mismatch: {digest}")
    traces = [arg for trace in TRACES for arg in ("--replay-trace", f"/toolkv/{trace}")]
    subprocess.run(
        ["python3", "/toolkv/train_latency_model.py", "--db", str(db), *traces,
         "--metrics", f"/tmp/{METRICS}", "--predictions", f"/tmp/{PREDICTIONS}"],
        check=True,
    )
    return Path(f"/tmp/{METRICS}").read_text(), Path(f"/tmp/{PREDICTIONS}").read_text()


@app.local_entrypoint()
def main() -> None:
    metrics, predictions = train.remote()
    out = REPO_ROOT / "benchmark/toolkv"
    (out / METRICS).write_text(metrics)
    (out / PREDICTIONS).write_text(predictions)
    print(json.dumps(json.loads(metrics)["results"], indent=2))
    print(f"saved {out / METRICS} and {out / PREDICTIONS}")
