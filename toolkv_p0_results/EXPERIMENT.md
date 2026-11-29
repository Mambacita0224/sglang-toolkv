# ToolKV Experiments and Results

> Review draft. The main experiment and the ablations use two distinct result sets. The main experiment uses the single-seed load sweep in `POISSON_200K_REPORT.md`. The ablations use the three-seed runs documented in `QUANTILE_ABLATION.md`. Results from the two sets are never averaged or treated as repeated runs of the same configuration.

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
- **Session-Ref** retains references to the cached prefix of each active session but does not use the predicted return time to rank paused sessions.
- **ToolKV** augments session-reference retention with an estimated tool-phase duration $\hat{T}$ and the recomputation value $R$ of the cached prefix.
- **Oracle** supplies the recorded tool-phase duration to the same scoring rule. It is an oracle-hint reference, not a globally optimal eviction algorithm.

The default ToolKV configuration uses the P90 phase-duration estimate from an offline LightGBM quantile model. All 261 replay-eligible sessions are excluded from predictor training and from the latency prior. The main experiment uses the exponential retention score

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

Our primary metric is the number of prompt tokens recomputed across all 1,281 resume rounds. We report the relative reduction against Session-Ref, which isolates the contribution of time-aware ranking beyond basic session-reference protection. We also report cache-hit ratio and mean TTFT. Results over the 509 long-tool resumes are a secondary view focused on ToolKV's target scenario.

We define the fraction of oracle benefit recovered as

$$
\frac{C_{\mathrm{SessionRef}}-C_{\mathrm{ToolKV}}}
     {C_{\mathrm{SessionRef}}-C_{\mathrm{Oracle}}},
$$

where $C$ is the number of recomputed tokens.

The main load sweep uses one replay seed per condition (replay seed 1 and SGLang seed 43); it therefore has no confidence intervals or statistical-significance claims. The subsequent ablations use the separate 8-second quantile-ablation runs with seeds 1, 2, and 3. For those experiments, relative recomputation results are computed against the matched Session-Ref run, and confidence intervals are obtained using paired bootstrap resampling over matched seed/session observations.

## 2. Main Result: Poisson 8 Seconds

The main result uses the 8-second condition from the single-seed load sweep and the original LightGBM-P90 artifact. Table 1 reports all resume rounds and Table 2 reports the long-tool subset.

### Table 1. All 1,281 resume rounds at the 8-second operating point

| Policy | Cache hit | Recomputed tokens | TTFT mean | TTFT p95 | Recompute reduction vs. Session-Ref | Recompute reduction vs. LRU |
|---|---:|---:|---:|---:|---:|---:|
| LRU | 61.50% | 10,200,076 | 0.2600 s | 0.7968 s | -9.67% | -- |
| Session-Ref | 64.90% | 9,300,477 | 0.2506 s | 0.7568 s | -- | 8.82% |
| ToolKV, LightGBM-P90 + exp | **67.75%** | **8,546,163** | **0.2314 s** | **0.7262 s** | **8.11%** | **16.21%** |
| Oracle + exp | 72.09% | 7,394,087 | 0.2063 s | 0.6940 s | 20.50% | 27.51% |

At the main operating point, ToolKV-P90 reduces resume recomputation by 8.11% relative to Session-Ref and by 16.21% relative to LRU. Its cache-hit ratio is 2.85 percentage points higher than Session-Ref, while mean TTFT decreases by 7.69%. Oracle reduces recomputation by 20.50% relative to Session-Ref, so ToolKV recovers 39.6% of the oracle-hint benefit.

### Table 2. The 509 long-tool resumes at the 8-second operating point

| Policy | Cache hit | Recomputed tokens | Mean TTFT | Recompute reduction vs. Session-Ref | Recompute reduction vs. LRU |
|---|---:|---:|---:|---:|---:|
| LRU | 16.52% | 8,690,962 | 0.4857 s | -9.59% | -- |
| Session-Ref | 23.82% | 7,930,792 | 0.4526 s | -- | 8.75% |
| ToolKV, LightGBM-P90 + exp | **33.16%** | **6,957,907** | **0.3923 s** | **12.27%** | **19.94%** |
| Oracle + exp | 41.83% | 6,055,721 | 0.3469 s | 23.64% | 30.32% |

The benefit is larger on long-tool resumes. ToolKV-P90 reduces recomputation by 12.27% relative to Session-Ref and recovers 51.9% of the oracle-hint benefit. Mean TTFT falls by 13.30% relative to Session-Ref. These results support the central hypothesis that predicted return time is most useful when a large cached history competes for capacity while its session is paused.

## 3. Load Sensitivity

We next compare the same single-seed policies at mean inter-arrival times of 2, 8, and 16 seconds. All values in this section come from `POISSON_200K_REPORT.md` and use the original LightGBM-P90 artifact.

### Table 3. ToolKV-P90 across arrival rates, all resume rounds

