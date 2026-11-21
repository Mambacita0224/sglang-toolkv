"""Run the ToolKV patch and a Qwen3-4B SGLang server on Modal.

Usage:
    modal run toolkv_modal_verify.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

import modal


APP_NAME = "sglang-toolkv-qwen3-4b-verify"
MODEL = "Qwen/Qwen3-4B"
PORT = 30000
HF_CACHE = "/cache/huggingface"
REPO_ROOT = Path(__file__).resolve().parent

image = (
    modal.Image.from_registry("lmsysorg/sglang:dev")
    .add_local_dir(
        REPO_ROOT / "python/sglang",
        remote_path="/sgl-workspace/sglang/python/sglang",
        ignore=["**/__pycache__/**", "**/*.pyc"],
    )
    .add_local_file(
        REPO_ROOT / "test/registered/unit/mem_cache/test_session_unified_radix_cache.py",
        remote_path=(
            "/sgl-workspace/sglang/test/registered/unit/mem_cache/"
            "test_session_unified_radix_cache.py"
        ),
    )
)

app = modal.App(APP_NAME)
hf_cache = modal.Volume.from_name("scottyrl-hf-cache", create_if_missing=True)


def request_json(method: str, path: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=body,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        raw = response.read()
        return json.loads(raw.decode("utf-8")) if raw else {}


@app.function(
    image=image,
    gpu="H100",
    cpu=8,
    memory=48 * 1024,
    timeout=40 * 60,
    volumes={HF_CACHE: hf_cache},
)
def verify() -> dict:
    repo = "/sgl-workspace/sglang"
    environment = {
        **os.environ,
        "HF_HOME": HF_CACHE,
        "PYTHONPATH": f"{repo}/python:{os.environ.get('PYTHONPATH', '')}",
    }

    unit_test = subprocess.run(
        [
            "python3",
            "test/registered/unit/mem_cache/test_session_unified_radix_cache.py",
        ],
        cwd=repo,
        env=environment,
        text=True,
        capture_output=True,
    )
    print(unit_test.stdout, flush=True)
    print(unit_test.stderr, flush=True)
    if unit_test.returncode != 0:
        raise RuntimeError(f"ToolKV unit test failed with code {unit_test.returncode}")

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
        "--enable-session-radix-cache",
        "--mem-fraction-static",
        "0.70",
        "--max-running-requests",
        "16",
    ]
    print(">>> launching:", " ".join(command), flush=True)
    process = subprocess.Popen(command, cwd=repo, env=environment)

    try:
        deadline = time.monotonic() + 25 * 60
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(
                    f"SGLang exited during startup with code {process.returncode}"
                )
            try:
                with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as response:
                    if response.status == 200:
                        break
            except (OSError, URLError):
                pass
            time.sleep(5)
        else:
            raise TimeoutError("SGLang did not become healthy within 25 minutes")

        session_id = "toolkv-modal-smoke"
        generation = request_json(
            "POST",
            "/generate",
            {
                "text": "Reply with exactly the word OK.",
                "session_id": session_id,
                "sampling_params": {
                    "temperature": 0,
                    "max_new_tokens": 8,
                },
            },
        )
        request_json(
            "POST",
            "/update_session_retention",
            {
                "session_id": session_id,
                "expected_resume_seconds": 2.0,
                "recompute_tokens": 1024,
            },
        )
        request_json(
            "POST",
            "/update_session_retention",
            {"session_id": session_id},
        )
        request_json("POST", "/close_session", {"session_id": session_id})

        result = {
            "ok": True,
            "model": MODEL,
            "gpu": "H100",
            "unit_test": "passed",
            "server_health": "passed",
            "retention_api": "set-and-clear passed",
            "generated_text": generation.get("text"),
            "meta_info": generation.get("meta_info"),
        }
        print(json.dumps(result, indent=2, ensure_ascii=False), flush=True)
        return result
    finally:
        process.terminate()
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@app.local_entrypoint()
def main() -> None:
    result = verify.remote()
    print(json.dumps(result, indent=2, ensure_ascii=False))
