"""Run the 234-session ToolKV load sweep with Poisson arrivals on Modal.

The launcher is intentionally separate from ``toolkv_modal_p0.py`` so prior
uniform-burst experiments and their result namespaces remain untouched.

Usage:
    modal run toolkv_modal_poisson.py --group 1 --dry-run
    modal run toolkv_modal_poisson.py --group 1

Explicit jobs (same spec as toolkv_modal_p0.py, ``policy[:hint[~score]]@seed#cap``),
saved under ``<namespace>_s<seed>``:

    modal run toolkv_modal_poisson.py --mean-s 8 --namespace p234_poisson_8s_cap200k_qabl \
        --prior-name tracelab_latency_prior_261_holdout_q.json \
        --quantiles-name tracelab_phase_quantiles_261_qabl.json \
        --jobs "session_refs@2#200000,toolkv:lgbm_p90~survival@2#200000"
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import modal

import toolkv_modal_p0 as p0

APP_NAME = "sglang-toolkv-poisson"
TRACE_NAME = "tracelab_complete_sessions_261_replayable_max300s.json"
PRIOR_NAME = "tracelab_latency_prior_261_holdout.json"
QUANTILES_NAME = "tracelab_phase_quantiles_261.json"
P95_QUANTILES_NAME = "tracelab_phase_quantiles_261_p95.json"
MEAN_INTERARRIVALS_S = (2.0, 8.0, 16.0)
CAP_TOKENS = 200_000
SEED = 1

image = p0.image.add_local_file(
    p0.REPO_ROOT / "modal/toolkv_modal_p0.py",
    remote_path="/root/toolkv_modal_p0.py",
)
app = modal.App(APP_NAME)


def load_tag(mean_interarrival_s: float) -> str:
    value = (
        str(int(mean_interarrival_s))
        if mean_interarrival_s.is_integer()
        else str(mean_interarrival_s).replace(".", "p")
    )
    return f"p234_poisson_{value}s_cap200k_s1"


def experiment_jobs(group: int) -> list[dict]:
    if group == 4:
        specs = (f"toolkv:lgbm_p95@{SEED}#{CAP_TOKENS}",)
    elif group == 3:
        specs = (f"toolkv:lgbm_p50@{SEED}#{CAP_TOKENS}",)
    else:
        specs = (
            f"lru@{SEED}#{CAP_TOKENS}",
            f"session_refs@{SEED}#{CAP_TOKENS}",
            f"toolkv:oracle@{SEED}#{CAP_TOKENS}",
            f"toolkv:lgbm_p90@{SEED}#{CAP_TOKENS}",
        )
    return [p0.parse_job(spec) for spec in specs]


@app.function(
    image=image,
    gpu="H100",
    cpu=16,
    memory=64 * 1024,
    timeout=3 * 60 * 60,
    volumes={p0.HF_CACHE: p0.hf_cache, p0.VOLUME_ROOT: p0.results_volume},
)
def run_poisson_job(job: dict, mean_interarrival_s: float, namespace: str) -> dict:
    environment = {
        **os.environ,
        "HF_HOME": p0.HF_CACHE,
        "PYTHONPATH": f"{p0.REMOTE_REPO}/python",
    }
    command = p0.server_command(job)
    print(
        f">>> {namespace}/{p0.job_tag(job)}: {' '.join(command)}",
        flush=True,
    )
    process = subprocess.Popen(command, cwd=p0.REMOTE_REPO, env=environment)
    output = f"/tmp/{p0.job_tag(job)}.json"
    replay = [
        "python3",
        "toolkv/replay/trajectory_replay_poisson.py",
        "--poisson-mean-interarrival-s",
        str(mean_interarrival_s),
        "--base-url",
        f"http://127.0.0.1:{p0.PORT}",
        "--tokenizer",
        p0.MODEL,
        "--policy",
        job["policy"],
        "--trace",
        f"data_processing/data/{TRACE_NAME}",
        "--max-active-sessions",
        "30",
        "--time-scale",
        "1.0",
        "--timeout",
        "7200",
        "--seed",
        str(job["seed"]),
        "--arrival-stagger-s",
        "0",
        "--shared-prefix",
        "none",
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
    replay += [
        "--latency-prior",
        f"data_processing/data/{job.get('prior_name', PRIOR_NAME)}",
        "--phase-quantiles",
        f"data_processing/data/{job.get('quantiles_name', QUANTILES_NAME)}",
    ]

    try:
        p0.wait_for_server(process)
        started = time.time()
        subprocess.run(
            replay,
            cwd=p0.REMOTE_REPO,
            env=environment,
            check=True,
            text=True,
        )
        result = json.loads(Path(output).read_text())
        result["job"] = {
            **job,
            "tag": p0.job_tag(job),
            "server_command": command,
            "kernel_pin": p0.KERNEL_PIN,
            "server_env": {},
            "replay_wall_s": time.time() - started,
            "arrival_process": "poisson",
            "poisson_mean_interarrival_s": mean_interarrival_s,
            "namespace": namespace,
        }
    finally:
        p0.stop_server(process)

    saved = Path(p0.VOLUME_ROOT) / namespace / f"{p0.job_tag(job)}.json"
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    p0.results_volume.commit()
    return result


def explicit_jobs(
    jobs: str, mean_s: float, namespace: str, prior_name: str, quantiles_name: str
) -> list[tuple[dict, float, str]]:
    if not namespace:
        raise SystemExit("--jobs needs --namespace")
    arguments = []
    for spec in jobs.split(","):
        job = p0.parse_job(spec)
        if job["max_total_tokens"] is None:
            raise SystemExit(f"{spec}: Poisson jobs must set a cap with #tokens")
        job.update(prior_name=prior_name, quantiles_name=quantiles_name)
        arguments.append((job, mean_s, f"{namespace}_s{job['seed']}"))
    return arguments


@app.local_entrypoint()
def main(
    group: int = 0,
    jobs: str = "",
    mean_s: float = 8.0,
    namespace: str = "",
    prior_name: str = PRIOR_NAME,
    quantiles_name: str = QUANTILES_NAME,
    dry_run: bool = False,
    skip_existing: bool = True,
) -> None:
    groups = {
        1: (2.0, 8.0),
        2: (16.0,),
        3: (2.0, 8.0, 16.0),
        4: (2.0, 8.0, 16.0),
    }
    if jobs:
        candidates = explicit_jobs(jobs, mean_s, namespace, prior_name, quantiles_name)
    elif group in groups:
        candidates = [(job, m, load_tag(m)) for m in groups[group] for job in experiment_jobs(group)]
        for job, _, _ in candidates:
            job["quantiles_name"] = (
                P95_QUANTILES_NAME if job["hint_mode"] == "lgbm_p95" else quantiles_name
            )
    else:
        raise SystemExit("pass --jobs, or --group 1, 2, 3 or 4")

    arguments = []
    for job, m, ns in candidates:
        out_dir = p0.RESULTS_DIR / ns
        out_dir.mkdir(parents=True, exist_ok=True)
        output = out_dir / f"{p0.job_tag(job)}.json"
        if skip_existing and (output.exists() or output.with_suffix(".json.gz").exists()):
            continue
        arguments.append((job, m, ns))

    print(f"{len(arguments)} jobs:")
    for job, mean_s, namespace in arguments:
        print(
            f"  {namespace}/{p0.job_tag(job)} "
            f"(Poisson mean={mean_s}s, cap={CAP_TOKENS})"
        )
    if dry_run or not arguments:
        return

    for result in run_poisson_job.starmap(
        arguments, return_exceptions=True, order_outputs=False
    ):
        if isinstance(result, Exception):
            print(f"!!! job failed: {result!r}")
            continue
        namespace = result["job"]["namespace"]
        out_dir = p0.RESULTS_DIR / namespace
        path = out_dir / f"{result['job']['tag']}.json"
        path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        summary = result["summary"]["all_resumes"]
        print(
            f"saved {namespace}/{path.name}: "
            f"resume hit={summary['cache_hit_ratio']} "
            f"recomputed={summary['recomputed_tokens']} "
            f"p95={summary['ttft_p95_s']}"
        )
