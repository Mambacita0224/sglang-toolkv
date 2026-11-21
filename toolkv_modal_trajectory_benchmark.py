"""Run the complete TraceLab trajectory replay on one Modal H100."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen

import modal


APP_NAME = "sglang-toolkv-trajectory-replay"
MODEL = "Qwen/Qwen3-4B"
PORT = 30000
HF_CACHE = "/cache/huggingface"
REMOTE_REPO = "/sgl-workspace/sglang"
REMOTE_RESULTS = "/tmp/toolkv-trajectory-results"
STOCK_SGLANG = "/opt/stock-sglang"
REPO_ROOT = Path(__file__).resolve().parent

image = (
    modal.Image.from_registry("lmsysorg/sglang:dev")
    .run_commands(
        f"mkdir -p {STOCK_SGLANG}",
        f"cp -a {REMOTE_REPO}/python/sglang {STOCK_SGLANG}/sglang",
    )
    .add_local_dir(
        REPO_ROOT / "python/sglang",
        remote_path=f"{REMOTE_REPO}/python/sglang",
        ignore=["**/__pycache__/**", "**/*.pyc"],
    )
    .add_local_dir(
        REPO_ROOT / "benchmark/toolkv",
        remote_path=f"{REMOTE_REPO}/benchmark/toolkv",
        ignore=["**/__pycache__/**", "**/*.pyc"],
    )
)

app = modal.App(APP_NAME)
hf_cache = modal.Volume.from_name("scottyrl-hf-cache", create_if_missing=True)


def wait_for_server(process: subprocess.Popen) -> None:
    deadline = time.monotonic() + 20 * 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"SGLang exited during startup: {process.returncode}")
        try:
            with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as response:
                if response.status == 200:
                    return
        except (OSError, URLError):
            pass
        time.sleep(5)
    raise TimeoutError("SGLang did not become healthy within 20 minutes")


def stop_server(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


@app.function(
    image=image,
    gpu="H100",
    cpu=16,
    memory=64 * 1024,
    timeout=3 * 60 * 60,
    volumes={HF_CACHE: hf_cache},
)
def benchmark(policies: str, time_scale: float, trace_name: str) -> dict:
    selected = [policy.strip() for policy in policies.split(",") if policy.strip()]
    allowed = {"stock_lru", "lru", "tlru", "session_refs", "toolkv"}
    unknown = set(selected) - allowed
    if unknown:
        raise ValueError(f"Unknown policies: {sorted(unknown)}")
    stock_environment = {
        **os.environ,
        "HF_HOME": HF_CACHE,
        "PYTHONPATH": STOCK_SGLANG,
    }
    modified_environment = {
        **stock_environment,
        "PYTHONPATH": f"{REMOTE_REPO}/python",
    }
    Path(REMOTE_RESULTS).mkdir(parents=True, exist_ok=True)
    results = {}
    for policy in selected:
        command = [
            "python3",
            "-m",
            "sglang.launch_server",
            "--model-path",
            MODEL,
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--max-running-requests",
            "30",
            "--context-length",
            "32768",
            "--chunked-prefill-size",
            "8192",
            "--random-seed",
            "42",
        ]
        if policy != "stock_lru":
            command.extend(
                [
                    "--radix-eviction-policy",
                    "tlru" if policy == "tlru" else "lru",
                ]
            )
        if policy in {"session_refs", "toolkv"}:
            command.append("--enable-session-radix-cache")
        print(f">>> launching {policy}: {' '.join(command)}", flush=True)
        server_environment = (
            stock_environment if policy == "stock_lru" else modified_environment
        )
        server_cwd = "/tmp" if policy == "stock_lru" else REMOTE_REPO
        process = subprocess.Popen(
            command, cwd=server_cwd, env=server_environment
        )
        try:
            wait_for_server(process)
            output = f"{REMOTE_RESULTS}/{policy}.json"
            subprocess.run(
                [
                    "python3",
                    "benchmark/toolkv/trajectory_replay.py",
                    "--base-url",
                    f"http://127.0.0.1:{PORT}",
                    "--tokenizer",
                    MODEL,
                    "--policy",
                    policy,
                    "--trace",
                    f"benchmark/toolkv/{trace_name}",
                    "--max-active-sessions",
                    "30",
                    "--time-scale",
                    str(time_scale),
                    "--timeout",
                    "7200",
                    "--output",
                    output,
                ],
                cwd=REMOTE_REPO,
                env=stock_environment,
                check=True,
                text=True,
            )
            results[policy] = json.loads(Path(output).read_text())
        finally:
            stop_server(process)
            time.sleep(5)
    comparison = {
        policy: result["summary"] for policy, result in results.items()
    }
    print(json.dumps(comparison, indent=2, sort_keys=True), flush=True)
    return {"model": MODEL, "gpu": "H100", "results": results, "comparison": comparison}


@app.local_entrypoint()
def main(
    policies: str = "stock_lru,session_refs,toolkv",
    time_scale: float = 1.0,
    trace_name: str = "tracelab_complete_sessions_30.json",
    output_name: str = "toolkv_trajectory_benchmark_results_30.json",
) -> None:
    result = benchmark.remote(policies, time_scale, trace_name)
    output = REPO_ROOT / output_name
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"Saved {output}")
