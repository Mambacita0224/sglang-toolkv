# ToolKV Poisson Arrival / 200K KV Cache 实验报告

## 1. 结论摘要

本实验在同一份 234-session TraceLab-derived replay workload 上，以 Poisson session arrivals 比较三档负载（平均到达间隔 2s、8s、16s）和五种 KV cache 策略（LRU、Session-Ref、ToolKV LightGBM P50、ToolKV LightGBM P90、ToolKV Oracle）。所有运行的 KV cache 容量均精确限制为 200,000 tokens。

主要结论：

- 在三档负载的 `all_resumes` 口径中，LightGBM P90 均同时优于 LRU 和 Session-Ref：cache hit ratio 更高，重计算更少，TTFT mean 和 p95 更低。
- LightGBM P50 虽然预测误差更小，但三档负载的 cache/recompute/TTFT 均弱于 P90，并且 `all_resumes` 整体略弱于 Session-Ref。这表明 retention 预测的代价不对称：低估工具长尾会过早撤销 KV 保护，P90 比中位数更适合 eviction。
- 相比 LRU，LightGBM P90 在 2s、8s、16s 条件下分别减少 **18.70%**、**16.21%**、**32.63%** 的恢复重计算 tokens。
- 在 509 次长工具暂停恢复中，相比 LRU，LightGBM P90 分别减少 **18.69%**、**19.94%**、**38.23%** 的重计算 tokens。
- Oracle 在所有主要指标和负载下均表现最好，说明提高时间预测质量仍有明显收益空间。
- 唯一需要保留的例外是：在 2s 饱和负载的长工具恢复中，LightGBM P90 的 TTFT p95 为 0.8734s，略高于 Session-Ref 的 0.8650s（高 0.97%）；但其 cache hit、重计算量和 TTFT mean 仍明显更好。

## 2. 实验设置与完整性检查

| 项目 | 设置 |
| --- | --- |
| 模型 | Qwen/Qwen3-4B |
| GPU | 每个策略一个独立 Modal H100 容器 |
| 数据 | 234 sessions、1,587 rounds、2,231 tool calls |
| 恢复轮次 | 1,281 |
| 长工具恢复 | 509 |
| 工具等待 | TraceLab 记录的真实等待时间，`time_scale=1.0` |
| Session arrivals | Poisson；平均间隔配置为 2s、8s、16s |
| 最大 active sessions | 30 |
| KV cache | `--max-total-tokens 200000`；实际 `max_total_num_tokens=200000` |
| 模型 context length | 32,768 tokens |
| 随机种子 | Replay seed 1；SGLang seed 43 |
| ToolKV score | Exponential (`exp`) |
| 重复次数 | 每个 condition 1 次 |

15 个结果文件均已解析验证；每个文件都包含完整的 234 sessions，且服务器记录的实际 KV 容量均为 200,000 tokens。

Poisson 只控制每个 session 第一次进入系统的计划时间。session 内后续轮次由真实工具等待时间和运行时进度决定。五种策略在同一负载下使用完全相同的 session 顺序和计划 arrival timestamps。

### 实际生成的 arrival schedule

由于只有 234 个有限样本，实际样本均值不会精确等于配置均值；三档 workload 使用同一组随机数并按比例缩放。

| 配置平均间隔 | 实际平均间隔 | 最后一个计划到达时间 | 负载定位 |
| ---: | ---: | ---: | --- |
| 2s | 1.859s | 433.248s | 饱和/压力负载 |
| 8s | 7.438s | 1,732.994s | 中高负载 |
| 16s | 14.875s | 3,465.987s | 低负载 |

## 3. 主要结果：所有恢复轮次

### 3.1 Cache hit ratio

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 58.96% | 63.31% | 61.61% | **66.64%** | 70.65% |
| 8s | 61.50% | 64.90% | 63.83% | **67.75%** | 72.09% |
| 16s | 74.34% | 80.35% | 79.39% | **82.71%** | 84.85% |

### 3.2 Recomputed tokens

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 10,872,866 | 9,721,806 | 10,172,971 | **8,839,156** | 7,777,956 |
| 8s | 10,200,076 | 9,300,477 | 9,583,778 | **8,546,163** | 7,394,087 |
| 16s | 6,799,056 | 5,205,571 | 5,460,190 | **4,580,311** | 4,015,457 |

### 3.3 TTFT mean

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 0.2801s | 0.2540s | 0.2759s | **0.2247s** | 0.2096s |
| 8s | 0.2600s | 0.2506s | 0.2592s | **0.2314s** | 0.2063s |
| 16s | 0.1550s | 0.1314s | 0.1383s | **0.1177s** | 0.1050s |

### 3.4 TTFT p95

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 0.7936s | 0.7648s | 0.7833s | **0.7011s** | 0.6607s |
| 8s | 0.7968s | 0.7568s | 0.8344s | **0.7262s** | 0.6940s |
| 16s | 0.5437s | 0.5116s | 0.5234s | **0.4693s** | 0.4577s |

