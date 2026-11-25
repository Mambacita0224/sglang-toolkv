# Predictor 分位数消融（Poisson 8s，200K）

设定：234 条 session 的 trace，Poisson 到达（平均间隔 8 s），最多 30 个 active session，
`--max-total-tokens 200000`，Qwen3-4B，H100，seed 1/2/3。
结果在 `p234_poisson_8s_cap200k_qabl_s{1,2,3}/`；seed 1 的 session_refs / oracle
基线沿用 `p234_poisson_8s_cap200k_s1/`。

hint 数据（都排除了 261 条 replay session）：
- `benchmark/toolkv/tracelab_latency_prior_261_holdout_q.json`：每个工具的 p50/p75/p90/p95/p99
- `benchmark/toolkv/tracelab_phase_quantiles_261_qabl.json`：lgbm / lgbm_tac / tool_empirical 的 phase 分位数，
  knots 为 0.1、0.25、0.5、0.75、0.9、0.95、0.99
- 生成方式：`modal run toolkv_modal_quantile_ablation.py`（CPU，会下载 TraceLab 并校验 SHA）

## 三部分实验

| 部分 | 谁跑 | 内容 | 次数 | 约花费 | 状态 |
|---|---|---|---:|---:|---|
| A | Yuhang | `{prior,lgbm}_p{50,75,90,95,99}~remaining` | 30 | $104 | 完成 |
| 1 | Yuhang | `lgbm_p{50..99}`（exp）、`lgbm_p90~survival`、`lgbm_tac_p90~remaining` | 21 | $73 | 完成 |
| 2 | 队友 | `lgbm_tac_p{50,75,95,99}~remaining`、`lgbm_tac_p90~survival` | 15 | $55 | 完成 |

## A 部分结果（remaining 打分）

相对 session_refs 的 recomputed token 减少量（配对 bootstrap，3 个 seed）：

| hint | 长暂停 resume（>10 s） | 全部 resume |
|---|---:|---:|
| oracle（上界） | 32.4% [29.7, 35.3] | 28.9% |
| lgbm_p50 | 16.1% [12.9, 19.5] | 4.9% |
| lgbm_p75 | 15.9% | 6.0% |
| lgbm_p90 | 14.7% | 5.5% |
| lgbm_p95 | 15.8% | 6.3% |
| lgbm_p99 | 13.8% | 4.1% |
| prior_p50 | 14.0% | 2.5% |
| prior_p75 | 13.7% | -0.2% |
| prior_p90 | 9.3% | -4.1% |
| prior_p95 | 10.0% | -2.0% |
| prior_p99 | 4.1% | -12.3% |

- remaining 打分下，lgbm 对分位数基本不敏感（14%–16%），约能拿到 oracle 收益的一半。
- 按工具统计的 prior，分位数越高越差：p99 普遍高估约 4 倍，在全部 resume 上反而输给 session_refs。

## 第一部分结果（exp / survival 打分）

相对 session_refs 的 recomputed token 减少量（3 个 seed）。最后一列是同一 hint 用 remaining 打分（A 部分）的结果，
括号里是离线筛选（predictor_screen.py，seed 1）的预测值：

| hint | exp：长暂停 resume | exp：全部 resume | remaining：长暂停 resume |
|---|---:|---:|---:|
| oracle | 23.8% [21.0, 26.8] | 20.9% | 32.4% |
| lgbm_p50 | 0.2% [-2.7, 3.0]（离线 0.7%） | -5.0% | 16.1% |
| lgbm_p75 | 5.1%（离线 5.7%） | 2.2% | 15.9% |
| lgbm_p90 | 10.2%（离线 11.5%） | 6.0% | 14.7% |
| lgbm_p95 | 11.7%（离线 11.9%） | 6.8% | 15.8% |
| lgbm_p99 | 13.8%（离线 15.0%） | 7.6% | 13.8% |
| lgbm_p90~survival | 12.8%（离线 13.1%） | 7.0% | — |
| lgbm_tac_p90 | — | — | 13.7%（离线 14.9%；全部 resume 4.1%） |

- **分位数怎么选取决于打分函数**：exp 打分下从 p50 的 0% 单调升到 p99 的 13.8%；
  remaining 打分下 p50 到 p99 都在 14%–16%。exp 需要故意高估（尾部分位数），才能接近 remaining 的效果。
- 最好的几种组合（lgbm_p50~remaining 16.1%、lgbm_p99 exp 13.8%、survival 12.8%、lgbm_tac_p90~remaining 13.7%）
  置信区间重叠，大约拿到 oracle-remaining 收益的一半。
