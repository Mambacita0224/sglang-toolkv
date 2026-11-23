# ToolKV on the 234-session benchmark (2026-11-22)

**Setup.** Qwen3-4B on one Modal H100 per run, `sglang-kernel==0.4.10`.
- **Trace:** `tracelab_complete_sessions_261_replayable_max300s.json`. These are 234 complete TraceLab sessions: 1,587 rounds, 1,281 resumes, of which 509 are long-pause resumes. Sessions with any tool phase longer than 300 s were removed.
- **Replay:** at most 30 active sessions, arrivals staggered over 30 s, seeds 1–3. Each seed shuffles the arrival order.
- **Hints:** the latency prior is `tracelab_latency_prior_261_holdout.json`. Model hints come from phase quantiles exported for these sessions (`tracelab_phase_quantiles_261.json`, `tracelab_phase_quantiles_261_variants.json`).
- **Capacities:** full capacity (about 422K tokens) is the main setting, the same as the existing 234-session runs. 200K is an additional setting under memory pressure.

**Metric.** Recomputed tokens on resumes, compared with `session_refs`. Higher is better.
- "Long" counts long-pause (>10 s, non-human tool) resumes, the main metric in FINDINGS.md.
- "All" counts every resume.
- Values are the mean over 3 seeds. 95% CIs come from a cluster bootstrap over (seed, session), computed by `benchmark/toolkv/analyze_p0.py`. The full output, 57 runs, is in `p234_report.md`.

**Hint sources:**
- `oracle`: the true tool wait, i.e. the upper bound for a given score function.
- `prior_p90`: per-tool p90 latency from the held-out prior.
- `lgbm_p90`: p90 of the LightGBM quantile model with all features, including session history.
- `lgbm_tac_p90`: p90 of the same LightGBM without the session-history features. It uses tool name, arguments (input length, parallel fan-out, tool index) and context (provider, model, context tokens, round position). It is trained by `benchmark/toolkv/train_latency_variants.py`.

**Score functions** (R = recompute tokens, T̂ = hinted wait, t = time waited so far; the lowest score is evicted first):
- `exp`: R/T̂ · exp(−t/T̂).
- `remaining`: R / max(T̂ − t, 0.05·T̂).

## 1. Results

**Reduction in recomputed tokens vs `session_refs`** (mean of 3 seeds, 95% CI):

| Hint | Score | Full: long | Full: all | 200K: long | 200K: all |
|---|---|---:|---:|---:|---:|
| LRU | – | −47.4% [−53.8, −41.3] | −38.0% [−43.0, −33.5] | – | – |
| oracle | exp | 28.6% [25.4, 31.7] | 22.7% [20.0, 25.5] | 19.9% [17.6, 22.3] | 17.9% [15.8, 20.1] |
| oracle | remaining | **46.3%** [43.0, 49.4] | **37.0%** [34.0, 40.1] | **29.4%** [26.8, 32.0] | **26.4%** [24.0, 28.8] |
| prior_p90 | exp | 12.1% [6.9, 17.1] | 8.8% [4.1, 13.0] | 8.3% [6.0, 10.7] | 3.5% [0.9, 6.0] |
| lgbm_p90 | exp | 13.2% [7.8, 18.2] | 10.0% [5.3, 14.4] | 10.9% [8.5, 13.3] | 7.7% [5.5, 9.9] |
| lgbm_tac_p90 | exp | 17.1% [11.6, 22.3] | 13.1% [8.4, 17.4] | 7.4% [5.3, 9.6] | 4.7% [2.3, 7.0] |
| prior_p90 | remaining | 28.4% [23.1, 33.3] | 21.0% [16.6, 25.3] | 8.0% [5.0, 10.8] | −5.1% [−8.9, −1.6] |
| lgbm_p90 | remaining | 31.2% [26.9, 35.5] | 24.3% [20.6, 27.8] | 14.5% [11.7, 17.3] | 4.4% [1.6, 7.2] |
| lgbm_tac_p90 | remaining | 30.8% [26.2, 35.2] | 24.4% [20.5, 28.1] | 13.4% [10.3, 16.5] | 3.9% [0.1, 7.3] |

Every ToolKV configuration beats `session_refs` in all 3 seeds, except `prior_p90` with `remaining` at 200K on all resumes, which loses in all 3.

**Share of the oracle's long-pause reduction recovered, with the same score function:**

