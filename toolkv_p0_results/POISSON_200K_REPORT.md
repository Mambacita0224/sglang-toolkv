# ToolKV Poisson Arrival / 200K KV Cache 对比报告

## 1. 结论摘要

本报告在同一份 234-session workload、同一组 Poisson arrival schedule 和 200,000-token KV cache 下，并列比较六种策略：LRU、Session-Ref、LightGBM P50、LightGBM P90、LightGBM P95 和 Oracle。

核心结论：

- **P90 是最稳健的学习策略。** 在 2s、8s、16s 三档负载下，P90 的恢复重计算相对 LRU 分别减少 18.70%、16.21%、32.63%，相对 Session-Ref 分别减少 9.08%、8.11%、12.01%。
- **P50 太激进。** 虽然点预测误差最小，但三档负载的 cache hit、重计算和 TTFT 均弱于 P90；相对 Session-Ref，恢复重计算反而增加 3.05%–4.89%。
- **P95 没有继续改善 cache retention。** 相对 P90，三档负载的恢复重计算分别增加 2.23%、0.40%、1.78%。P95 在部分 TTFT tail 指标上更好，但结果不一致：2s 和 16s 的 TTFT p95 改善，8s 则退化。
- **Oracle 的 token 指标始终最好。** 这说明仍有预测和排序优化空间；个别 TTFT 指标不严格单调，是单 seed 容器运行时抖动所致。

### 学习策略一览：所有恢复轮次

以下“重计算减少”均相对 LRU，正数表示改善。

| 平均间隔 | P50 | P90 | P95 |
| ---: | ---: | ---: | ---: |
| 2s | 6.44% | **18.70%** | 16.89% |
| 8s | 6.04% | **16.21%** | 15.88% |
| 16s | 19.69% | **32.63%** | 31.43% |

推荐结论：当前数据支持使用 **LightGBM P90** 作为默认 prediction time，而不是 P50 或 P95。

## 2. 实验设置与完整性

| 项目 | 设置 |
| --- | --- |
| 模型 | Qwen/Qwen3-4B |
| GPU | 每个策略一个独立 Modal H100 容器 |
| 数据 | 234 sessions、1,587 rounds、2,231 tool calls |
| 恢复轮次 | 1,281 |
| 长工具恢复 | 509 |
| 工具等待 | TraceLab 记录的真实等待时间，`time_scale=1.0` |
| Session arrivals | Poisson；配置平均间隔 2s、8s、16s |
| 最大 active sessions | 30 |
| KV cache | `--max-total-tokens 200000`；实际分配 200,000 tokens |
| Context length | 32,768 tokens |
| 随机种子 | Replay seed 1；SGLang seed 43 |
| ToolKV score | Exponential (`exp`) |
| 重复次数 | 每个 condition 1 次 |

### LightGBM prediction settings

三种 LightGBM run 使用相同的输入特征、replay、arrival schedule、KV 容量和 `exp` retention score；唯一核心变量是用于 prediction time 的 quantile。

| Run | `hint_mode` | Prediction quantile | Quantile artifact | `time_scale` |
| --- | --- | ---: | --- | ---: |
| LightGBM P50 | `lgbm_p50` | 0.50 | `tracelab_phase_quantiles_261.json` | 1.0 |
| LightGBM P90 | `lgbm_p90` | 0.90 | `tracelab_phase_quantiles_261.json` | 1.0 |
| LightGBM P95 | `lgbm_p95` | **0.95** | `tracelab_phase_quantiles_261_p95.json` | 1.0 |

P95 不是把 P90 结果改名：它由独立训练脚本生成包含 0.95 quantile head 的 artifact。运行时 `lgbm_p95` 明确加载 `tracelab_phase_quantiles_261_p95.json`，并以每个 tool phase 的 P95 时间作为 retention prediction。

18 个结果文件均已解析验证。每个文件均包含完整的 234 sessions、1,587 rounds、1,281 resumes 和 509 long-tool resumes；服务器记录的实际 KV 容量均为 200,000 tokens。

