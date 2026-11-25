"""P0 ToolKV experiment matrix on Modal: baselines x hint modes x seeds x KV caps.

Each job runs in its own H100 container (one SGLang server, one replay), so the
matrix fans out in parallel.  Results land in ``toolkv_p0_results/<tag>.json``
and are aggregated by ``benchmark/toolkv/analyze_p0.py``.

Job spec: ``policy[:hint_mode[~score_mode]]@seed[#cap]`` separated by commas, e.g.
    lru@1,toolkv:predicted@1#200000,toolkv:oracle~remaining@2

All arms run the patched build (``lru`` is the no-hint baseline); the current
dev image needs sglang-kernel pinned back to 0.4.10 for ``sgl_kernel.flash_attn``.
Each result is also committed to the ``toolkv-p0-results`` Modal Volume, so a
disconnected client can recover it with ``modal volume get``.

Examples:
    # Unit tests for the cache patch on a CPU container.
    modal run toolkv_modal_p0.py --unit
    # Fast end-to-end smoke on the 10-session trace, 20x faster tool waits.
    modal run toolkv_modal_p0.py --namespace smoke --time-scale 0.05 \
        --trace-name tracelab_complete_sessions_10.json --jobs "toolkv:oracle~remaining@1"
    # Dry run: print the matrix without launching anything.
    modal run toolkv_modal_p0.py --matrix main --dry-run
    # Main table: 5 baselines + 4 hint modes, 3 seeds, uncapped KV.
    modal run toolkv_modal_p0.py --matrix main
    # Determinism: identical config twice, deterministic kernels, plus GSM8K.
    modal run toolkv_modal_p0.py --matrix checks
    # Explicit jobs.
    modal run toolkv_modal_p0.py --jobs "lru@1,toolkv:oracle@1"
"""

from __future__ import annotations

import glob
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import modal

APP_NAME = "sglang-toolkv-p0"
MODEL = "Qwen/Qwen3-4B"
PORT = 30000
HF_CACHE = "/cache/huggingface"
REMOTE_REPO = "/sgl-workspace/sglang"
KERNEL_PIN = "sglang-kernel==0.4.10"
VOLUME_ROOT = "/results"
# T-LRU at the best p95 threshold from the nov19 reruns; 2129 is the mean
# newly_append_tokens over resume rounds of the 30-session trace.
TLRU_CONFIG = {"threshold": 14800, "next_prompt_estimate": 2129}
SGL_EVAL = "/opt/sgl-eval/bin/sgl-eval"
REPO_ROOT = Path(__file__).resolve().parent
RESULTS_DIR = REPO_ROOT / "toolkv_p0_results"

POLICIES = ("lru", "tlru", "session_refs", "toolkv")
# Keep in sync with benchmark/toolkv/latency_predictor.py (checked in the replay's argparse).
QUANTILE_LEVELS = (50, 75, 90, 95, 99)
HINT_MODES = (
    "oracle",
    "noisy",
    "predicted",
    "constant",
    "tooldist_p50",
    "tooldist_p90",
    *(f"{source}_p{q}" for source in ("prior", "lgbm", "lgbm_tac") for q in QUANTILE_LEVELS),
)
SCORE_MODES = ("exp", "remaining", "survival")
SEEDS = (1, 2, 3)

