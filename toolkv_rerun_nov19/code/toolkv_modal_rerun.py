"""Rerun the ToolKV controlled and trajectory replays: fresh repetitions on Modal H100s.

Differences from toolkv_modal_benchmark.py / toolkv_modal_trajectory_benchmark.py:
- Reinstalls sglang-kernel==0.4.10 (the version python/pyproject.toml pins). The
  current lmsysorg/sglang:dev image ships 0.4.11, which has no sgl_kernel.flash_attn.
- The LRU baseline is the patched code with no hints (no stock-image copy), so every
  policy runs the same SGLang build.
- T-LRU runs with an explicit --radix-eviction-policy-config at three thresholds.
- Each policy's result is written to a Modal Volume as soon as it finishes; a rerun of
  the same (tag, workload, rep) skips policies that already have a result.
- Deploy + spawn, so runs survive the local client disconnecting.

Server flags, replay flags and traces are copied from the two original launchers.

Usage:
    modal deploy toolkv_modal_rerun.py
    python toolkv_modal_rerun.py smoke
    python toolkv_modal_rerun.py launch --tag nov19 --reps 1,2,3
    python toolkv_modal_rerun.py status --tag nov19
    modal volume get toolkv-rerun-results nov19 ./toolkv_rerun_nov19
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen

import modal


APP_NAME = "toolkv-rerun"
MODEL = "Qwen/Qwen3-4B"
PORT = 30000
HF_CACHE = "/cache/huggingface"
RESULTS = "/results"
REMOTE_REPO = "/sgl-workspace/sglang"
REPO_ROOT = Path(__file__).resolve().parent
KERNEL_PIN = "sglang-kernel==0.4.10"

image = (
    modal.Image.from_registry("lmsysorg/sglang:dev")
    .run_commands(f"/opt/sglang/bin/pip install {KERNEL_PIN} --force-reinstall --no-deps")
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
results_volume = modal.Volume.from_name("toolkv-rerun-results", create_if_missing=True)

# name -> (radix eviction policy, T-LRU threshold or None, session radix cache, replay --policy)
POLICIES = {
    "lru": ("lru", None, False, "lru"),
    "tlru_3700": ("tlru", 3700, False, "tlru"),
    "tlru_7400": ("tlru", 7400, False, "tlru"),
    "tlru_14800": ("tlru", 14800, False, "tlru"),
    "session_refs": ("lru", None, True, "session_refs"),
    "toolkv": ("lru", None, True, "toolkv"),
}

CONTROLLED_SERVER = [
    "--mem-fraction-static", "0.70",
    "--max-total-tokens", "175000",
    "--max-running-requests", "10",
    "--context-length", "32768",
    "--chunked-prefill-size", "8192",
]

WORKLOADS = {
    # toolkv_modal_benchmark.py
    "controlled": {
        "server": CONTROLLED_SERVER,
        "replay": "benchmark/toolkv/replay.py",
        "replay_args": [
            "--trace", "benchmark/toolkv/tracelab_gt10s_sample_10.json",
            "--max-active-sessions", "16",
            "--time-scale", "1.0",
        ],
        # every resume appends --tool-tokens (128) tokens
        "next_prompt_estimate": 128,
    },
    # toolkv_modal_trajectory_benchmark.py
    "trajectory": {
        "server": [
            "--max-running-requests", "30",
            "--context-length", "32768",
            "--chunked-prefill-size", "8192",
            "--random-seed", "42",
        ],
        "replay": "benchmark/toolkv/trajectory_replay.py",
        "replay_args": [
            "--trace", "benchmark/toolkv/tracelab_complete_sessions_30.json",
            "--max-active-sessions", "30",
            "--time-scale", "1.0",
            "--timeout", "7200",
        ],
        # mean newly_append_tokens over the 136 resume rounds of the 30-session trace
        "next_prompt_estimate": 2129,
    },
    # short functional check: 3 synthetic sessions, 5 s long wait, no evictions expected
    "smoke": {
        "server": CONTROLLED_SERVER,
        "replay": "benchmark/toolkv/replay.py",
        "replay_args": [
            "--sessions", "3",
            "--short-sessions", "2",
            "--long-wait", "5",
            "--private-tokens", "4096",
            "--max-active-sessions", "3",
        ],
        "next_prompt_estimate": 128,
    },
}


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


def server_command(workload: str, policy: str) -> list[str]:
    eviction, threshold, session_cache, _ = POLICIES[policy]
    command = [
        "python3", "-m", "sglang.launch_server",
        "--model-path", MODEL,
        "--host", "127.0.0.1",
        "--port", str(PORT),
        *WORKLOADS[workload]["server"],
        "--radix-eviction-policy", eviction,
    ]
    if threshold is not None:
        config = {
            "threshold": threshold,
            "next_prompt_estimate": WORKLOADS[workload]["next_prompt_estimate"],
        }
        command += ["--radix-eviction-policy-config", json.dumps(config)]
    if session_cache:
        command.append("--enable-session-radix-cache")
    return command


def run_policy(workload: str, policy: str, rep: int, out_dir: Path) -> None:
    environment = {
        **os.environ,
        "HF_HOME": HF_CACHE,
        "PYTHONPATH": f"{REMOTE_REPO}/python",
    }
    command = server_command(workload, policy)
    scratch = Path("/tmp/toolkv-rerun")
    scratch.mkdir(parents=True, exist_ok=True)
    server_log = scratch / f"{policy}.server.log"
    replay_log = scratch / f"{policy}.replay.log"
    output = scratch / f"{policy}.json"
    started = time.time()
    print(f">>> {workload} rep{rep} {policy}: {' '.join(command)}", flush=True)
    try:
        with open(server_log, "w") as log:
            process = subprocess.Popen(
                command, cwd=REMOTE_REPO, env=environment, stdout=log, stderr=subprocess.STDOUT
            )
            try:
                wait_for_server(process)
                healthy = time.time()
                print(f">>> {workload} rep{rep} {policy}: healthy after {healthy - started:.0f}s", flush=True)
                with open(replay_log, "w") as replay_out:
                    subprocess.run(
                        [
                            "python3", WORKLOADS[workload]["replay"],
                            "--base-url", f"http://127.0.0.1:{PORT}",
                            "--tokenizer", MODEL,
                            "--policy", POLICIES[policy][3],
                            *WORKLOADS[workload]["replay_args"],
                            "--output", str(output),
                        ],
                        cwd=REMOTE_REPO,
                        env=environment,
                        stdout=replay_out,
                        stderr=subprocess.STDOUT,
                        check=True,
                        text=True,
                    )
            finally:
                stop_server(process)
                time.sleep(5)
        result = json.loads(output.read_text())
        result["rerun"] = {
            "policy": policy,
            "workload": workload,
            "rep": rep,
            "server_command": command,
            "kernel_pin": KERNEL_PIN,
            "gpu": "H100",
            "startup_s": healthy - started,
            "wall_s": time.time() - started,
        }
        (out_dir / f"{policy}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(f">>> {workload} rep{rep} {policy}: done in {time.time() - started:.0f}s", flush=True)
    finally:
        for log_path in (server_log, replay_log):
            if log_path.exists():
                shutil.copy(log_path, out_dir / log_path.name)
        results_volume.commit()


@app.function(
    image=image,
    gpu="H100",
    cpu=16,
    memory=64 * 1024,
    timeout=4 * 60 * 60,
    volumes={HF_CACHE: hf_cache, RESULTS: results_volume},
)
def run_rep(tag: str, workload: str, rep: int, policies: list[str] | None = None) -> dict:
    names = list(policies or POLICIES)
    # Rotate the order per repetition so no policy always runs first or last.
    shift = (2 * (rep - 1)) % len(names)
    names = names[shift:] + names[:shift]
    out_dir = Path(RESULTS) / tag / workload / f"rep{rep}"
    out_dir.mkdir(parents=True, exist_ok=True)
    status = {}
    for policy in names:
        if (out_dir / f"{policy}.json").exists():
            status[policy] = "exists"
            continue
        try:
            run_policy(workload, policy, rep, out_dir)
            status[policy] = "ok"
        except Exception as exc:  # keep going; the error is saved next to the logs
            status[policy] = f"error: {exc!r}"
            (out_dir / f"{policy}.error.txt").write_text(repr(exc) + "\n")
            results_volume.commit()
            print(f">>> {workload} rep{rep} {policy}: FAILED {exc!r}", flush=True)
    (out_dir / "status.json").write_text(json.dumps(status, indent=2) + "\n")
    results_volume.commit()
    return status


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("smoke", "launch", "status"))
    parser.add_argument("--tag", default="nov19")
    parser.add_argument("--reps", default="1,2,3")
    parser.add_argument("--workloads", default="trajectory,controlled")
    parser.add_argument("--policies", default=",".join(POLICIES))
    args = parser.parse_args()
    function = modal.Function.from_name(APP_NAME, "run_rep")
    if args.command == "smoke":
        print(json.dumps(function.remote("smoke", "smoke", 1, ["tlru_7400", "toolkv"]), indent=2))
        return
    if args.command == "launch":
        policies = [name for name in args.policies.split(",") if name]
        calls = {}
        for workload in args.workloads.split(","):
            for rep in (int(r) for r in args.reps.split(",")):
                call = function.spawn(args.tag, workload, rep, policies)
                calls[f"{workload}/rep{rep}"] = call.object_id
                print(f"spawned {workload} rep{rep}: {call.object_id}", flush=True)
        record = REPO_ROOT / f"toolkv_rerun_{args.tag}_calls.json"
        record.write_text(json.dumps(calls, indent=2) + "\n")
        print(f"saved call ids to {record}")
        return
    record = json.loads((REPO_ROOT / f"toolkv_rerun_{args.tag}_calls.json").read_text())
    for name, call_id in record.items():
        try:
            outcome = modal.FunctionCall.from_id(call_id).get(timeout=0)
            print(name, json.dumps(outcome))
        except TimeoutError:
            print(name, "running")
        except Exception as exc:
            print(name, f"failed: {exc!r}")


if __name__ == "__main__":
    main()