Poisson 只控制每个 session 第一次进入系统的计划时间。session 内后续轮次由真实工具等待时间和运行进度决定。六种策略在同一负载下使用相同的 session 顺序和计划 arrival timestamps。

| 配置平均间隔 | 实际样本平均间隔 | 最后一个计划到达时间 | 负载定位 |
| ---: | ---: | ---: | --- |
| 2s | 1.859s | 433.248s | 饱和/压力负载 |
| 8s | 7.438s | 1,732.994s | 中高负载 |
| 16s | 14.875s | 3,465.987s | 低负载 |

## 3. 所有恢复轮次：绝对结果

这是主要评估口径，共 1,281 次 resume。粗体表示 P50/P90/P95 三个学习策略中的最佳值；Oracle 单独作为真实时间上界。

| 平均间隔 | 策略 | Cache hit | Recomputed tokens | TTFT mean | TTFT p95 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | LRU | 58.96% | 10,872,866 | 0.2801s | 0.7936s |
| 2s | Session-Ref | 63.31% | 9,721,806 | 0.2540s | 0.7648s |
| 2s | LightGBM P50 | 61.61% | 10,172,971 | 0.2759s | 0.7833s |
| 2s | LightGBM P90 | **66.64%** | **8,839,156** | **0.2247s** | 0.7011s |
| 2s | LightGBM P95 | 65.89% | 9,036,522 | 0.2285s | **0.6655s** |
| 2s | Oracle | 70.65% | 7,777,956 | 0.2096s | 0.6607s |
| 8s | LRU | 61.50% | 10,200,076 | 0.2600s | 0.7968s |
| 8s | Session-Ref | 64.90% | 9,300,477 | 0.2506s | 0.7568s |
| 8s | LightGBM P50 | 63.83% | 9,583,778 | 0.2592s | 0.8344s |
| 8s | LightGBM P90 | **67.75%** | **8,546,163** | **0.2314s** | **0.7262s** |
| 8s | LightGBM P95 | 67.62% | 8,580,150 | 0.2424s | 0.7710s |
| 8s | Oracle | 72.09% | 7,394,087 | 0.2063s | 0.6940s |
| 16s | LRU | 74.34% | 6,799,056 | 0.1550s | 0.5437s |
| 16s | Session-Ref | 80.35% | 5,205,571 | 0.1314s | 0.5116s |
| 16s | LightGBM P50 | 79.39% | 5,460,190 | 0.1383s | 0.5234s |
| 16s | LightGBM P90 | **82.71%** | **4,580,311** | 0.1177s | 0.4693s |
| 16s | LightGBM P95 | 82.41% | 4,661,838 | **0.1165s** | **0.4647s** |
| 16s | Oracle | 84.85% | 4,015,457 | 0.1050s | 0.4577s |

## 4. 所有恢复轮次：统一相对比较

本节所有表采用相同符号：

- Cache hit：候选策略减 baseline，单位为百分点（pp）；
- 其他指标：相对 baseline 的降低比例；
- **正数表示候选策略更好，负数表示退化。**

### 4.1 P50 / P90 / P95 相对 LRU

| 平均间隔 | 候选策略 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | P50 | +2.64 pp | +6.44% | +1.53% | +1.30% |
| 2s | P90 | **+7.68 pp** | **+18.70%** | **+19.80%** | +11.66% |
| 2s | P95 | +6.93 pp | +16.89% | +18.41% | **+16.15%** |
| 8s | P50 | +2.33 pp | +6.04% | +0.34% | −4.72% |
| 8s | P90 | **+6.24 pp** | **+16.21%** | **+11.03%** | **+8.86%** |
| 8s | P95 | +6.11 pp | +15.88% | +6.80% | +3.24% |
| 16s | P50 | +5.05 pp | +19.69% | +10.80% | +3.74% |
| 16s | P90 | **+8.37 pp** | **+32.63%** | +24.06% | +13.69% |
| 16s | P95 | +8.07 pp | +31.43% | **+24.83%** | **+14.53%** |

### 4.2 P50 / P90 / P95 相对 Session-Ref

这组比较隔离 prediction time 在基本 session-reference protection 之上的额外价值。

