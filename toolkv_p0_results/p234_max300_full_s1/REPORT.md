# ToolKV 234-Session Full-Capacity 实验报告

## 1. 结论摘要

本实验在同一份 234-session TraceLab 回放数据上比较了四种 KV cache 策略：默认 LRU、Session-Ref、使用真实工具返回时间的 ToolKV Oracle，以及使用 LightGBM P90 预测时间的 ToolKV。

以最直接反映工具调用恢复效果的 `all_resumes` 为主指标，LightGBM P90 相比 LRU：

- cache hit ratio 从 **73.47%** 提高到 **82.70%**，增加 **9.24 个百分点**；
- recomputed tokens 从 **7,030,726** 降到 **4,583,725**，减少 **34.80%**；
- TTFT mean 从 **0.1850 s** 降到 **0.1316 s**，降低 **28.86%**；
- TTFT p95 从 **0.6122 s** 降到 **0.4741 s**，降低 **22.56%**。

在最困难的 509 次长工具暂停恢复中，LightGBM P90 相比 LRU 将重计算量减少 **40.48%**，将 TTFT mean 降低 **36.07%**，将 TTFT p95 降低 **19.66%**。

Oracle 仍然是表现最好的策略，说明更准确的工具完成时间预测仍有优化空间。但 LightGBM P90 已经明显优于 LRU，也优于仅保持 session 引用、但不使用时间预测的 Session-Ref。

## 2. 实验设置

| 项目 | 设置 |
| --- | --- |
| 模型 | Qwen/Qwen3-4B |
| GPU | 每个策略一个独立 Modal H100 容器 |
| 原始数据 | 261 个完整 TraceLab sessions |
| 长尾过滤 | 删除任意单阶段真实等待时间超过 300 s 的完整 session |
| 最终数据 | 234 sessions、1,587 rounds、2,231 tool calls |
| 恢复轮次 | 1,281 resumes |
| 长工具恢复 | 509 resumes |
| 时间缩放 | 1.0，按真实工具等待时间回放 |
| 并发 | 最多 30 个 active sessions；234 个 session 的计划启动偏移随机分布在最初 0–30 s，超过并发上限的 session 排队等待 |
| KV 容量 | SGLang 默认 Full；未设置人工 `max_total_tokens` 上限 |
| 随机种子 | seed 1 |
| ToolKV 打分 | exponential (`exp`) |
| LightGBM 预测值 | 每个工具阶段的 P90 完成时间 |

这里的 Full 表示没有像 200K 实验那样人为设置 KV token cap，并不表示运行期间绝对不会发生 eviction；GPU 的实际 KV 容量和并发请求仍然会造成缓存竞争。

## 3. 策略说明

| 策略 | 含义 |
| --- | --- |
| LRU | SGLang 的普通 LRU eviction，不启用 session-aware cache |
| Session-Ref | 启用 session radix cache，根据活跃 session 引用保护 KV，但不提供工具完成时间 |
| ToolKV Oracle | 使用真实工具等待时间作为 retention hint，是时间预测可达到的上界参考 |
| ToolKV LightGBM P90 | 使用 LightGBM 输出的 P90 工具完成时间作为 retention hint |

## 4. 主要结果：所有恢复轮次

| 策略 | Cache hit ratio | Recomputed tokens | Full-prefix survival | TTFT mean | TTFT p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| LRU | 73.47% | 7,030,726 | 77.67% | 0.1850 s | 0.6122 s |
| Session-Ref | 81.16% | 4,990,588 | 86.34% | 0.1423 s | 0.5367 s |
| ToolKV LightGBM P90 | **82.70%** | **4,583,725** | **87.04%** | **0.1316 s** | **0.4741 s** |
| ToolKV Oracle | 85.69% | 3,790,993 | 90.94% | 0.1121 s | 0.4535 s |

### 相对 LRU 的改善

| 策略 | Cache hit 增量 | 重计算减少 | TTFT mean 降低 | TTFT p95 降低 |
| --- | ---: | ---: | ---: | ---: |
| Session-Ref | +7.70 pp | 29.02% | 23.08% | 12.32% |
| ToolKV LightGBM P90 | **+9.24 pp** | **34.80%** | **28.86%** | **22.56%** |
| ToolKV Oracle | +12.23 pp | 46.08% | 39.38% | 25.91% |

LightGBM P90 相比 Session-Ref 进一步减少了 **8.15%** 的重计算 tokens，并将 TTFT mean 和 p95 分别降低 **7.51%** 和 **11.67%**。这部分增益可以归因于工具时间 hint，而不只是 session 引用保护。

