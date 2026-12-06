# ToolKV: Tool-Aware KV Cache Retention for Agentic LLM Serving

Course project for 11-768 AI Agents. ToolKV is built on SGLang (upstream snapshot `sgl-project/sglang@f7cdb8f`, Apache 2.0).
The idea: when an agent calls a tool and its session pauses, ToolKV uses two signals, how soon the session is expected to return and how many tokens it would have to recompute, to decide which KV cache to keep when GPU memory runs short.

**Experiment results are in [`results/EXPERIMENT.md`](results/EXPERIMENT.md), with the same table numbering as the report.**

## Mapping Results to the Report

| Report | Experiment | Result directory | Details |
|---|---|---|---|
| Tables 1–4 | Single-seed (replay seed 1) Poisson load sweep: mean gaps 2 / 8 / 16 s; LRU, SR, Oracle, LightGBM P50 / P90 / P95 | `results/p234_poisson_{2,8,16}s_cap200k_s1/` | [`POISSON_200K_REPORT.md`](results/POISSON_200K_REPORT.md) |
| Table 5, Figure 3 | Three-seed (1/2/3) retention-score ablation, mean gap 8 s | `results/p234_poisson_8s_cap200k_qabl_s{1,2,3}/` (seed 1's SR and Oracle + Exp reuse the 8 s results from the row above) | [`SCORE_ABLATION.md`](results/SCORE_ABLATION.md) |

The two result sets use different predictor artifacts and must not be averaged together. All runs use Qwen3-4B on one H100, a 200,000-token KV cache cap, and at most 30 active sessions.

## Layout

```
sglang/            SGLang snapshot (sgl-project/sglang@f7cdb8f) with the ToolKV changes applied
toolkv/            ToolKV code
  sglang_changes.patch   every change ToolKV makes to SGLang (12 files), as a diff against the snapshot
  replay/                replay client: sends retention hints, replays traces, analyzes results
data_processing/   TraceLab extraction and latency-predictor training
  data/                  replay traces and predictor artifacts
modal/             Modal launchers for data preparation and GPU experiments
results/           results used by the report, with their write-ups
```

The ToolKV changes inside `sglang/` are listed below; `toolkv/sglang_changes.patch` shows them as one diff
(`git apply -R --check toolkv/sglang_changes.patch` confirms the tree matches it).

| Path | Contents |
|---|---|
| `sglang/python/sglang/srt/mem_cache/unified_cache/session_ref_tracker.py`, `components/full.py` | ToolKV scoring (`score_mode`: exp, remaining, or survival), score aggregation over shared prefixes, and eviction order |
| `sglang/python/sglang/srt/{entrypoints,managers}/…` | The `/update_session_retention` endpoint and the plumbing that carries hints to the cache |
| `sglang/python/sglang/srt/environ.py` | Switch `SGLANG_USE_RETENTION_MAX_AGGREGATION`: aggregate shared-node scores by max instead of sum (all reported experiments use the default sum) |
| `sglang/test/registered/unit/mem_cache/test_session_unified_radix_cache.py` | Unit tests |
| `toolkv/replay/latency_predictor.py` | Tool-wait hint sources (oracle, lgbm_pQ, etc.) and the quantiles sent to the server with each hint for survival scoring |
| `toolkv/replay/trajectory_replay.py`, `trajectory_replay_poisson.py`, `replay.py` | Real-time trace replay; `trajectory_replay_poisson.py` switches session arrivals to Poisson |
| `toolkv/replay/analyze_p0.py` | Aggregates results with paired bootstrap confidence intervals and hint error (MALE) |
| `data_processing/tracelab_trajectories.py`, `make_replayable_trace.py`, `filter_trace_max_wait.py` | Extract 261 sessions from TraceLab, repair impossible cached prefixes, then drop sessions with any tool phase over 300 s to get the 234-session replay trace |
| `data_processing/export_latency_prior.py`, `train_latency_model.py`, `train_latency_model_p95.py`, `train_quantile_ablation.py` (uses `train_latency_variants.py`) | Per-tool latency prior and LightGBM quantile models, trained with all 261 replay sessions excluded |
| `modal/toolkv_modal_prepare_261.py`, `toolkv_modal_prepare_p95.py`, `toolkv_modal_quantile_ablation.py` | Download TraceLab in a Modal CPU container (SHA-256 checked) and generate the model artifacts |
| `modal/toolkv_modal_poisson.py` | Modal launcher for the Poisson experiments |
| `modal/toolkv_modal_p0.py` | Shared Modal image, SGLang launch command, and job format; `--unit` runs the unit tests |

Data files in `data_processing/data/`:

| File | Produced by | Used for |
|---|---|---|
| `tracelab_complete_sessions_261.json` | `modal/toolkv_modal_prepare_261.py` | The 261 sessions excluded from training |
| `tracelab_complete_sessions_261_replayable.json` | `make_replayable_trace.py` | Intermediate output |
| `tracelab_complete_sessions_261_replayable_max300s.json` | `filter_trace_max_wait.py` | The 234-session trace replayed in every experiment |
| `tracelab_latency_prior_261_holdout.json`, `tracelab_latency_model_261_metrics.json`, `tracelab_phase_quantiles_261.json` | `modal/toolkv_modal_prepare_261.py` | Single-seed sweep (P50, P90) |
| `tracelab_latency_model_261_p95_metrics.json`, `tracelab_phase_quantiles_261_p95.json` | `modal/toolkv_modal_prepare_p95.py` | Single-seed sweep (P95) |
| `tracelab_latency_prior_261_holdout_q.json`, `tracelab_latency_qabl_261_metrics.json`, `tracelab_phase_quantiles_261_qabl.json` | `modal/toolkv_modal_quantile_ablation.py` | Three-seed score ablation |

## Reproduction

```bash
modal run modal/toolkv_modal_p0.py --unit            # unit tests, on a CPU container

# The model artifacts are already in the repo; rerun only to retrain:
modal run modal/toolkv_modal_prepare_261.py
modal run modal/toolkv_modal_prepare_p95.py
modal run modal/toolkv_modal_quantile_ablation.py

# Single-seed load sweep (Tables 1–4). Add --dry-run first to list the jobs.
modal run modal/toolkv_modal_poisson.py --group 1    # 2 s and 8 s: LRU, SR, Oracle, P90
modal run modal/toolkv_modal_poisson.py --group 2    # 16 s: LRU, SR, Oracle, P90
modal run modal/toolkv_modal_poisson.py --group 3    # P50 at all three loads
modal run modal/toolkv_modal_poisson.py --group 4    # P95 at all three loads

# Three-seed score ablation (Table 5, Figure 3): see results/SCORE_ABLATION.md
```

A job is written as `policy[:hint_mode[~score_mode]]@seed[#cap]`, e.g. `toolkv:lgbm_p90~survival@2#200000`.
Gzip result files with `gzip -n` before committing (the repo has a 1.5 MB per-file limit). The analysis commands are in section 9 of `EXPERIMENT.md`.

## Data Source and License

`data_processing/data/tracelab_*.json` come from TraceLab v0.0.1 (SyFI Lab, University of Washington, <https://tracelab.cs.washington.edu>) and are used under CC BY 4.0. Please do not attempt to identify its contributors. SGLang's own code is under Apache 2.0 (see `LICENSE` and `sglang/`).
