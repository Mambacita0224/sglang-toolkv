# ToolKV P0 results

8 runs; server max_total_num_tokens: 200000

### all_rounds

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 1 | 46.32% | 1,818,432 | 48.19% | 0.366 | 0.967 |
| 200000 | toolkv:oracle | 1 | 58.49% | 1,406,294 | 59.04% | 0.301 | 0.832 |
| 200000 det | lru | 1 | 46.38% | 1,816,470 | 48.80% | 0.408 | 0.892 |
| 200000 det | toolkv:oracle | 1 | 60.29% | 1,345,109 | 62.05% | 0.325 | 0.838 |

### all_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 1 | 52.92% | 1,311,563 | 54.96% | 0.323 | 0.788 |
| 200000 | toolkv:oracle | 1 | 67.72% | 899,425 | 68.70% | 0.244 | 0.748 |
| 200000 det | lru | 1 | 52.99% | 1,309,601 | 55.73% | 0.330 | 0.817 |
| 200000 det | toolkv:oracle | 1 | 69.91% | 838,240 | 72.52% | 0.230 | 0.687 |

### long_tool_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 1 | 20.01% | 1,186,809 | 21.43% | 0.436 | 0.778 |
| 200000 | toolkv:oracle | 1 | 48.34% | 766,479 | 47.14% | 0.285 | 0.596 |
| 200000 det | lru | 1 | 18.06% | 1,215,756 | 20.00% | 0.475 | 0.820 |
| 200000 det | toolkv:oracle | 1 | 49.83% | 744,395 | 51.43% | 0.303 | 0.733 |

### paired vs session_refs (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|

### paired vs session_refs (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|

### paired vs lru (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | toolkv:oracle | 1 | 31.4% | [21.5%, 40.0%] | 1/1 | -0.040 |
| 200000 det | toolkv:oracle | 1 | 36.0% | [23.0%, 46.1%] | 1/1 | -0.131 |

### paired vs lru (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | toolkv:oracle | 1 | 35.4% | [23.6%, 45.8%] | 1/1 | -0.182 |
| 200000 det | toolkv:oracle | 1 | 38.8% | [24.8%, 49.1%] | 1/1 | -0.087 |

### hint quality (toolkv arms, all resumes)

| cap | arm | seed | hinted | mean abs log error | within 2x |
|---|---|---:|---:|---:|---:|
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |

### output agreement (fraction of rounds with identical output hash)

| run A | run B | agreement |
|---|---|---:|
| lru_s1_cap200000_det_r1 | lru_s1_cap200000_det_r2 | 100.0% |
| lru_s1_cap200000_r1 | lru_s1_cap200000_r2 | 34.3% |
| toolkv_oracle_s1_cap200000_det_r1 | toolkv_oracle_s1_cap200000_det_r2 | 100.0% |
| toolkv_oracle_s1_cap200000_r1 | toolkv_oracle_s1_cap200000_r2 | 71.1% |
| lru_s1_cap200000_det_r1 | toolkv_oracle_s1_cap200000_det_r1 | 100.0% |
| lru_s1_cap200000_r1 | toolkv_oracle_s1_cap200000_r1 | 60.2% |

### GSM8K (sgl-eval, 200 examples, temp 0, thinking off)

- lru_s1_cap200000_r1: {"aggregate": {"error_rate": 0.0, "score": 0.94, "stop_rate": 0.995, "truncated_rate": 0.005}, "base_url": "http://127.0.0.1:30000/v1", "gen": {"chat_template_kwargs": {"enable_thinking": false}, "extra_body": null, "max_tokens": 2048, "min_p": 0.0, "reasoning_effort": null, "repetition_penalty": 1.
- toolkv_oracle_s1_cap200000_r1: {"aggregate": {"error_rate": 0.0, "score": 0.93, "stop_rate": 0.995, "truncated_rate": 0.005}, "base_url": "http://127.0.0.1:30000/v1", "gen": {"chat_template_kwargs": {"enable_thinking": false}, "extra_body": null, "max_tokens": 2048, "min_p": 0.0, "reasoning_effort": null, "repetition_penalty": 1.
