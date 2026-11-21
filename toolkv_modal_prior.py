"""Build the held-out tool-latency prior from TraceLab v0.0.1 on a Modal CPU container.

The 100 MB DuckDB file is downloaded and checked against its published SHA-256
inside the container; only the small prior JSON comes back.

    modal run toolkv_modal_prior.py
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
OUTPUT = "tracelab_latency_prior.json"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("duckdb==1.1.3")
    .add_local_dir(REPO_ROOT / "benchmark/toolkv", remote_path="/toolkv", ignore=["**/__pycache__/**"])
)
app = modal.App("toolkv-latency-prior")


@app.function(image=image, cpu=2, memory=8 * 1024, timeout=20 * 60)
def build_prior() -> str:
    db = Path("/tmp/syfi_coding_trace.duckdb")
    urllib.request.urlretrieve(DB_URL, db)
    digest = hashlib.sha256(db.read_bytes()).hexdigest()
    if digest != DB_SHA256:
        raise RuntimeError(f"checksum mismatch: {digest}")
    excludes = [arg for trace in TRACES for arg in ("--exclude-trace", f"/toolkv/{trace}")]
    subprocess.run(
        ["python3", "/toolkv/export_latency_prior.py", "--db", str(db), *excludes, "--output", f"/tmp/{OUTPUT}"],
        check=True,
    )
    return Path(f"/tmp/{OUTPUT}").read_text()


@app.local_entrypoint()
def main() -> None:
    prior = build_prior.remote()
    path = REPO_ROOT / "benchmark/toolkv" / OUTPUT
    path.write_text(prior)
    tools = json.loads(prior)["tools"]
    print(f"saved {path} ({len(tools)} tools)")
    for name, stats in sorted(tools.items(), key=lambda kv: -kv[1]["n"])[:15]:
        print(f"  {name:20s} n={stats['n']:>7} p50={stats['p50_s']:.2f}s p90={stats['p90_s']:.2f}s")