image = (
    modal.Image.from_registry("lmsysorg/sglang:dev")
    .run_commands(
        f"/opt/sglang/bin/pip install {KERNEL_PIN} --force-reinstall --no-deps",
        # sgl-eval runs from its own venv, pinned to python/pyproject.toml's test extra.
        "python3 -m venv /opt/sgl-eval && /opt/sgl-eval/bin/pip install -q sgl-eval==0.1.3",
    )
    .add_local_dir(
        REPO_ROOT / "python/sglang",
        remote_path=f"{REMOTE_REPO}/python/sglang",
        ignore=["**/__pycache__/**", "**/*.pyc"],
    )
    .add_local_dir(
        REPO_ROOT / "test/registered/unit/mem_cache",
        remote_path=f"{REMOTE_REPO}/test/registered/unit/mem_cache",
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
results_volume = modal.Volume.from_name("toolkv-p0-results", create_if_missing=True)


def parse_job(spec: str) -> dict:
    spec = spec.strip()
    cap = None
    if "#" in spec:
        spec, cap_text = spec.split("#", 1)
        cap = int(cap_text)
    seed = 0
    if "@" in spec:
        spec, seed_text = spec.split("@", 1)
        seed = int(seed_text)
    policy, _, hint_mode = spec.partition(":")
    hint_mode, _, score_mode = (hint_mode or "oracle").partition("~")
    score_mode = score_mode or "exp"
    if score_mode not in SCORE_MODES:
        raise ValueError(f"unknown score mode {score_mode!r}")
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}")
    if hint_mode not in HINT_MODES:
        raise ValueError(f"unknown hint mode {hint_mode!r}")
    if policy != "toolkv":
        hint_mode, score_mode = "none", "exp"
    return {
        "policy": policy,
        "hint_mode": hint_mode,
        "score_mode": score_mode,
        "seed": seed,
        "max_total_tokens": cap,
    }


def job_tag(job: dict) -> str:
    parts = [job["policy"]]
    if job["hint_mode"] != "none":
        parts.append(job["hint_mode"])
    if job.get("score_mode", "exp") != "exp":
        parts.append(job["score_mode"])
    parts.append(f"s{job['seed']}")
    if job["max_total_tokens"]:
        parts.append(f"cap{job['max_total_tokens']}")
    if job.get("deterministic"):
        parts.append("det")
    if job.get("repeat"):
        parts.append(f"r{job['repeat']}")
    return "_".join(parts)


def build_matrix(name: str, caps: list[int | None]) -> list[dict]:
    jobs = []
    if name == "main":
        arms = [(p, "none", "exp") for p in POLICIES if p != "toolkv"]
        arms += [("toolkv", mode, "exp") for mode in HINT_MODES]
        arms += [("toolkv", mode, "remaining") for mode in ("oracle", "predicted")]
        for cap in caps:
            for seed in SEEDS:
                for policy, mode, score in arms:
                    jobs.append(
                        {
                            "policy": policy,
                            "hint_mode": mode,
                            "score_mode": score,
                            "seed": seed,
                            "max_total_tokens": cap,
                        }
                    )
    elif name == "checks":
        # Same config twice, with and without deterministic kernels, to separate
        # run-to-run batching noise from policy-induced output changes.
        for policy, mode in (("lru", "none"), ("toolkv", "oracle")):
            for deterministic in (False, True):
                for repeat in (1, 2):
                    jobs.append(
                        {
                            "policy": policy,
                            "hint_mode": mode,
                            "score_mode": "exp",
                            "seed": 1,
                            "max_total_tokens": caps[0],
                            "deterministic": deterministic,
                            "repeat": repeat,
                            "gsm8k": repeat == 1 and not deterministic,
                        }
                    )
    else:
        raise ValueError(f"unknown matrix {name!r}")
    return jobs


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


def server_command(job: dict) -> list[str]:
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
        str(42 + job["seed"]),
    ]
    policy = job["policy"]
    command += ["--radix-eviction-policy", "tlru" if policy == "tlru" else "lru"]
    if policy == "tlru":
        command += ["--radix-eviction-policy-config", json.dumps(TLRU_CONFIG)]
    if policy in {"session_refs", "toolkv"}:
        command.append("--enable-session-radix-cache")
    if job["max_total_tokens"]:
        command += ["--max-total-tokens", str(job["max_total_tokens"])]
    if job.get("deterministic"):
        command.append("--enable-deterministic-inference")
    return command


def run_gsm8k(environment: dict) -> dict:
    out_dir = "/tmp/sgl-eval-out"
    subprocess.run(
        [
            SGL_EVAL,
            "run",
            "gsm8k",
            "--base-url",
            f"http://127.0.0.1:{PORT}/v1",
            "--num-examples",
            "200",
            "--temperature",
            "0",
            "--max-tokens",
            "2048",
            # Qwen3's template reads enable_thinking; off keeps the check short.
            "--chat-template-kwarg",
            "enable_thinking=false",
            "--seed",
            "0",
            "--out-dir",
            out_dir,
        ],
        env=environment,
        check=True,
    )
    metrics = sorted(glob.glob(f"{out_dir}/sgl_eval_gsm8k_*/metrics.json"))
    return json.loads(Path(metrics[-1]).read_text()) if metrics else {}


