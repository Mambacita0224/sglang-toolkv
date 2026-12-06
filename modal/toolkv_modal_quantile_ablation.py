"""Prepare the predictor-quantile ablation inputs on a Modal CPU container.

Downloads TraceLab v0.0.1 (checked against its published SHA-256), then
  * re-exports the held-out per-tool prior with p50/p75/p90/p95/p99, and
  * trains lgbm and lgbm_tac with the extended quantile grid
    (data_processing/train_quantile_ablation.py),
excluding the 261 replay-eligible sessions exactly as toolkv_modal_prepare_261.py
does.  Outputs are written into data_processing/data/.

    modal run toolkv_modal_quantile_ablation.py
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
DB_URL = "https://github.com/uw-syfi/TraceLab/releases/download/v0.0.1/syfi_coding_trace.duckdb"
DB_SHA256 = "97715265367cc72376475f5d444c8e1900b88cab1482aa7b9a742894d9f15619"
TRACE = "tracelab_complete_sessions_261.json"
OUTPUTS = (
    "tracelab_latency_prior_261_holdout_q.json",
    "tracelab_latency_qabl_261_metrics.json",
    "tracelab_phase_quantiles_261_qabl.json",
)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("duckdb==1.1.3", "lightgbm==4.5.0", "pandas==2.2.3", "numpy==2.1.3")
    .add_local_dir(TOOLKV_DIR, remote_path="/toolkv", ignore=["**/__pycache__/**", "**/*.pyc"])
)
app = modal.App("toolkv-quantile-ablation")


@app.function(image=image, cpu=8, memory=32 * 1024, timeout=90 * 60)
def prepare() -> list[str]:
    db = Path("/tmp/syfi_coding_trace.duckdb")
    urllib.request.urlretrieve(DB_URL, db)
    digest = hashlib.sha256(db.read_bytes()).hexdigest()
    if digest != DB_SHA256:
        raise RuntimeError(f"checksum mismatch: {digest}")
    prior, metrics, predictions = (f"/tmp/{name}" for name in OUTPUTS)
    subprocess.run(
        ["python3", "/toolkv/export_latency_prior.py", "--db", str(db),
         "--exclude-trace", f"/toolkv/data/{TRACE}", "--output", prior],
        check=True,
    )
    subprocess.run(
        ["python3", "/toolkv/train_quantile_ablation.py", "--db", str(db),
         "--replay-trace", f"/toolkv/data/{TRACE}", "--metrics", metrics, "--predictions", predictions],
        check=True,
    )
    return [Path(f"/tmp/{name}").read_text() for name in OUTPUTS]


@app.local_entrypoint()
def main() -> None:
    for name, content in zip(OUTPUTS, prepare.remote()):
        (DATA_DIR / name).write_text(content)
        print(f"saved {DATA_DIR / name}")
    metrics = json.loads((DATA_DIR / OUTPUTS[1]).read_text())
    for result in metrics["results"]:
        print(result["predictor"], json.dumps(result["per_quantile"]))