| Hint | exp: full | exp: 200K | remaining: full | remaining: 200K |
|---|---:|---:|---:|---:|
| prior_p90 | 42% | 42% | 61% | 27% |
| lgbm_p90 | 46% | 55% | 67% | 49% |
| lgbm_tac_p90 | 60% | 37% | 67% | 46% |

**TTFT on long-pause resumes** (mean of 3 seeds, seconds):

| Hint | Score | Full: mean / p95 | 200K: mean / p95 |
|---|---|---:|---:|
| session_refs | – | 0.239 / 0.634 | 0.456 / 0.884 |
| oracle | exp | 0.180 / 0.535 | 0.383 / 0.829 |
| oracle | remaining | 0.149 / 0.480 | 0.338 / 0.791 |
| prior_p90 | exp | 0.215 / 0.589 | 0.434 / 0.915 |
| lgbm_p90 | exp | 0.210 / 0.584 | 0.404 / 0.836 |
| lgbm_tac_p90 | exp | 0.200 / 0.563 | 0.450 / 0.939 |
| prior_p90 | remaining | 0.189 / 0.555 | 0.432 / 0.887 |
| lgbm_p90 | remaining | 0.178 / 0.503 | 0.404 / 0.845 |
| lgbm_tac_p90 | remaining | 0.175 / 0.502 | 0.408 / 0.885 |

At 200K, TTFT varies by 0.1–0.3 s across seeds, so the 200K TTFT differences between predictors are not meaningful.

**Paired comparisons with the same score** (fewer recomputed tokens than the named baseline, 95% CI, seeds won):

| Comparison | Full: long | Full: all | 200K: long | 200K: all |
|---|---:|---:|---:|---:|
| lgbm_p90 vs prior_p90, both `remaining` | 3.9% [−2.0, 9.5], 3/3 | 4.2% [−0.2, 8.6], 3/3 | 7.1% [4.2, 9.9], 3/3 | 9.0% [5.8, 12.2], 3/3 |
| lgbm_tac_p90 vs prior_p90, both `remaining` | 3.4% [−2.0, 8.5], 3/3 | 4.4% [0.6, 8.2], 3/3 | 5.9% [2.9, 8.6], 3/3 | 8.5% [5.3, 11.9], 3/3 |
| lgbm_p90 vs prior_p90, both `exp` | 1.3% [−4.4, 6.6], 1/3 | 1.3% [−3.1, 5.4], 2/3 | 2.8% [0.6, 4.9], 3/3 | 4.4% [2.0, 6.6], 3/3 |
| lgbm_tac_p90 vs prior_p90, both `exp` | 5.7% [−0.1, 11.1], 3/3 | 4.7% [0.3, 9.1], 3/3 | −0.9% [−3.2, 1.3], 0/3 | 1.2% [−1.2, 3.6], 3/3 |
| lgbm_tac_p90 vs lgbm_p90, both `remaining` | −0.6% [−5.0, 3.7], 2/3 | 0.2% [−3.1, 3.3], 2/3 | −1.3% [−3.9, 1.2], 1/3 | −0.5% [−3.6, 2.3], 2/3 |

## 2. Findings

1. **`remaining` is the better score function.** With true waits, it beats `exp` at both capacities and on both metrics:
   - 46.3% vs 28.6% on long pauses at full capacity.
   - 29.4% vs 19.9% on long pauses at 200K.
   - 26.4% vs 17.9% over all resumes at 200K.
   - The `exp` oracle used in earlier comparisons is therefore not the ceiling.
2. **At full capacity, switching to `remaining` is the main gain for predicted hints.**
   - It cuts long-pause recomputation by another 14–18 points of the `session_refs` total for every hint source, including the per-tool table. Mean TTFT drops from 0.239 s to 0.175–0.189 s.
   - Even so, predicted hints recover only 61–67% of the `remaining` oracle's reduction.
   - Under `remaining`, the learned predictors recompute 3–4% fewer tokens than the table. All 3 seeds agree, but the long-pause CIs include 0.
3. **Under memory pressure (200K), the predictor matters, but only with `remaining` scoring.**
   - `remaining` does nothing for the table on long pauses (8.3% to 8.0%).
   - With `remaining`, the learned predictors recompute 6–7% fewer long-pause tokens and 8.5–9% fewer tokens over all resumes than the table, in all 3 seeds with CIs above 0.
   - The learned predictors recover 46–49% of the `remaining` oracle's long-pause reduction; the table recovers 27%.