| 平均间隔 | 候选策略 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | P50 | −1.70 pp | −4.64% | −8.62% | −2.42% |
| 2s | P90 | **+3.33 pp** | **+9.08%** | **+11.54%** | +8.33% |
| 2s | P95 | +2.59 pp | +7.05% | +10.01% | **+12.99%** |
| 8s | P50 | −1.07 pp | −3.05% | −3.40% | −10.26% |
| 8s | P90 | **+2.85 pp** | **+8.11%** | **+7.69%** | **+4.04%** |
| 8s | P95 | +2.72 pp | +7.75% | +3.30% | −1.88% |
| 16s | P50 | −0.96 pp | −4.89% | −5.25% | −2.30% |
| 16s | P90 | **+2.36 pp** | **+12.01%** | +10.39% | +8.27% |
| 16s | P95 | +2.05 pp | +10.45% | **+11.31%** | **+9.16%** |

### 4.3 Prediction quantile 消融

第一组直接比较 P90 与 P50；第二组直接比较 P95 与 P90。

| 平均间隔 | 候选策略 | Baseline | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 2s | P90 | P50 | +5.03 pp | +13.11% | +18.56% | +10.50% |
| 8s | P90 | P50 | +3.92 pp | +10.83% | +10.73% | +12.97% |
| 16s | P90 | P50 | +3.32 pp | +16.11% | +14.87% | +10.34% |
| 2s | P95 | P90 | −0.74 pp | −2.23% | −1.73% | +5.08% |
| 8s | P95 | P90 | −0.13 pp | −0.40% | −4.75% | −6.17% |
| 16s | P95 | P90 | −0.31 pp | −1.78% | +1.02% | +0.97% |

P90 相对 P50 在三档负载、四项指标上全部改善。P95 相对 P90 则没有一致收益：cache hit 和重计算三档都略差，TTFT 只在部分负载改善。

## 5. 长工具暂停恢复

该口径仅包含 509 次 long-tool resumes，是 ToolKV 的核心目标场景。

### 5.0 定义

`long_tool_resume` 指满足以下条件的**恢复轮次**，而不是某一种工具名称，也不是一个完整 session：

1. 当前 LLM round 之前确实存在一个 tool phase，即当前轮是工具返回后的 resume；
2. 前一个 tool phase 的真实跨度严格大于 10 秒；
3. 前一个 tool phase 不包含人工交互工具 `AskUserQuestion` 或 `request_user_input`；
4. 工具结束后存在当前这个后续 LLM round，因此 terminal tool call 不计入 resume。

原始 trace 的 long-pause 标记范围是 `(10s, 3600s]`。本次 replay 又按完整 session 过滤掉任何单阶段等待超过 300s 的 session，因此实际实验中的 509 次 long-tool resumes，其前序 tool phase 均落在 `(10s, 300s]`。

换句话说，计数单位是“恢复轮次”：同一个 session 可以贡献多次 long-tool resume；一次 tool phase 即使包含多个并行或连续 tool calls，也只对应后面的一个 resume round。509 不是 session 数，也不是 tool-call 数。

### 5.1 绝对结果

