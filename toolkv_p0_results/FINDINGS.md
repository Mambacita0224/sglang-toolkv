# ToolKV P0 实验结论（2026-11-20）

Qwen3-4B，Modal H100，TraceLab 30 条完整 trajectory。所有策略都跑同一份改过的代码（`sglang-kernel==0.4.10`）。
3 个 seed 是真正不同的负载：session 到达顺序打乱，开始时间在 30 s 窗口内错开。
"减少"均指长暂停（>10 s，非人工工具）恢复时的重算 tokens，对比 session_refs。95% 置信区间用按 (seed, session) 分组的 bootstrap 求得。
完整表格：`batch1_report.md`、`checks_report.md`。

## 1. Oracle ToolKV：稳定赢，压力下"剩余时间"打分更好

| KV 容量 | ToolKV oracle（exp 打分） | ToolKV oracle（remaining 打分） |
|---|---:|---:|
| 满（约 422K） | 25.7% [13.8, 36.4]，3/3 | 25.5% [13.6, 36.5]，3/3 |
| 200K | 18.4% [12.3, 24.7]，3/3 | **21.3%** [14.6, 28.1]，3/3 |

- 两档容量下都是 3 个 seed 全赢，置信区间不跨 0。
- 满容量时两种打分没区别；容量收紧后 remaining 更好，和离线模拟器的预测一致。
- 离线模拟器里，满容量时 oracle 版 ToolKV 和 Belady 离线最优只差约 1%，说明打分公式本身已接近上限。

## 2. 瓶颈是等待时间的预测

| hint 来源 | 预测误差：平均 \|log 误差\| / 2 倍以内比例 | 200K | 满容量 |
|---|---|---:|---:|
| oracle（真实值） | 0 / 100% | 18.4% | 25.7% |
| noisy（真实值 × e^N(0,1)） | 0.8 / 52% | 14.7% [8.2, 21.1] | 22.3% [8.9, 34.8] |
| predicted（按工具名的几何均值 + 先验） | 1.6 / 27% | 2.5% [−8.3, 11.3] | 11.5% [−1.4, 22.8] |
| predicted + remaining 打分 | 同上 | 7.6% [−2.6, 17.0] | 20.3% [3.8, 33.8] |
| **prior_p90（先验里每个工具的 p90，固定不更新）** | 1.7 / 34% | **12.6%** [5.9, 19.1]，3/3 | **22.4%** [12.6, 32.3]，3/3 |
| constant（统一 10 s，相当于只按 R 排） | 2.2 / 14% | 8.0% [3.6, 12.5] | 14.6% [6.8, 23.1] |

- 误差在 2 倍左右时（noisy），大部分收益还在。
- 但按工具名在线预测的版本，在 200K 下和"不用时间信号"（constant）差不多。
- 离线筛选（`predictor_screen.py`，与 GPU 结果吻合）发现，**直接用先验里每个工具的 p90**、配 exp 打分效果最好：200K 下 +13.1%，满容量 +16.2%，能拿回 oracle 收益的六到八成。原因是重尾工具宁可高估。
- GPU 确认实验结果和离线筛选一致：`prior_p90` 能拿回 oracle 收益的 **69%（200K）/ 87%（满容量）**，是目前最好的可部署方案。
  它的平均误差并不比 predicted 小，赢在排序：对重尾工具保守地往高估。
- prior_p90 配 remaining 打分在 200K 下更差：7.7% [−3.5, 18.0]，和离线筛选的结论一致。
  原因是 remaining 打分依赖预测的绝对剩余时间，而 p90 系统性高估，导致临近返回的 session 得不到应有的提升。
  所以**推荐的可部署配置是 prior_p90 + exp 打分**；只有当预测比较准时（oracle），remaining 打分才更好。
- 下一步可以把工具参数长度（input_chars）作为额外特征加进预测器。

## 3. 基线

- **session_refs 比 LRU 好很多**：200K 下 LRU 比 session_refs 多重算 25.8%，满容量多 52.1%。
- **T-LRU（阈值 14800）重算比 session_refs 多 18–63%。** 它本来就是用命中率换尾延迟，p95 TTFT 和 session_refs 差不多，但不如 ToolKV oracle。
- 跨 seed 看 p95 TTFT 波动较大，置信区间宽。主要指标以重算 tokens 为准，TTFT 只用来看方向。