## 4. LightGBM P90 相对改善：所有恢复轮次

### 4.1 相对 LRU

| 平均间隔 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | ---: | ---: | ---: | ---: |
| 2s | +7.68 pp | 18.70% | 19.80% | 11.66% |
| 8s | +6.24 pp | 16.21% | 11.03% | 8.86% |
| 16s | +8.37 pp | 32.63% | 24.06% | 13.69% |

### 4.2 相对 Session-Ref

这组比较隔离了“时间预测”在基本 session reference protection 之上的额外收益。

| 平均间隔 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | ---: | ---: | ---: | ---: |
| 2s | +3.33 pp | 9.08% | 11.54% | 8.33% |
| 8s | +2.85 pp | 8.11% | 7.69% | 4.04% |
| 16s | +2.36 pp | 12.01% | 10.39% | 8.27% |

### 4.3 P90 相对 P50

| 平均间隔 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | ---: | ---: | ---: | ---: |
| 2s | +5.03 pp | 13.11% | 18.56% | 10.50% |
| 8s | +3.92 pp | 10.83% | 10.73% | 12.97% |
| 16s | +3.32 pp | 16.11% | 14.87% | 10.34% |

## 5. 长工具暂停恢复

该口径仅包含 509 次 long-tool resumes，是 ToolKV 的核心目标场景。

### 5.1 Cache hit ratio

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 11.41% | 19.70% | 20.43% | **27.97%** | 36.36% |
| 8s | 16.52% | 23.82% | 26.99% | **33.16%** | 41.83% |
| 16s | 43.92% | 59.23% | 58.98% | **65.36%** | 70.66% |

### 5.2 Recomputed tokens

| 平均到达间隔 | LRU | Session-Ref | LightGBM P50 | LightGBM P90 | Oracle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2s | 9,222,335 | 8,359,500 | 8,283,153 | **7,498,897** | 6,624,975 |
| 8s | 8,690,962 | 7,930,792 | 7,600,500 | **6,957,907** | 6,055,721 |
| 16s | 5,837,835 | 4,244,350 | 4,270,114 | **3,606,290** | 3,054,236 |

### 5.3 TTFT

| 平均间隔 | 策略 | TTFT mean | TTFT p95 |
| ---: | --- | ---: | ---: |
| 2s | LRU | 0.5099s | 0.9093s |
| 2s | Session-Ref | 0.4603s | **0.8650s** |
| 2s | LightGBM P50 | 0.4764s | 0.9343s |
| 2s | LightGBM P90 | **0.4147s** | 0.8734s |
| 2s | Oracle | 0.3761s | 0.8076s |
| 8s | LRU | 0.4857s | 0.9440s |
| 8s | Session-Ref | 0.4526s | 0.9037s |
| 8s | LightGBM P50 | 0.4461s | 0.9611s |
| 8s | LightGBM P90 | **0.3923s** | **0.8583s** |
| 8s | Oracle | 0.3469s | 0.7845s |
| 16s | LRU | 0.2926s | 0.6533s |
| 16s | Session-Ref | 0.2301s | 0.5946s |
| 16s | LightGBM P50 | 0.2387s | 0.6097s |
| 16s | LightGBM P90 | **0.1994s** | **0.5605s** |
| 16s | Oracle | 0.1726s | 0.5341s |

表中粗体用于比较 LightGBM P90 与非时间预测 baselines；Oracle 是真实时间上界。在 2s 条件下，LightGBM P90 的长工具 TTFT mean 优于 Session-Ref，但 p95 略差 8.4ms，因此不能声称该子集的所有 tail-latency 指标都改善。

### 5.4 LightGBM P90 相对 LRU

| 平均间隔 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| ---: | ---: | ---: | ---: | ---: |
| 2s | +16.55 pp | 18.69% | 18.67% | 3.95% |
| 8s | +16.65 pp | 19.94% | 19.22% | 9.07% |
| 16s | +21.44 pp | 38.23% | 31.86% | 14.19% |

## 6. 所有轮次结果

该口径包含首次请求，因此 ToolKV 对恢复请求的收益会被稀释。

