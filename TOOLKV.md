# ToolKV：面向 agent 工具调用的 KV cache 保留策略

11-768 AI Agents 课程项目。本仓库基于 SGLang（上游快照 `sgl-project/sglang@f7cdb8f`，见第一个 commit）。
ToolKV 的思路：agent 调用工具、session 暂停时，根据"预计多久回来"和"回来后要重算多少 token"这两个信号，决定显存不够时优先保留哪些 KV。

**主要结论见 [`toolkv_p0_results/FINDINGS.md`](toolkv_p0_results/FINDINGS.md)。**

## 目录

| 路径 | 内容 |
|---|---|
| `python/sglang/srt/mem_cache/unified_cache/session_ref_tracker.py`、`components/full.py` | ToolKV 打分（`score_mode`：exp、remaining 或 survival）、共享前缀上的分数聚合，以及驱逐顺序 |
| `python/sglang/srt/{entrypoints,managers}/…` | `/update_session_retention` 接口，以及请求一路传到 cache 的代码 |
| `python/sglang/srt/environ.py` | 消融开关 `SGLANG_USE_RETENTION_MAX_AGGREGATION`：把共享节点的分数从求和改成取 max |
| `test/registered/unit/mem_cache/test_session_unified_radix_cache.py` | 单元测试，共 13 个 |
| `benchmark/toolkv/trajectory_replay.py` | 回放 TraceLab trajectory，支持 hint 模式、seed、到达时间错开、共享前缀 |
| `benchmark/toolkv/latency_predictor.py` | 工具等待时间的 hint 来源：oracle / noisy / predicted / prior_p90 / constant，以及 lgbm_* / tooldist_*（读取模型导出的分位数） |
| `benchmark/toolkv/analyze_p0.py` | 跨 seed 汇总，给出置信区间和配对 bootstrap，并检查输出一致性 |
| `benchmark/toolkv/offline_sim.py`、`predictor_screen.py` | CPU 模拟器（含 Belady 离线最优），以及预测器离线筛选 |
| `benchmark/toolkv/bench_retention_overhead.py` | 打分和驱逐的 CPU 开销测量 |
| `benchmark/toolkv/train_latency_model.py`、`toolkv_modal_latency_model.py` | 在 TraceLab 上训练 LightGBM 分位数模型预测工具耗时，并为 replay 导出每轮的等待时间分位数（`tracelab_phase_quantiles.json`） |
| `toolkv_modal_p0.py` | Modal 实验矩阵：单元测试、smoke 测试、实验矩阵、开销测试 |
| `toolkv_modal_prior.py` | 在 Modal 里下载 TraceLab 并导出每个工具的延迟先验 |
| `toolkv_p0_results/` | 11 月 20 日的全部结果（119 次 GPU 运行）和报告 |
| `toolkv_rerun_nov19/` | 11 月 19 日的重跑结果：2 种回放 × 6 个策略 × 3 遍 |
| `toolkv_modal_benchmark.py`、`toolkv_modal_trajectory_benchmark.py`、`toolkv_modal_verify.py` | 最早的几个 launcher |
| `toolkv_docs/` | proposal 阶段的笔记和相关工作 |

## 复现

```bash
modal run toolkv_modal_p0.py --unit                     # 单元测试，在 CPU 容器上跑
modal run toolkv_modal_p0.py --matrix main --dry-run    # 只列出要跑的任务
modal run toolkv_modal_p0.py --namespace main --matrix main --caps none,200000 \
    --prior-name tracelab_latency_prior.json
python benchmark/toolkv/analyze_p0.py toolkv_p0_results/main/*.json
```

job 的写法是 `policy[:hint_mode[~score_mode]]@seed[#cap]`，例如 `toolkv:prior_p90@2#200000`。

## 数据来源与许可

`benchmark/toolkv/tracelab_*.json` 和 `tracelab_latency_prior.json` 来自 TraceLab v0.0.1（SyFI Lab, University of Washington，<https://tracelab.cs.washington.edu>），按 CC BY 4.0 许可使用。请不要尝试识别其中的贡献者。SGLang 本身的代码遵循 Apache 2.0（见 `LICENSE`）。