## 5. 长工具暂停恢复结果

该子集包含 509 次长工具暂停后的恢复，是 ToolKV 最关键的目标场景。

| 策略 | Cache hit ratio | Recomputed tokens | Full-prefix survival | TTFT mean | TTFT p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| LRU | 41.93% | 6,045,668 | 44.79% | 0.3389 s | 0.7421 s |
| Session-Ref | 61.52% | 4,005,530 | 66.60% | 0.2416 s | 0.6461 s |
| ToolKV LightGBM P90 | **65.43%** | **3,598,492** | **68.96%** | **0.2167 s** | **0.5962 s** |
| ToolKV Oracle | 73.05% | 2,805,733 | 78.78% | 0.1747 s | 0.5219 s |

相对 LRU，LightGBM P90 在长工具恢复场景中：

- cache hit ratio 增加 **23.51 个百分点**；
- recomputed tokens 减少 **40.48%**；
- TTFT mean 降低 **36.07%**；
- TTFT p95 降低 **19.66%**。

## 6. 所有轮次结果

该口径还包括 session 首轮，因此对工具恢复策略的增益有所稀释。

| 策略 | Cache hit ratio | Recomputed tokens | TTFT mean | TTFT p95 |
| --- | ---: | ---: | ---: | ---: |
| LRU | 65.44% | 10,821,835 | 0.2643 s | 0.6810 s |
| Session-Ref | 71.95% | 8,781,697 | 0.2300 s | 0.5920 s |
| ToolKV LightGBM P90 | **73.25%** | **8,374,834** | **0.2210 s** | **0.5649 s** |
| ToolKV Oracle | 75.79% | 7,582,102 | 0.2019 s | 0.4976 s |

LightGBM P90 相比 LRU 在全部轮次上将重计算量减少 **22.61%**，TTFT mean 降低 **16.37%**，TTFT p95 降低 **17.06%**。

## 7. 预测质量

LightGBM P90 共为 1,281 个恢复轮次提供了 hint：

| 指标 | 结果 |
| --- | ---: |
| Mean absolute log error | 1.8583 |
| 预测落在真实时间 0.5×–2× 内 | 27.09% |

尽管逐条时间预测的误差仍然较大，它依然能改善 eviction 排序。这说明当前收益不要求准确预测每个调用的绝对完成时间；只要预测能够提供有用的相对保留优先级，便可能减少重要 session 的 KV 被过早淘汰。

Oracle 与 LightGBM P90 之间仍有明显差距。在 `all_resumes` 中，Oracle 比 LightGBM P90 少重计算 792,732 tokens，TTFT mean 低 19.45 ms，说明预测器准确度和校准仍是下一步优化方向。

## 8. 实验限制

- 当前只有 **一个随机种子**，没有置信区间，结果不能用于声称统计显著性。
- 四个策略分别运行在独立容器中，TTFT 会受到运行间 GPU 调度和批处理噪声影响；token 命中和重计算指标通常比小幅 TTFT 差异更稳定。
- 数据排除了单阶段等待超过 300 s 的 sessions，因此结论针对过滤后的 234-session 工作负载。
- 本次没有设置人工 KV cap；它不能直接替代此前 200K 容量压力实验。
- 当前结果文件记录 TTFT，但没有正式记录 TPOT，因此本报告不提供 TPOT 结论。
- LightGBM 训练排除了本次 261 个候选 replay sessions，以避免测试 session 泄漏；但仍应在更多独立 traces 上验证泛化能力。

## 9. 总结

在 234-session、真实时间工具回放、SGLang 默认 Full KV 容量下，ToolKV LightGBM P90 相比普通 LRU 和 Session-Ref 都取得了更高的缓存命中率、更少的 KV 重计算和更低的恢复 TTFT。收益在长工具暂停场景中最明显。

当前最稳妥的结论是：**工具完成时间预测能够在 session-aware KV retention 之上提供额外收益；即使现有 LightGBM P90 的逐条预测误差较大，其 eviction 排序仍然有效。** Oracle 上界表明，继续提高预测质量有望进一步接近 46% 的恢复重计算降幅和 39% 的平均恢复 TTFT 降幅。

## 10. 结果来源

- `lru_s1.json`
- `session_refs_s1.json`
- `toolkv_lgbm_p90_s1.json`
- `toolkv_oracle_s1.json`

上述文件均位于本报告所在目录。所有百分比均直接由对应 JSON 的 `summary` 字段计算，未对原始结果做修改。