| 平均间隔 | 策略 | Cache hit | Recomputed tokens | TTFT mean | TTFT p95 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2s | LRU | 53.17% | 14,663,975 | 0.2860s | 0.7622s |
| 2s | Session-Ref | 56.84% | 13,512,915 | 0.2638s | 0.7131s |
| 2s | LightGBM P50 | 55.40% | 13,964,080 | 0.2822s | 0.7398s |
| 2s | LightGBM P90 | **59.66%** | **12,630,265** | **0.2387s** | **0.6791s** |
| 2s | Oracle | 63.05% | 11,569,065 | 0.2264s | 0.6399s |
| 8s | LRU | 55.26% | 14,009,251 | 0.2704s | 0.7718s |
| 8s | Session-Ref | 58.13% | 13,109,652 | 0.2655s | 0.7502s |
| 8s | LightGBM P50 | 57.23% | 13,391,100 | 0.2719s | 0.8131s |
| 8s | LightGBM P90 | **60.52%** | **12,363,530** | **0.2510s** | **0.7216s** |
| 8s | Oracle | 64.24% | 11,197,868 | 0.2274s | 0.6849s |
| 16s | LRU | 66.18% | 10,590,165 | 0.1790s | 0.5423s |
| 16s | Session-Ref | 71.27% | 8,996,680 | 0.1605s | 0.5116s |
| 16s | LightGBM P50 | 70.45% | 9,251,299 | 0.1653s | 0.5208s |
| 16s | LightGBM P90 | **73.26%** | **8,371,420** | **0.1488s** | **0.4729s** |
| 16s | Oracle | 75.07% | 7,806,566 | 0.1385s | 0.4626s |

## 7. 预测质量与 Oracle 上界

LightGBM P50 和 P90 在所有负载下使用同一预测器和同一组 1,281 个恢复 hint：

| 指标 | LightGBM P50 | LightGBM P90 |
| --- | ---: | ---: |
| Mean absolute log error | **1.4350** | 1.8583 |
| 预测落在真实时间 0.5×–2× 内 | **42.54%** | 27.09% |

P50 的常规预测误差指标优于 P90，但 retention 结果更差。原因是 eviction 的错误代价不对称：低估返回时间会使保护在工具完成前衰减或失效，而适度高估主要是延长保护。P90 因此比 P50 更符合该系统目标。Oracle 始终进一步改善结果，表明预测校准仍有优化空间。

以 `all_resumes` 为例，Oracle 相比 LRU 的重计算降幅分别为：

- 2s：28.46%；
- 8s：27.51%；
- 16s：40.94%。

## 8. 负载趋势解释

- 从 2s/8s 到 16s，所有策略的 cache hit 和 TTFT 都明显改善，因为并发 cache pressure 降低。
- ToolKV 的价值并未在低负载消失。16s 条件下仍存在足够的多 session 竞争，LightGBM P90 相比 Session-Ref 额外减少 12.01% 的恢复重计算。
- P50 在三档 `all_resumes` 中都略弱于 Session-Ref，而 P90 都优于 Session-Ref；这一消融直接支持使用 tail-aware prediction，而非中位数 prediction。
- 2s 条件会快速达到 30 active-session 上限，因此它更适合作为饱和压力测试。其后续 session 会在客户端 semaphore 排队，不能被解释为完全无阻塞的 open-loop Poisson system。
- 8s 是更适合作为主实验的中高负载点；16s 展示低负载趋势；2s 展示饱和鲁棒性。

## 9. 实验限制

- 每个 condition 只有一个 seed，没有置信区间，不能声称统计显著性。
- TTFT 会受到独立 H100 容器的运行时抖动影响；token hit/recompute 指标通常更稳定。
- 16s Oracle 的首次 execution 被 Modal 抢占，最终结果来自使用相同 seed 和配置的自动完整重跑。
- workload 删除了包含单阶段真实等待超过 300s 的完整 sessions，因此结论仅针对过滤后的 234-session trace。
- 当前结果没有正式 TPOT 指标。
- 三档负载共享相同的 session 顺序和标准化随机 arrival draws，但不同负载的实际运行调度会自然分叉。

## 10. 推荐的论文表述

> Across Poisson arrival workloads with 2s, 8s, and 16s mean inter-arrival times under a 200K-token KV cache, ToolKV with LightGBM-P90 latency hints consistently improves resume cache hit rate, recomputation, and mean TTFT over both LRU and session-reference retention. Relative to LRU, it reduces resume recomputation by 16.2–32.6% and long-tool resume recomputation by 18.7–38.2%. Although LightGBM-P50 has lower point-prediction error, it underperforms P90 and session-reference retention, demonstrating that tail-aware estimates are better aligned with the asymmetric cost of premature KV eviction. Oracle latency hints further improve performance, indicating headroom from better latency prediction.

需要同时披露：2s 饱和负载下，LightGBM P90 的 long-tool TTFT p95 比 Session-Ref 略高 0.97%，且当前所有 condition 仅运行一个 seed。

## 11. 结果来源

- `toolkv_p0_results/p234_poisson_2s_cap200k_s1/`：5 个策略结果；
- `toolkv_p0_results/p234_poisson_8s_cap200k_s1/`：5 个策略结果；
- `toolkv_p0_results/p234_poisson_16s_cap200k_s1/`：5 个策略结果。

为满足仓库 1.5MB 的单文件检查，Git 中保存的是无损压缩的
`*.json.gz`；本地原始 JSON 保持不变。可以用以下命令读取：

```bash
gzip -dc path/to/result.json.gz | python3 -m json.tool
```

本报告中的数值均直接由上述 JSON 的 `summary`、`configuration`、`job`
和 `server_info` 字段计算，未修改原始结果文件。
