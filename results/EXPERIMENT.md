# ToolKV Experiments and Results

Companion to the ToolKV report. Tables and figures use the report's numbering; tables marked S are supporting data that the report cites only in its text. Two result sets back them, and they are never averaged or treated as repeated runs of the same configuration:

| Result set | Report items | Seeds | Hint artifact | Results | Details |
|---|---|---|---|---|---|
| Single-seed Poisson load sweep (2 / 8 / 16 s) | Tables 1–4, S1 | replay seed 1, SGLang seed 43 | `tracelab_phase_quantiles_261.json` (`_p95.json` for P95) | `p234_poisson_{2,8,16}s_cap200k_s1/` | `POISSON_200K_REPORT.md` |
| Three-seed scoring ablation (8 s) | Table 5, Figure 3 | 1, 2, 3 | `tracelab_phase_quantiles_261_qabl.json` | `p234_poisson_8s_cap200k_qabl_s{1,2,3}/` | `SCORE_ABLATION.md` |

## 1. Experimental Setup

### 1.1 Replay workload

We evaluate ToolKV by replaying 234 coding-agent sessions derived from TraceLab. The workload contains 1,587 LLM rounds and 2,231 tool calls. Of the 1,587 rounds, 1,281 are resume rounds that follow a tool phase. We designate 509 of these as long-tool resumes.

A tool phase spans from the first tool emission to the last tool result in one LLM round. Parallel calls in the same round therefore form one pause rather than several independent pauses. A session enters the candidate set only if every round fits within a 32,768-token context and the session contains at least one non-human-input tool phase in $(10\text{ s},3600\text{ s}]$ followed by another LLM round. This produces 261 replay-eligible sessions. We then remove an entire session if any replayed tool phase exceeds 300 seconds, leaving 234 sessions. Consequently, a long-tool resume in the evaluated workload is a resume round whose preceding non-human-input tool phase lies in $(10\text{ s},300\text{ s}]$.

We reconstruct deterministic, session-specific token sequences that preserve the recorded input length, output length, and within-session prefix reuse of every round. Tool calls are replayed using their recorded emission and completion offsets, including overlap among parallel calls. The benchmark therefore preserves the trace's token-length and timing structure but does not replay original prompt or tool-result text.

### 1.2 Arrival process and serving configuration

The first request of each session follows a seeded Poisson arrival process. We evaluate mean inter-arrival times of 2, 8, and 16 seconds. Poisson scheduling controls only the first arrival of a session; later rounds are released after replaying the recorded tool waits. Within a load condition, all policies use the same session order and the same seeded exponential arrival draws.

The client permits at most 30 concurrently active sessions. Both the 2-second and 8-second workloads reach this limit, so later arrivals can wait at the client semaphore and the realized admission process is no longer strictly open loop. The effect is severe at 2 seconds. At the main 8-second operating point, Session-Ref remains at the 30-session limit for approximately 416 seconds and delays 40 of 234 first arrivals by more than one second; the corresponding LightGBM-P90 run remains at the limit for approximately 413 seconds and delays 39 first arrivals. The 16-second workload never reaches the limit and has at most 21 active sessions. We therefore treat 2 seconds as a saturated stress workload, 8 seconds as a moderately admission-limited main operating point, and 16 seconds as a lower-pressure open-loop condition.

All experiments serve Qwen3-4B on an H100 GPU. SGLang's total KV-cache capacity is fixed at 200,000 tokens. Recorded token counts are represented using synthetic Qwen3-4B token sequences.

### 1.3 Policies

We compare the following policies:

- **LRU** evicts the least recently used KV entries without session or tool-time information.
- **Session-Ref (SR)** retains references to the cached prefix of each active session but does not use the predicted return time to rank paused sessions.
- **ToolKV** augments session-reference retention with an estimated tool-phase duration $\hat{T}$ and the recomputation value $R$ of the cached prefix.
- **Oracle** supplies the recorded tool-phase duration to the same scoring rule. It is an oracle-hint reference, not a globally optimal eviction algorithm.

Configurations are named by hint and score, e.g. P90 + Exp for LightGBM-P90 hints with exponential scoring; this is the default ToolKV configuration, also called ToolKV-P90. All 261 replay-eligible sessions are excluded from predictor training and from the latency prior. The default score is

$$
S_{\mathrm{exp}}(t)=\frac{R}{\hat{T}}\exp\left(-\frac{t}{\hat{T}}\right),
$$