| 平均间隔 | 策略 | Cache hit | Recomputed tokens | TTFT mean | TTFT p95 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | LRU | 11.41% | 9,222,335 | 0.5099s | 0.9093s |
| 2s | Session-Ref | 19.70% | 8,359,500 | 0.4603s | 0.8650s |
| 2s | LightGBM P50 | 20.43% | 8,283,153 | 0.4764s | 0.9343s |
| 2s | LightGBM P90 | **27.97%** | **7,498,897** | 0.4147s | 0.8734s |
| 2s | LightGBM P95 | 27.91% | 7,504,862 | **0.4066s** | **0.7829s** |
| 2s | Oracle | 36.36% | 6,624,975 | 0.3761s | 0.8076s |
| 8s | LRU | 16.52% | 8,690,962 | 0.4857s | 0.9440s |
| 8s | Session-Ref | 23.82% | 7,930,792 | 0.4526s | 0.9037s |
| 8s | LightGBM P50 | 26.99% | 7,600,500 | 0.4461s | 0.9611s |
| 8s | LightGBM P90 | 33.16% | 6,957,907 | **0.3923s** | **0.8583s** |
| 8s | LightGBM P95 | **33.52%** | **6,920,442** | 0.4118s | 0.8694s |
| 8s | Oracle | 41.83% | 6,055,721 | 0.3469s | 0.7845s |
| 16s | LRU | 43.92% | 5,837,835 | 0.2926s | 0.6533s |
| 16s | Session-Ref | 59.23% | 4,244,350 | 0.2301s | 0.5946s |
| 16s | LightGBM P50 | 58.98% | 4,270,114 | 0.2387s | 0.6097s |
| 16s | LightGBM P90 | **65.36%** | **3,606,290** | 0.1994s | 0.5605s |
| 16s | LightGBM P95 | 65.08% | 3,635,256 | **0.1983s** | **0.5484s** |
| 16s | Oracle | 70.66% | 3,054,236 | 0.1726s | 0.5341s |

2s P95 的 TTFT p95 略低于本次 Oracle（0.7829s 对 0.8076s）。这不表示预测优于真实时间，而是单次独立容器运行的 TTFT 抖动；更稳定的 cache/recompute 指标仍显示 Oracle 最好。

### 5.2 P50 / P90 / P95 相对 LRU

| 平均间隔 | 候选策略 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | P50 | +9.02 pp | +10.18% | +6.55% | −2.74% |
| 2s | P90 | **+16.55 pp** | **+18.69%** | +18.67% | +3.95% |
| 2s | P95 | +16.50 pp | +18.62% | **+20.26%** | **+13.91%** |
| 8s | P50 | +10.47 pp | +12.55% | +8.14% | −1.82% |
| 8s | P90 | +16.65 pp | +19.94% | **+19.22%** | **+9.07%** |
| 8s | P95 | **+17.01 pp** | **+20.37%** | +15.22% | +7.90% |
| 16s | P50 | +15.06 pp | +26.85% | +18.42% | +6.68% |
| 16s | P90 | **+21.44 pp** | **+38.23%** | +31.86% | +14.19% |
| 16s | P95 | +21.16 pp | +37.73% | **+32.22%** | **+16.06%** |

## 6. 所有轮次

该口径包含首次请求，因此 prediction 对恢复请求的收益会被稀释。

| 平均间隔 | 策略 | Cache hit | Recomputed tokens | TTFT mean | TTFT p95 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | LRU | 53.17% | 14,663,975 | 0.2860s | 0.7622s |
| 2s | Session-Ref | 56.84% | 13,512,915 | 0.2638s | 0.7131s |
| 2s | LightGBM P50 | 55.40% | 13,964,080 | 0.2822s | 0.7398s |
| 2s | LightGBM P90 | **59.66%** | **12,630,265** | **0.2387s** | 0.6791s |
| 2s | LightGBM P95 | 59.02% | 12,831,319 | 0.2412s | **0.6549s** |
| 2s | Oracle | 63.05% | 11,569,065 | 0.2264s | 0.6399s |
| 8s | LRU | 55.26% | 14,009,251 | 0.2704s | 0.7718s |
| 8s | Session-Ref | 58.13% | 13,109,652 | 0.2655s | 0.7502s |
| 8s | LightGBM P50 | 57.23% | 13,391,100 | 0.2719s | 0.8131s |
| 8s | LightGBM P90 | **60.52%** | **12,363,530** | **0.2510s** | **0.7216s** |
| 8s | LightGBM P95 | 60.39% | 12,401,997 | 0.2599s | 0.7709s |
| 8s | Oracle | 64.24% | 11,197,868 | 0.2274s | 0.6849s |
| 16s | LRU | 66.18% | 10,590,165 | 0.1790s | 0.5423s |
| 16s | Session-Ref | 71.27% | 8,996,680 | 0.1605s | 0.5116s |
| 16s | LightGBM P50 | 70.45% | 9,251,299 | 0.1653s | 0.5208s |
| 16s | LightGBM P90 | **73.26%** | **8,371,420** | 0.1488s | 0.4729s |
| 16s | LightGBM P95 | 73.00% | 8,452,947 | **0.1473s** | **0.4686s** |
| 16s | Oracle | 75.07% | 7,806,566 | 0.1385s | 0.4626s |

