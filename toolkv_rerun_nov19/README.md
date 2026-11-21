# ToolKV 重跑结果（2026-11-19）

两种回放（controlled、trajectory）× 6 个策略（lru、tlru_3700、tlru_7400、tlru_14800、session_refs、toolkv）× 3 遍，共 36 次。
Modal H100，Qwen3-4B，约 4.9 GPU 小时。

- `report.html`：汇报页面，浏览器直接打开。
- `summary.txt`：每个策略 3 遍的平均、标准差和范围，以及输出 hash 和 LRU 的一致数。
- `results/{controlled,trajectory}/rep{1,2,3}/`：每个策略一个 JSON（replay 脚本原始输出，外加 `rerun` 字段记录服务器命令和耗时），旁边是 `.server.log` 和 `.replay.log`。
- `results/modal_call_ids.json`：Modal 任务 ID。
- `code/toolkv_modal_rerun.py`：启动脚本。放到 repo 根目录使用，会读 `python/sglang` 和 `benchmark/toolkv`。服务器和回放参数照抄 `toolkv_modal_benchmark.py` 和 `toolkv_modal_trajectory_benchmark.py`。
- `code/toolkv_rerun_summarize.py`：重新生成 summary：`python toolkv_rerun_summarize.py results`

和原 launcher 的区别：镜像里装回 `sglang-kernel==0.4.10`（现在的 dev 镜像带 0.4.11，没有 `sgl_kernel.flash_attn`）；LRU 用我们的代码不开 hint；T-LRU 带 `--radix-eviction-policy-config`；每个策略跑完立刻存 Modal Volume。