@app.function(
    image=image,
    gpu="H100",
    cpu=16,
    memory=64 * 1024,
    timeout=3 * 60 * 60,
    volumes={HF_CACHE: hf_cache, VOLUME_ROOT: results_volume},
)
def run_job(
    job: dict,
    time_scale: float,
    trace_name: str,
    stagger_s: float,
    prior_name: str,
    namespace: str,
    shared_prefix: str = "none",
    server_env: str = "",
    quantiles_name: str = "",
) -> dict:
    environment = {
        **os.environ,
        "HF_HOME": HF_CACHE,
        "PYTHONPATH": f"{REMOTE_REPO}/python",
    }
    extra_env = dict(item.split("=", 1) for item in server_env.split(",") if item)
    command = server_command(job)
    print(f">>> {job_tag(job)}: {extra_env} {' '.join(command)}", flush=True)
    process = subprocess.Popen(
        command, cwd=REMOTE_REPO, env={**environment, **extra_env}
    )
    output = f"/tmp/{job_tag(job)}.json"
    replay = [
        "python3",
        "benchmark/toolkv/trajectory_replay.py",
        "--base-url",
        f"http://127.0.0.1:{PORT}",
        "--tokenizer",
        MODEL,
        "--policy",
        job["policy"],
        "--trace",
        f"benchmark/toolkv/{trace_name}",
        "--max-active-sessions",
        "30",
        "--time-scale",
        str(time_scale),
        "--timeout",
        "7200",
        "--seed",
        str(job["seed"]),
        "--arrival-stagger-s",
        str(stagger_s if job["seed"] else 0.0),
        "--shared-prefix",
        shared_prefix,
        "--output",
        output,
    ]
    if job["hint_mode"] != "none":
        replay += [
            "--hint-mode",
            job["hint_mode"],
            "--score-mode",
            job.get("score_mode", "exp"),
        ]
    if prior_name:
        replay += ["--latency-prior", f"benchmark/toolkv/{prior_name}"]
    if quantiles_name:
        replay += ["--phase-quantiles", f"benchmark/toolkv/{quantiles_name}"]
    try:
        wait_for_server(process)
        started = time.time()
        subprocess.run(replay, cwd=REMOTE_REPO, env=environment, check=True, text=True)
        result = json.loads(Path(output).read_text())
        result["job"] = {
            **job,
            "tag": job_tag(job),
            "server_command": command,
            "kernel_pin": KERNEL_PIN,
            "server_env": extra_env,
            "replay_wall_s": time.time() - started,
        }
        if job.get("gsm8k"):
            result["gsm8k"] = run_gsm8k(environment)
    finally:
        stop_server(process)
    saved = Path(VOLUME_ROOT) / namespace / f"{job_tag(job)}.json"
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    results_volume.commit()
    return result


@app.function(image=image, cpu=4, memory=16 * 1024, timeout=30 * 60)
def unit_tests() -> str:
    completed = subprocess.run(
        [
            "python3",
            "-m",
            "pytest",
            "-q",
            "test/registered/unit/mem_cache/test_session_unified_radix_cache.py",
        ],
        check=False,
        cwd=REMOTE_REPO,
        env={**os.environ, "PYTHONPATH": f"{REMOTE_REPO}/python"},
        capture_output=True,
        text=True,
    )
    return f"exit={completed.returncode}\n{completed.stdout[-4000:]}\n{completed.stderr[-2000:]}"


@app.function(image=image, cpu=4, memory=16 * 1024, timeout=30 * 60)
def overhead_bench() -> str:
    completed = subprocess.run(
        ["python3", "benchmark/toolkv/bench_retention_overhead.py"],
        check=False,
        cwd=REMOTE_REPO,
        env={**os.environ, "PYTHONPATH": f"{REMOTE_REPO}/python"},
        capture_output=True,
        text=True,
    )
    return f"exit={completed.returncode}\n{completed.stdout[-6000:]}\n{completed.stderr[-3000:]}"


@app.local_entrypoint()
def main(
    overhead: bool = False,
    unit: bool = False,
    namespace: str = "main",
    matrix: str = "",
    jobs: str = "",
    caps: str = "",
    time_scale: float = 1.0,
    trace_name: str = "tracelab_complete_sessions_30.json",
    stagger_s: float = 30.0,
    prior_name: str = "",
    shared_prefix: str = "none",
    server_env: str = "",
    quantiles_name: str = "",
    skip_existing: bool = True,
    dry_run: bool = False,
) -> None:
    if unit:
        print(unit_tests.remote())
        return
    if overhead:
        print(overhead_bench.remote())
        return
    cap_list = (
        [int(c) if c not in ("", "none") else None for c in caps.split(",")]
        if caps
        else [None]
    )
    if jobs:
        selected = [parse_job(spec) for spec in jobs.split(",") if spec.strip()]
    elif matrix:
        selected = build_matrix(matrix, cap_list)
    else:
        raise SystemExit("pass --matrix main|checks or --jobs ...")
    out_dir = RESULTS_DIR / namespace
    out_dir.mkdir(parents=True, exist_ok=True)
    if skip_existing:
        selected = [
            job for job in selected if not (out_dir / f"{job_tag(job)}.json").exists()
        ]
    print(f"{len(selected)} jobs:")
    for job in selected:
        print("  ", job_tag(job))
    if dry_run or not selected:
        return
    arguments = [
        (
            job,
            time_scale,
            trace_name,
            stagger_s,
            prior_name,
            namespace,
            shared_prefix,
            server_env,
            quantiles_name,
        )
        for job in selected
    ]
    for result in run_job.starmap(
        arguments, return_exceptions=True, order_outputs=False
    ):
        if isinstance(result, Exception):
            print(f"!!! job failed: {result!r}")
            continue
        path = out_dir / f"{result['job']['tag']}.json"
        path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        summary = result["summary"]["all_resumes"]
        print(
            f"saved {path.name}: resume hit={summary['cache_hit_ratio']} "
            f"recomputed={summary['recomputed_tokens']} p95={summary['ttft_p95_s']}"
        )