where $t$ is the elapsed time since the tool phase began. Larger scores receive greater protection during eviction.

The scoring ablation additionally evaluates

$$
S_{\mathrm{remaining}}(t)
=\frac{R}{\max(\hat{T}-t,0.05\hat{T})}
$$

and

$$
S_{\mathrm{survival}}(t)
=\frac{R}{\mathbb{E}[T-t\mid T>t]}.
$$

The survival score estimates the conditional remaining wait from the predicted quantile knots using a piecewise-linear CDF and an exponential tail.

### 1.4 Metrics and reporting protocol

Our primary metric is the number of prompt tokens recomputed across all 1,281 resume rounds. We report the relative reduction against Session-Ref, which isolates the contribution of time-aware ranking beyond basic session-reference protection. We also report cache-hit ratio and TTFT. Results over the 509 long-tool resumes are a secondary view focused on ToolKV's target scenario.

We define the fraction of oracle benefit recovered as

$$
\frac{C_{\mathrm{SessionRef}}-C_{\mathrm{ToolKV}}}
     {C_{\mathrm{SessionRef}}-C_{\mathrm{Oracle}}},
$$

where $C$ is the number of recomputed tokens.

The main load sweep uses one replay seed per condition (replay seed 1 and SGLang seed 43); it therefore has no confidence intervals or statistical-significance claims. The prediction-quantile ablation (Table 4) uses the 8-second condition from this same single-seed sweep. The scoring and pause-duration ablations (Table 5, Figure 3) are separate experiments at the 8-second arrival setting; they use a newer common quantile artifact and seeds 1, 2, and 3. Their seed-1 Session-Ref and Oracle-with-exp results are reused from the single-seed 8-second run because neither policy depends on the learned artifact. Their reductions are computed against the matched Session-Ref run of each seed and pooled over the three seeds.

## 2. Main Result: Poisson 8 Seconds

### Table 1. All 1,281 resume rounds at the 8-second operating point

$\Delta$Hit is the absolute cache-hit difference in percentage points; $\Delta$Rec. is the relative recomputation reduction.

| Policy | Hit | Recomp. | TTFT avg. | TTFT p95 | $\Delta$Hit / SR | $\Delta$Hit / LRU | $\Delta$Rec. / SR | $\Delta$Rec. / LRU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LRU | 61.50% | 10,200,076 | 0.2600 s | 0.7968 s | −3.40 pp | -- | −9.67% | -- |
| SR | 64.90% | 9,300,477 | 0.2506 s | 0.7568 s | -- | +3.40 pp | -- | 8.82% |
| P90 + Exp | **67.75%** | **8,546,163** | **0.2314 s** | **0.7262 s** | **+2.85 pp** | **+6.24 pp** | **8.11%** | **16.21%** |
| Oracle + Exp | 72.09% | 7,394,087 | 0.2063 s | 0.6940 s | +7.19 pp | +10.59 pp | 20.50% | 27.51% |

ToolKV-P90 reduces resume recomputation by 8.11% relative to Session-Ref and by 16.21% relative to LRU. Its cache-hit ratio is 2.85 percentage points higher than Session-Ref, mean TTFT falls by 7.69%, and p95 TTFT falls by 4.0%. Oracle reduces recomputation by 20.50% relative to Session-Ref, so ToolKV recovers 39.6% of the oracle-hint benefit.

### Table 2. The 509 long-tool resumes at the 8-second operating point

| Policy | Hit | Recomp. | TTFT avg. | $\Delta$Rec. / SR | $\Delta$Rec. / LRU |
|---|---:|---:|---:|---:|---:|
| LRU | 16.52% | 8,690,962 | 0.4857 s | −9.59% | -- |
| SR | 23.82% | 7,930,792 | 0.4526 s | -- | 8.75% |
| P90 + Exp | **33.16%** | **6,957,907** | **0.3923 s** | **12.27%** | **19.94%** |
| Oracle + Exp | 41.83% | 6,055,721 | 0.3469 s | 23.64% | 30.32% |

The benefit is larger on long-tool resumes. ToolKV-P90 reduces recomputation by 12.27% relative to Session-Ref and recovers 51.9% of the oracle-hint benefit. Mean TTFT falls by 13.30% relative to Session-Ref.

## 3. Load Sensitivity

### Table 3. P90 + Exp across arrival rates, all resume rounds

Mean gap is the configured mean inter-arrival time. $\Delta$Hit and $\Delta$TTFT (mean-TTFT reduction) are relative to Session-Ref.