## 7. Prediction quality

P50、P90 和 P95 使用相同特征与相同的 1,281 个恢复 hint；P95 来自包含 0.95 quantile head 的独立训练 artifact。

| 指标 | LightGBM P50 | LightGBM P90 | LightGBM P95 |
| --- | ---: | ---: | ---: |
| Mean absolute log error | **1.4350** | 1.8583 | 2.2361 |
| 预测落在真实时间 0.5×–2× 内 | **42.54%** | 27.09% | 21.78% |

点预测误差随 quantile 升高而增加是预期现象，但 eviction 的代价不对称：低估会使 KV 保护在工具返回前失效，适度高估主要延长保护。因此 P90 的 retention 明显优于 P50。继续升到 P95 后，有限容量下的相对保护排序开始损失效率，因此并没有继续改善 token retention。

## 8. 负载趋势与选择

- 2s 很快达到 30 active-session 上限，是饱和压力测试；后续 session 会在客户端 semaphore 排队，不能视为完全无阻塞的 open-loop Poisson system。
- 8s 是更适合作为主实验的中高负载点；该点 P90 在 cache、recompute 和 TTFT 上总体最稳定。
- 16s 的 cache pressure 较低，但 P90 相对 Session-Ref 仍额外减少 12.01% 的恢复重计算。
- P50 → P90 带来一致改善，证明 tail-aware prediction 有效；P90 → P95 没有一致改善，说明 quantile 不是越高越好。

## 9. 实验限制

- 每个 condition 只有一个 seed，没有置信区间，不能声称统计显著性。
- TTFT 受独立 H100 容器运行时抖动影响；cache hit 和 recomputed tokens 通常更稳定。
- 16s Oracle 的首次 execution 被 Modal 抢占，最终值来自相同 seed、相同配置的自动完整重跑。
- workload 删除了包含单阶段真实等待超过 300s 的完整 sessions，因此结论只适用于过滤后的 234-session trace。
- 当前结果没有正式 TPOT 指标。
- 三档负载共享相同的 session 顺序和标准化随机 arrival draws，但实际运行调度会自然分叉。

## 10. 推荐论文表述

> Across Poisson arrival workloads with 2s, 8s, and 16s mean inter-arrival times under a 200K-token KV cache, ToolKV with LightGBM-P90 latency hints consistently improves resume cache hit rate, recomputation, and mean TTFT over both LRU and session-reference retention. Relative to LRU, P90 reduces resume recomputation by 16.2–32.6% and long-tool resume recomputation by 18.7–38.2%. LightGBM-P50 yields lower point-prediction error but worse retention, while increasing the prediction quantile from P90 to P95 slightly increases resume recomputation by 0.4–2.2%. These results show that tail-aware estimates are better aligned with the asymmetric cost of premature KV eviction, but that increasingly conservative quantiles do not monotonically improve cache retention.

同时需要披露：所有 condition 仅运行一个 seed，TTFT 存在容器运行时抖动；2s P95 的 long-tool TTFT p95 略低于本次 Oracle，不能解释为 P95 优于真实时间上界。

## 11. 结果来源

- `toolkv_p0_results/p234_poisson_2s_cap200k_s1/`：6 个策略结果；
- `toolkv_p0_results/p234_poisson_8s_cap200k_s1/`：6 个策略结果；
- `toolkv_p0_results/p234_poisson_16s_cap200k_s1/`：6 个策略结果。

为满足仓库 1.5MB 的单文件检查，Git 中保存无损压缩的 `*.json.gz`；本地原始 JSON 保持不变：

```bash
gzip -dc path/to/result.json.gz | python3 -m json.tool
```

本报告数值直接来自结果 JSON 的 `summary`、`configuration`、`job` 和 `server_info` 字段，未修改原始结果文件。