| Mean inter-arrival time | Recompute reduction vs. LRU | Recompute reduction vs. Session-Ref | Cache-hit increase vs. Session-Ref | Mean-TTFT reduction vs. Session-Ref | Oracle benefit recovered |
|---:|---:|---:|---:|---:|---:|
| 2 s | 18.70% | 9.08% | +3.33 pp | 11.54% | 45.4% |
| 8 s | 16.21% | 8.11% | +2.85 pp | 7.69% | 39.6% |
| 16 s | 32.63% | 12.01% | +2.36 pp | 10.39% | 52.5% |

ToolKV-P90 outperforms both LRU and Session-Ref at all three arrival rates. Relative to Session-Ref, it reduces recomputation by 8.11%--12.01% and recovers 39.6%--52.5% of the corresponding oracle-hint benefit. The absolute comparison against LRU improves at 16 seconds because Session-Ref itself becomes substantially stronger than LRU as cache contention decreases. The 2-second result is a saturated-system result. The 8-second condition also reaches the 30-active-session client limit for roughly 400 seconds, so it is moderately admission limited rather than a strictly open-loop Poisson workload. Only the 16-second condition remains below the limit throughout the replay.

### Table 4. ToolKV-P90 across arrival rates, long-tool resumes

| Mean inter-arrival time | Recompute reduction vs. LRU | Recompute reduction vs. Session-Ref | Oracle benefit recovered |
|---:|---:|---:|---:|
| 2 s | 18.69% | 10.29% | 49.6% |
| 8 s | 19.94% | 12.27% | 51.9% |
| 16 s | 38.23% | 15.03% | 53.6% |

The same trend is stronger for long-tool resumes: P90 reduces recomputation by 10.29%--15.03% beyond Session-Ref and recovers approximately half of the oracle-hint benefit under every load.

## 4. Ablation: Prediction Quantile

The remaining experiments use the separate three-seed quantile-ablation result set at an 8-second mean inter-arrival time. These runs use a newer common quantile artifact and must not be numerically combined with the single-seed load sweep above.

We first hold the exponential score fixed and vary the LightGBM prediction quantile. Table 5 reports paired recomputation reductions against three matched Session-Ref baselines. The seed-1 Session-Ref and Oracle-with-exp results are reused from the original 8-second directory, while their seed-2 and seed-3 results come from the quantile-ablation directories. A value of $k/3$ means that the candidate recomputed fewer tokens than Session-Ref in $k$ of the three seeds.

### Table 5. Quantile ablation with the exponential score

| Quantile | All resumes: recompute reduction | Seed wins | Long-tool resumes: recompute reduction | Seed wins | Mean absolute log error | Within 2x | Underprediction: all / long / short |
|---|---:|---:|---:|---:|---:|---:|---:|
| Session-Ref (3-seed baseline) | 0.0% [0.0, 0.0] | baseline | 0.0% [0.0, 0.0] | baseline | N/A | N/A | N/A |
| P50 | -5.0% [-8.2, -1.9] | 0/3 | 0.2% [-2.7, 3.0] | 2/3 | **1.43** | **42%** | 51% / 76% / 34% |
| P75 | 2.2% [-0.3, 4.6] | 2/3 | 5.1% [2.7, 7.5] | 2/3 | 1.51 | 35% | 34% / 59% / 17% |
| P90 | **6.0% [3.6, 8.5]** | **3/3** | **10.2% [7.7, 12.8]** | **3/3** | 1.90 | 27% | 20% / 41% / 7% |
| P95 | 6.8% [4.3, 9.4] | 3/3 | 11.7% [9.1, 14.4] | 3/3 | 2.32 | 21% | 13% / 28% / 4% |

The quantile that minimizes point-prediction error does not minimize cache recomputation. P50 has the lowest mean absolute log error and the highest within-2x rate, but it increases total resume recomputation by 5.0% relative to Session-Ref. Increasing the quantile reduces underprediction, especially for long pauses, and progressively improves eviction performance through P95. This result reflects the asymmetric cost of prediction error: underestimating a pause can remove protection before the session returns, whereas moderate overestimation mainly extends protection.

P90 is retained as the default operating point because it is the preselected conservative quantile used in the load sweep and wins against Session-Ref in all three ablation seeds. The confidence intervals of P90 and P95 overlap, so these experiments do not establish a statistically reliable advantage for P95.

## 5. Ablation: Retention Score

We next compare exponential and remaining-time scoring with the P90 point estimate, and survival scoring with the full LightGBM quantile CDF. We also compare exponential and remaining-time scoring with oracle durations to separate limitations of the scoring function from prediction error.

### Table 6. Recompute reduction relative to Session-Ref under different scores

| Hint | Score | All resumes | Long-tool resumes |
|---|---|---:|---:|
| Oracle duration | exp | 20.9% | 23.8% [21.0, 26.8] |
| Oracle duration | remaining | **28.9%** | **32.4% [29.7, 35.3]** |
| LightGBM-P90 | exp | 6.0% | 10.2% |
| LightGBM-P90 | remaining | 5.5% | **14.7%** |
| LightGBM quantile CDF | survival | **7.0%** | 12.8% |