| Mean gap | vs. LRU | vs. SR | $\Delta$Hit | $\Delta$TTFT | Oracle benefit recovered |
|---:|---:|---:|---:|---:|---:|
| 2 s | 18.70% | 9.08% | +3.33 pp | 11.54% | 45.4% |
| 8 s | 16.21% | 8.11% | +2.85 pp | 7.69% | 39.6% |
| 16 s | 32.63% | 12.01% | +2.36 pp | 10.39% | 52.5% |

ToolKV-P90 outperforms both LRU and Session-Ref at all three arrival rates. Relative to Session-Ref, it reduces recomputation by 8.1%–12.0% and recovers 39.6%–52.5% of the corresponding oracle-hint benefit. The comparison against LRU improves at 16 seconds because Session-Ref itself becomes substantially stronger than LRU as cache contention decreases.

### Table S1. P90 + Exp across arrival rates, long-tool resumes

| Mean gap | vs. LRU | vs. SR | Oracle benefit recovered |
|---:|---:|---:|---:|
| 2 s | 18.69% | 10.29% | 49.6% |
| 8 s | 19.94% | 12.27% | 51.9% |
| 16 s | 38.23% | 15.03% | 53.6% |

On long-tool resumes, P90 reduces recomputation by 10.3%–15.0% beyond Session-Ref and recovers approximately half of the oracle-hint benefit under every load.

## 4. Ablation: Prediction Quantile

### Table 4. Prediction quantile at the 8-second setting, exponential score

Single-seed runs from the load sweep. All and Long are recomputation reductions relative to Session-Ref; MALE is the mean absolute log error of the hint; Within 2x is the fraction of hints within a factor of two of the true wait.

| Hint | All | Long | $\Delta$Hit | $\Delta$TTFT | MALE | Within 2x |
|---|---:|---:|---:|---:|---:|---:|
| SR | 0.00% | 0.00% | 0.00 pp | 0.00% | N/A | N/A |
| P50 | −3.05% | 4.16% | −1.07 pp | −3.40% | **1.435** | **42.5%** |
| P90 | **8.11%** | 12.27% | **+2.85 pp** | **7.69%** | 1.858 | 27.1% |
| P95 | 7.75% | **12.74%** | +2.72 pp | 3.30% | 2.236 | 21.8% |

The quantile that minimizes point-prediction error does not minimize cache recomputation. P50 has the lowest mean absolute log error, yet it increases all-resume recomputation by 3.05% relative to Session-Ref. P90 gives the strongest all-resume result, reducing recomputation by 8.11%. P95 is slightly better on long-tool recomputation but worse than P90 on cache-hit and mean-TTFT metrics. The same ordering holds at 2 and 16 seconds (`POISSON_200K_REPORT.md`, §4.2–4.3): P50 loses to Session-Ref at every load, and P95 never beats P90 on all-resume recomputation. These are single runs, so the small P90–P95 gap is not established as significant.

The mismatch reflects the asymmetric cost of prediction error: underestimating a pause can remove protection before the session returns, whereas moderate overestimation mainly extends protection. P90 is the default because it gives the strongest overall result.

## 5. Ablation: Retention Score

### Table 5. Recomputation reduction relative to SR under different scores

Three-seed runs. All and Long denote all and long-tool resumes. Exponential and remaining-time scoring use the same P90 wait estimate; survival scoring uses the full predicted quantile CDF. 95% CIs and per-seed wins are in `SCORE_ABLATION.md`.

| Hint | Score | All | Long |
|---|---|---:|---:|
| Oracle | Exp | 20.9% | 23.8% |
| Oracle | Rem | **28.9%** | **32.4%** |
| P90 | Exp | 6.0% | 10.2% |
| P90 | Rem | 5.5% | **14.7%** |
| – (full CDF) | Surv | **7.0%** | 12.8% |

The P90 + Exp row here (6.0%) is not a repeat of Table 1 (8.11%): it uses the newer quantile artifact and averages three seeds.

With true durations, remaining-time scoring substantially outperforms exponential scoring: its recomputation reduction increases from 20.9% to 28.9% over all resumes and from 23.8% to 32.4% over long-tool resumes. As a pause becomes overdue, the exponential score continually decreases even if the session is increasingly likely to return soon, whereas the remaining-time score increases protection as the predicted return approaches.