## 4. 正确性

- 开 `--enable-deterministic-inference` 后，LRU 和 ToolKV 的**输出 100% 一致**。
  不开时，同一配置重复跑两次也只有 34–71% 一致。所以之前看到的输出差异来自 kernel 和 batch 的不确定性，不是 ToolKV 改了结果。
- GSM8K（sgl-eval，200 题，temperature 0，关闭 thinking）：LRU 0.94，ToolKV 0.93，差 2 题，在噪声范围内。
- 单元测试 9/9 通过，其中包括 `score_mode` 的 3 个新测试。

## 5. 开销（`overhead.jsonl`，CPU）

| session 数 | radix 节点数 | 构建分数 p50 | 每次 evict 额外开销 |
|---:|---:|---:|---:|
| 30 | 601 | 0.13 ms | +0.2 ms |
| 300 | 6,001 | 1.5 ms | +0.2 ms |
| 1,000 | 20,001 | 5.6 ms | +7.7 ms |

开销随规模线性增长。在本实验规模下可以忽略，每次恢复的平均 TTFT 能省约 50 ms。上千个 session 时，可以考虑改成增量更新分数。

## 6. 共享前缀（`--shared-prefix model`）

TraceLab 第一轮的 `prefix_tokens`（大约 13K）就是 provider 在共享 system prompt 上的缓存命中。
replay 里给同一模型的 session 用同一个合成前缀块，30 个 session 第一轮共 483K tokens，其中 342K 跨 session 共享。
GPU 上第一轮实际命中 260K，没命中的是各组里最先到达的那个 session。完整表格见 `shared_report.md`。

| 对比 session_refs（长暂停恢复的重算 tokens） | 200K | 满容量 |
|---|---:|---:|
| LRU | −42.3% [−57.7, −28.0] | −11.0% [−21.0, −3.9] |
| ToolKV constant | 8.4% [2.6, 14.7]，3/3 | 0.0% |
| ToolKV oracle（exp） | 19.3% [10.8, 27.7]，3/3 | 0.0% |
| ToolKV oracle（remaining） | **25.6%** [16.8, 34.7]，3/3 | 0.0% |
| ToolKV predicted（remaining） | 8.3% [−5.1, 20.7]，2/3 | 0.0% |

- 共享前缀让总显存需求下降。满容量时，有引用的 session KV 根本不会被驱逐，所以 ToolKV 各配置和 session_refs 完全一样（每个 seed 重算 tokens 都相同）。
  这也说明：没有显存压力时，ToolKV 什么都不改，不会带来坏处。
- 200K 有压力时，remaining 打分的优势比私有前缀时更大（25.6% 对 21.3%）。
- **可部署配置**（prior_p90，exp 打分）在共享前缀负载、200K 下：13.8% [6.1, 21.9]，3/3。
- **消融：把共享节点上的分数从求和改成取 max**（`SGLANG_USE_RETENTION_MAX_AGGREGATION=1`）**没有可测出的差别**：
  exp 打分 19.3% 对 19.8%，remaining 打分 25.6% 对 26.0%。

  原因是共享前缀在 radix 树里是内部节点，只有它所有的子节点都被驱逐之后才轮得到它，而有 session 引用的节点本来就排在最后才驱逐。所以真正在竞争显存的是各 session 私有的后缀，ToolKV 的收益来自给这些后缀排序。
  报告里不宜把"感知前缀共享（prefix-sharing-aware）"写成收益来源。共享前缀的复用由 radix 树本身完成，ToolKV 在这种负载下仍然有效、也不会造成损害。

## 局限

- 只用了一个模型（Qwen3-4B）和 30 条 trajectory。replay 的内容是合成 token，只保留了每轮的长度结构。
- 预测器只用到工具名，没有用工具参数，TraceLab 公开数据里也没有参数内容。
- 离线模拟器释放分叉分支的方式偏乐观，有约 2–4 个百分点的整体偏差，但策略之间的排序和 GPU 结果一致。