With true durations, remaining-time scoring substantially outperforms exponential scoring: its recomputation reduction increases from 20.9% to 28.9% over all resumes and from 23.8% to 32.4% over long-tool resumes. This gap reveals a structural weakness of exponential decay. As a pause becomes overdue, the exponential score continually decreases even if the session is increasingly likely to return soon, whereas the remaining-time score increases protection as the predicted return approaches.

The trade-off changes when the hint is predicted. P90 with remaining-time scoring improves the long-tool result from 10.2% to 14.7%, but its all-resume result is 5.5%, slightly below the 6.0% achieved by the exponential score. Survival scoring uses the full predicted quantile CDF, lies between the two on long-tool resumes, and gives the best predicted result over all resumes, although its margin over exponential scoring is small. The duration breakdown below explains why remaining-time scoring's long-pause advantage does not translate into a larger aggregate gain.

## 6. Ablation: Score Behavior by Pause Duration

We divide the 1,281 resume rounds according to the recorded duration of their preceding tool phase. Each seed contains 772 resumes at or below 10 seconds and 509 resumes above 10 seconds. The second row of Table 7 shows each bin's share of Session-Ref's total recomputed tokens, which is more informative than its request count alone.

### Table 7. Recompute reduction relative to Session-Ref by preceding tool-phase duration

| Policy and score | $\leq$10 s | 10--30 s | 30--60 s | 60--120 s | 120--300 s |
|---|---:|---:|---:|---:|---:|
| Resumes per seed | 772 | 190 | 98 | 105 | 116 |
| Share of Session-Ref recomputation | 13.8% | 15.3% | 19.0% | 24.6% | 27.3% |
| Oracle + exp | 2.9% [-4, 10] | 55.0% [48, 61] | 50.3% [43, 57] | 9.9% [7, 14] | 0.5% [0, 1] |
| Oracle + remaining | 7.0% [0, 14] | 55.0% [49, 60] | 63.8% [58, 69] | 26.2% [22, 30] | 3.6% [2, 5] |
| LightGBM-P90 + exp | -19.9% [-29, -11] | **11.2% [2, 20]** | 22.6% [17, 29] | 9.7% [7, 13] | 1.5% [0, 3] |
| LightGBM-P90 + remaining | -52.3% [-66, -41] | -6.3% [-18, 4] | **34.2% [27, 42]** | **19.1% [15, 24]** | **9.0% [6, 12]** |
| LightGBM quantile CDF + survival | -29.0% [-40, -19] | 7.3% [-4, 18] | 26.9% [21, 33] | 12.8% [9, 17] | 6.1% [4, 8] |

Predicted hints impose their largest cost on pauses of at most 10 seconds. In this bin, P90 with exponential scoring increases recomputation by 19.9%, while remaining-time scoring increases it by 52.3%. Because the oracle variants do not exhibit the same loss, the degradation comes primarily from prediction error rather than from an unavoidable conflict between short and long pauses.

Exponential scoring is more robust in the 10--30-second range: it reduces recomputation by 11.2%, whereas remaining-time scoring does not improve on Session-Ref. Remaining-time scoring becomes stronger from 30 seconds onward, reducing recomputation by 34.2% in the 30--60-second bin and by 19.1% in the 60--120-second bin. Survival scoring generally interpolates between exponential and remaining-time scoring.

These results explain the aggregate score ablation. Remaining-time scoring better protects genuinely long waits, but its aggressive behavior under inaccurate short-wait predictions offsets much of that gain when all resumes are counted. Exponential scoring is therefore a more robust default for the primary all-resume metric, despite leaving performance on longer pauses untapped.

## 7. Limitations

The main 2/8/16-second load sweep contains only one run per condition, so its differences should be interpreted as effect sizes rather than statistical estimates. The three-seed ablations use a newer predictor artifact and cannot be treated as additional repetitions of the main experiment. LRU is not included in the three-seed ablations; all ablation comparisons use matched Session-Ref runs as the baseline.

TTFT varies across independent H100 containers and is less stable than recomputed-token and cache-hit measurements. We therefore use recomputation as the primary outcome and interpret TTFT mainly as directional supporting evidence.

The workload contains only coding-agent sessions and serves a single model. Synthetic token sequences preserve recorded length and prefix structure but not prompt semantics. Filtering removes every session containing a tool phase longer than 300 seconds, so the conclusions do not cover hour-scale waits. Finally, the current benchmark does not report a formal TPOT metric.

## 8. Summary

Under a 200K-token KV cache, LightGBM-P90 time hints consistently improve resume retention beyond both LRU and Session-Ref in the single-seed 2/8/16-second load sweep. At the main 8-second operating point, ToolKV reduces recomputation by 8.11% relative to Session-Ref over all resumes and by 12.27% over long-tool resumes. The separate three-seed ablations show that conservative quantiles outperform the point-accurate median, and that the best score depends on whether the objective emphasizes all resumes or long pauses. Remaining-time scoring extracts more value from accurate durations but is sensitive to prediction error on short pauses; exponential scoring offers the more robust aggregate trade-off.