The trade-off changes when the hint is predicted. P90 with remaining-time scoring improves the long-tool result from 10.2% to 14.7%, but its all-resume result is 5.5%, slightly below the 6.0% of the exponential score. Survival scoring lies between the two on long-tool resumes and gives the best predicted result over all resumes, although its margin over exponential scoring is small.

## 6. Analysis: Scoring Behavior by Pause Duration

### Figure 3 data. Recomputation reduction relative to SR by preceding tool-phase duration

Same three-seed runs as Table 5. The second row gives each bin's share of Session-Ref's total recomputed tokens.

| Policy | ≤10 s | 10–30 s | 30–60 s | 60–120 s | 120–300 s |
|---|---:|---:|---:|---:|---:|
| Resumes per seed | 772 | 190 | 98 | 105 | 116 |
| Share of SR recomputation | 13.8% | 15.3% | 19.0% | 24.6% | 27.3% |
| Oracle + Exp | +2.9% | +55.0% | +50.3% | +9.9% | +0.5% |
| Oracle + Rem | +7.0% | +55.0% | +63.8% | +26.2% | +3.6% |
| P90 + Exp | −19.9% | **+11.2%** | +22.6% | +9.7% | +1.5% |
| P90 + Rem | −52.3% | −6.3% | **+34.2%** | **+19.1%** | **+9.0%** |
| P90 + Surv | −29.0% | +7.3% | +26.9% | +12.8% | +6.1% |

All prediction-based scores regress for pauses of at most 10 seconds. These sessions resume quickly, while conservative wait estimates can deprioritize them shortly before they return. Because the oracle variants do not show the same loss, the degradation comes from prediction error rather than from an unavoidable conflict between short and long pauses.

For 10–30-second pauses, exponential scoring performs best because its score changes smoothly and is less sensitive to inaccurate return-time estimates. From 30 seconds onward, remaining-time scoring achieves the largest reduction, since it increases protection as the predicted return approaches. Survival scoring conditions on the elapsed wait, which avoids the aggressive countdown of remaining-time scoring; its results generally lie between the other two.

## 7. Limitations

The 2/8/16-second load sweep and the quantile ablation contain only one run per condition, so their differences should be read as effect sizes rather than statistical estimates. The three-seed scoring ablation uses a newer predictor artifact and cannot be treated as additional repetitions of the main experiment. LRU is not included in the three-seed runs; all scoring comparisons use matched Session-Ref runs as the baseline.

TTFT varies across independent H100 containers and is less stable than recomputed-token and cache-hit measurements, so recomputation is the primary outcome and TTFT is directional supporting evidence.

The workload contains only coding-agent sessions and serves a single model. Synthetic token sequences preserve recorded length and prefix structure but not prompt semantics. Filtering removes every session containing a tool phase longer than 300 seconds, so the conclusions do not cover hour-scale waits.

## 8. Summary

Under a 200K-token KV cache, LightGBM-P90 time hints reduce resume recomputation relative to both LRU and Session-Ref at 2-, 8-, and 16-second mean arrival intervals. At the main 8-second operating point, ToolKV reduces recomputation by 8.11% relative to Session-Ref over all resumes and by 12.27% over long-tool resumes, recovering 39.6% and 51.9% of the oracle-hint benefit. The quantile ablation shows that the more point-accurate median is a poor eviction hint. The three-seed scoring ablation shows that remaining-time scoring extracts more value from accurate durations but is sensitive to prediction error on short pauses, so prediction quality cannot be separated from the retention score that consumes it.

## 9. Reproducing the Numbers

Result files are gzipped JSON (`gzip -dc <file> | python3 -m json.tool`). From `toolkv/replay/`:

```bash
R=../../results

# Tables 1–4 and S1: one load at a time (2s / 8s / 16s); MALE is in the hint-quality table.
python3 analyze_p0.py $R/p234_poisson_8s_cap200k_s1/*.json.gz --baseline session_refs --baseline lru

# Table 5: seed 1 reuses Session-Ref and Oracle + Exp from the single-seed 8s run.
python3 analyze_p0.py $R/p234_poisson_8s_cap200k_qabl_s*/*.json.gz \
  $R/p234_poisson_8s_cap200k_s1/{session_refs,toolkv_oracle}_s1_cap200000.json.gz \
  --baseline session_refs
```

Do not add `p234_poisson_8s_cap200k_s1/toolkv_lgbm_p90_s1_cap200000.json.gz` to the Table 5 command: it uses the older quantile artifact and would be mixed with the three-seed `lgbm_p90` runs. The Modal commands that produced both result sets are in `TOOLKV.md`.
