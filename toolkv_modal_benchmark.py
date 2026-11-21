"""Run the controlled ToolKV replay on one Modal H100.

Examples:
    modal run toolkv_modal_benchmark.py --policies toolkv
    modal run toolkv_modal_benchmark.py --policies lru,tlru,session_refs,toolkv
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen

import modal


APP_NAME = "sglang-toolkv-controlled-replay"
MODEL = "Qwen/Qwen3-4B"
PORT = 30000
HF_CACHE = "/cache/huggingface"
REMOTE_REPO = "/sgl-workspace/sglang"
REMOTE_RESULTS = "/tmp/toolkv-results"
REPO_ROOT = Path(__file__).resolve().parent

image = (
    modal.Image.from_registry("lmsysorg/sglang:dev")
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
    allowed = {"lru", "tlru", "session_refs", "toolkv"}
    unknown = set(selected) - allowed
    if unknown:
        raise ValueError(f"Unknown policies: {sorted(unknown)}")
    environment = {
        **os.environ,
        "HF_HOME": HF_CACHE,
        "PYTHONPATH": f"{REMOTE_REPO}/python:{os.environ.get('PYTHONPATH', '')}",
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
            "--mem-fraction-static",
            "0.70",
            "--max-total-tokens",
            "175000",
            "--max-running-requests",
            "10",
            "--context-length",
            "32768",
            "--chunked-prefill-size",
            "8192",
            "--radix-eviction-policy",
            "tlru" if policy == "tlru" else "lru",
        ]
        if policy in {"session_refs", "toolkv"}:
            command.append("--enable-session-radix-cache")
        print(f">>> launching {policy}: {' '.join(command)}", flush=True)
        process = subprocess.Popen(command, cwd=REMOTE_REPO, env=environment)
        try:
            wait_for_server(process)
            output = f"{REMOTE_RESULTS}/{policy}.json"
            replay = subprocess.run(
                [
                    "python3",
                    "benchmark/toolkv/replay.py",
                    "--base-url",
                    f"http://127.0.0.1:{PORT}",
                    "--tokenizer",
                    MODEL,
                    "--policy",
                    policy,
                    "--trace",
                    f"benchmark/toolkv/{trace_name}",
                    "--max-active-sessions",
                    "16",
                    "--time-scale",
                    str(time_scale),
                    "--output",
                    output,
                ],
                cwd=REMOTE_REPO,
                env=environment,
                check=True,
                text=True,
            )
            del replay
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
    policies: str = "lru,toolkv",
    time_scale: float = 1.0,
    trace_name: str = "tracelab_gt10s_sample_10.json",
    output_name: str = "toolkv_benchmark_results.json",
) -> None:
    result = benchmark.remote(policies, time_scale, trace_name)
    output = REPO_ROOT / output_name
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"Saved {output}")