- GPU 结果和离线筛选在 exp 和 survival 上相差不超过 1.5 个百分点，离线筛选可以用来挑选配置。

## 第二部分结果（lgbm_tac 的分位数）

相对 session_refs 的 recomputed token 减少量（配对 bootstrap，3 个 seed）。最后一列是 lgbm 同一分位数、
同一打分的结果（A 部分和第一部分），方便对比：

| hint | 长暂停 resume（>10 s） | 全部 resume | lgbm 同配置：长暂停 / 全部 |
|---|---:|---:|---:|
| lgbm_tac_p50~remaining | 17.6% [14.3, 21.0] | 8.0% [4.3, 11.6] | 16.1% / 4.9% |
| lgbm_tac_p75~remaining | 12.0% | 1.3% | 15.9% / 6.0% |
| lgbm_tac_p90~remaining | 13.7% | 4.1% | 14.7% / 5.5% |
| lgbm_tac_p95~remaining | 13.4% | 4.2% | 15.8% / 6.3% |
| lgbm_tac_p99~remaining | 10.5% | -1.1% | 13.8% / 4.1% |
| lgbm_tac_p90~survival | 12.6% | 6.2% | 12.8% / 7.0% |

（lgbm_tac_p90~remaining 是第一部分跑的，这里一起列出。）

- **lgbm_tac_p50~remaining 是整个消融里（不算 oracle）两个指标都最高的组合。** 和 lgbm_p50~remaining 配对：
  全部 resume 少重算 3.2% [0.5, 5.9]（3/3 seed），长暂停少重算 1.7% [-0.8, 4.1]，不显著。
- **lgbm_tac 在 remaining 下对分位数比 lgbm 敏感，低分位数更好。** p75 / p90 / p95 都比 p50 多重算
  4.7%–6.8%（长暂停，配对，3 个 seed 都输）；p99 最差，全部 resume 上只有 1/3 seed 赢 session_refs。
  p75 低于 p90 / p95，不单调，3 个 seed 下可能是噪声。
- **survival 打分下 lgbm_tac 和 lgbm 几乎一样**（长暂停 12.6% vs 12.8%）。
- 最好的组合仍然只拿到 oracle-remaining（32.4%）收益的一半左右。p50 是从 5 个分位数里事后挑出的最好值，
  领先幅度又小，写结论时要说明。
- 和 lgbm 的配对比较是在下面的分析命令后面加 `--baseline 'toolkv:lgbm_p50~remaining' --baseline 'toolkv:lgbm_tac_p50~remaining'` 得到的。

## 第二部分：怎么跑

在仓库根目录先拉最新代码，确认 dry run 列出 15 个任务：

```bash
git pull toolkv main
JOBS=$(python3 -c "
j=[f'toolkv:lgbm_tac_p{q}~remaining@{s}#200000' for q in (50,75,95,99) for s in (1,2,3)]
j+=[f'toolkv:lgbm_tac_p90~survival@{s}#200000' for s in (1,2,3)]
print(','.join(j))")
modal run toolkv_modal_poisson.py --mean-s 8 --namespace p234_poisson_8s_cap200k_qabl \
  --prior-name tracelab_latency_prior_261_holdout_q.json \
  --quantiles-name tracelab_phase_quantiles_261_qabl.json \
  --jobs "$JOBS" --dry-run
```

没问题就去掉 `--dry-run` 正式跑，大约 1.5 小时（每次约 $3.6，Modal 一般同时跑 10 个 H100）。
本地的 `modal run` 进程要一直开着，断了任务会丢；断了就重跑同一条命令，已有结果会自动跳过。
macOS 上可以用 `caffeinate -i -w <modal 的 pid>` 防止睡眠（合盖仍会睡眠）。

跑完后压缩并提交（仓库有 1.5 MB 的单文件限制）：

```bash
gzip -n toolkv_p0_results/p234_poisson_8s_cap200k_qabl_s*/*.json
git add toolkv_p0_results/p234_poisson_8s_cap200k_qabl_s*
```

分析：

```bash
cd benchmark/toolkv
python3 analyze_p0.py ../../toolkv_p0_results/p234_poisson_8s_cap200k_qabl_s*/*.json.gz \
  ../../toolkv_p0_results/p234_poisson_8s_cap200k_s1/{session_refs,toolkv_oracle}_s1_cap200000.json.gz \
  --baseline session_refs --baseline 'toolkv:oracle~remaining'
```

`p234_poisson_8s_cap200k_s1/toolkv_lgbm_p90_s1_cap200000.json.gz` 用的是旧的 quantile 文件，
不要和这里的 `lgbm_p90` 混在一起分析。