4. **At 200K, prediction errors cost more under `remaining`.**
   - Counted over all resumes, `remaining` with predicted hints is worse than `exp` for `lgbm_p90` (4.4% vs 7.7%; 3.4% more recomputation, CI [0.5, 6.3], 3/3 seeds), about the same for `lgbm_tac_p90` (3.9% vs 4.7%), and clearly worse for the table, which falls below `session_refs` (−5.1%).
   - With true waits, `remaining` is far better over all resumes (26.4% vs 17.9%). The loss therefore comes from prediction error, not from the score function.
   - This is also where better prediction has the most to gain: 4.4% with the best learned predictor vs 26.4% with true waits.
5. **The earlier conclusion holds under `exp` scoring.** FINDINGS.md section 2.1 found no measurable gain from a learned predictor over `prior_p90` with `exp`.
   - Here, at full capacity under `exp`, `lgbm_p90` is not significantly better than the table. `lgbm_tac_p90` is slightly better: 5.7% on long pauses (CI touching 0) and 4.7% over all resumes.
   - At 200K, it is the other way round: `lgbm_p90` is slightly better (2.8% long, 4.4% all) and `lgbm_tac_p90` is not.
   - A clear gain from the learned predictors appears only with `remaining`, at 200K.
6. **Session-history features do not help consistently.**
   - Under `remaining`, `lgbm_p90` and `lgbm_tac_p90` are tied at both capacities.
   - Under `exp`, `lgbm_tac_p90` is ahead at full capacity (17.1% vs 13.2% long) and `lgbm_p90` is ahead at 200K (10.9% vs 7.4%).
7. **Why `remaining` behaves this way (likely explanation).**
   - `exp` keeps lowering a session's score as it waits. A session that has waited past its prediction is therefore evicted first, even if it is about to return.
   - `remaining` ranks sessions by predicted time left and protects those close to returning.
   - With true waits, this ranking is right, so `remaining` wins everywhere.
   - With predicted waits and ample memory, mistakes cost little.
   - Under pressure, protecting a session that is predicted to return soon but is actually far away takes space from short pauses. Per-call predictions make this mistake less often than a per-tool table.
8. **Recommended configuration on this benchmark:**
   - At full capacity, use `remaining` scoring. A learned predictor adds a few percent over the per-tool table.
   - Under memory pressure, use a learned predictor with `remaining` if long-pause resumes are what matters. If every resume counts equally, use `lgbm_p90` with `exp`, until predictions are accurate enough for `remaining` to pay off on short pauses too.

## 3. Limitations

- **Waits are capped at 300 s.** The benchmark trace removes sessions with longer tool phases. This favors `remaining`, which protects overdue sessions on the assumption that they will return soon.
- **LRU was not run at 200K.** The baseline is `session_refs`.
- **The offline screen was partly wrong at 200K.** `predictor_screen.py` predicted that `prior_p90` would gain from `remaining` at 200K. On the GPU it does not gain on long pauses and loses over all resumes.
- **LightGBM training is not bit-for-bit reproducible.** The committed predictions are the ones these runs used.

## 4. Reproduce

```bash
T=tracelab_complete_sessions_261_replayable_max300s.json
P=tracelab_latency_prior_261_holdout.json
S=1   # repeat for seeds 2 and 3; for 200K use the p234_max300_cap200k_s$S namespace, add "#200000" to each job and drop lru
modal run toolkv_modal_p0.py --namespace p234_max300_full_s$S --trace-name $T --prior-name $P \
    --quantiles-name tracelab_phase_quantiles_261.json \
    --jobs "lru@$S,session_refs@$S,toolkv:oracle@$S,toolkv:oracle~remaining@$S,toolkv:prior_p90@$S,toolkv:prior_p90~remaining@$S,toolkv:lgbm_p90@$S,toolkv:lgbm_p90~remaining@$S"
modal run toolkv_modal_p0.py --namespace p234_max300_full_s$S --trace-name $T --prior-name $P \
    --quantiles-name tracelab_phase_quantiles_261_variants.json \
    --jobs "toolkv:lgbm_tac_p90@$S,toolkv:lgbm_tac_p90~remaining@$S"

cd benchmark/toolkv
python analyze_p0.py ../../toolkv_p0_results/p234_max300_{full,cap200k}_s{1,2,3}/*.json \
    --baseline session_refs --baseline "toolkv:prior_p90" --baseline "toolkv:prior_p90~remaining" \
    --baseline "toolkv:lgbm_p90~remaining"
```

`modal run` dispatches jobs from the local client, so a job is lost if the client disconnects before it finishes. Result files are in `p234_max300_{full,cap200k}_s{1,2,3}/`.
