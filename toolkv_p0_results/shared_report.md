# ToolKV P0 results

45 runs; server max_total_num_tokens: 200000, 422087, 422211

### all_rounds

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 75.00% ± 2.47 | 846,715 ± 83,782 | 70.08% ± 2.29 | 0.167 ± 0.014 | 0.547 ± 0.074 |
| 200000 | session_refs | 3 | 79.62% ± 0.88 | 690,414 ± 29,837 | 76.71% ± 1.73 | 0.146 ± 0.018 | 0.452 ± 0.080 |
| 200000 | toolkv:constant | 3 | 80.28% ± 1.98 | 667,979 ± 67,089 | 78.11% ± 3.77 | 0.137 ± 0.023 | 0.423 ± 0.121 |
| 200000 | toolkv:oracle | 3 | 81.61% ± 0.25 | 622,868 ± 8,437 | 79.32% ± 3.12 | 0.130 ± 0.010 | 0.397 ± 0.059 |
| 200000 | toolkv:oracle+maxagg | 3 | 81.67% ± 0.13 | 620,876 ± 4,243 | 79.92% ± 5.67 | 0.133 ± 0.010 | 0.404 ± 0.031 |
| 200000 | toolkv:oracle~remaining | 3 | 82.33% ± 0.78 | 598,462 ± 26,307 | 83.33% ± 3.12 | 0.126 ± 0.007 | 0.406 ± 0.057 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 82.24% ± 0.26 | 601,754 ± 8,797 | 82.93% ± 3.46 | 0.131 ± 0.014 | 0.424 ± 0.066 |
| 200000 | toolkv:predicted~remaining | 3 | 79.93% ± 2.39 | 679,972 ± 81,031 | 75.70% ± 2.29 | 0.140 ± 0.022 | 0.425 ± 0.070 |
| 200000 | toolkv:prior_p90 | 3 | 80.96% ± 1.55 | 645,063 ± 52,360 | 79.32% ± 5.26 | 0.160 ± 0.129 | 0.486 ± 0.335 |
| full | lru | 3 | 84.25% ± 0.20 | 533,416 ± 6,782 | 91.77% ± 3.12 | 0.117 ± 0.008 | 0.392 ± 0.019 |
| full | session_refs | 3 | 84.87% ± 0.00 | 512,397 ± 0 | 94.18% ± 2.29 | 0.113 ± 0.008 | 0.400 ± 0.023 |
| full | toolkv:constant | 3 | 84.87% ± 0.00 | 512,397 ± 0 | 94.18% ± 2.29 | 0.113 ± 0.005 | 0.391 ± 0.030 |
| full | toolkv:oracle | 3 | 84.87% ± 0.00 | 512,397 ± 0 | 94.18% ± 2.29 | 0.113 ± 0.008 | 0.390 ± 0.040 |
| full | toolkv:oracle~remaining | 3 | 84.87% ± 0.00 | 512,397 ± 0 | 94.18% ± 2.29 | 0.113 ± 0.004 | 0.392 ± 0.014 |
| full | toolkv:predicted~remaining | 3 | 84.87% ± 0.00 | 512,397 ± 0 | 94.18% ± 2.29 | 0.113 ± 0.005 | 0.394 ± 0.018 |

### all_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 78.46% ± 3.01 | 600,163 ± 83,782 | 69.47% ± 1.90 | 0.154 ± 0.017 | 0.563 ± 0.076 |
| 200000 | session_refs | 3 | 84.07% ± 1.07 | 443,862 ± 29,837 | 77.86% ± 1.90 | 0.124 ± 0.014 | 0.432 ± 0.024 |
| 200000 | toolkv:constant | 3 | 84.87% ± 2.41 | 421,427 ± 67,089 | 79.64% ± 2.19 | 0.117 ± 0.031 | 0.413 ± 0.110 |
| 200000 | toolkv:oracle | 3 | 86.58% ± 0.52 | 373,778 ± 14,605 | 81.17% ± 2.19 | 0.107 ± 0.011 | 0.379 ± 0.058 |
| 200000 | toolkv:oracle+maxagg | 3 | 86.65% ± 0.29 | 371,786 ± 8,054 | 81.93% ± 4.77 | 0.109 ± 0.007 | 0.374 ± 0.036 |
| 200000 | toolkv:oracle~remaining | 3 | 87.46% ± 0.87 | 349,372 ± 24,124 | 86.26% ± 1.90 | 0.104 ± 0.009 | 0.359 ± 0.119 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 87.34% ± 0.25 | 352,664 ± 7,091 | 85.75% ± 2.90 | 0.105 ± 0.005 | 0.375 ± 0.028 |
| 200000 | toolkv:predicted~remaining | 3 | 84.61% ± 2.77 | 428,869 ± 77,248 | 76.84% ± 1.09 | 0.120 ± 0.025 | 0.412 ± 0.048 |
| 200000 | toolkv:prior_p90 | 3 | 85.83% ± 2.15 | 394,844 ± 59,970 | 81.42% ± 6.10 | 0.136 ± 0.129 | 0.461 ± 0.363 |
| full | lru | 3 | 89.70% ± 0.24 | 286,864 ± 6,782 | 96.95% ± 1.90 | 0.091 ± 0.011 | 0.227 ± 0.038 |
| full | session_refs | 3 | 90.46% ± 0.00 | 265,845 ± 0 | 100.00% ± 0.00 | 0.085 ± 0.008 | 0.214 ± 0.011 |
| full | toolkv:constant | 3 | 90.46% ± 0.00 | 265,845 ± 0 | 100.00% ± 0.00 | 0.084 ± 0.006 | 0.214 ± 0.018 |
| full | toolkv:oracle | 3 | 90.46% ± 0.00 | 265,845 ± 0 | 100.00% ± 0.00 | 0.085 ± 0.006 | 0.223 ± 0.031 |
| full | toolkv:oracle~remaining | 3 | 90.46% ± 0.00 | 265,845 ± 0 | 100.00% ± 0.00 | 0.086 ± 0.005 | 0.222 ± 0.032 |
| full | toolkv:predicted~remaining | 3 | 90.46% ± 0.00 | 265,845 ± 0 | 100.00% ± 0.00 | 0.086 ± 0.003 | 0.220 ± 0.024 |

### long_tool_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 64.58% ± 5.65 | 525,479 ± 83,782 | 42.86% ± 3.55 | 0.234 ± 0.029 | 0.669 ± 0.122 |
| 200000 | session_refs | 3 | 75.12% ± 2.01 | 369,178 ± 29,837 | 58.57% ± 3.55 | 0.177 ± 0.020 | 0.514 ± 0.094 |
| 200000 | toolkv:constant | 3 | 77.21% ± 2.04 | 338,167 ± 30,229 | 62.86% ± 0.00 | 0.159 ± 0.023 | 0.447 ± 0.084 |
| 200000 | toolkv:oracle | 3 | 79.91% ± 1.04 | 298,022 ± 15,495 | 65.24% ± 2.05 | 0.143 ± 0.007 | 0.398 ± 0.053 |
| 200000 | toolkv:oracle+maxagg | 3 | 80.05% ± 0.48 | 296,030 ± 7,078 | 66.67% ± 7.39 | 0.140 ± 0.004 | 0.408 ± 0.099 |
| 200000 | toolkv:oracle~remaining | 3 | 81.49% ± 1.63 | 274,688 ± 24,124 | 74.29% ± 3.55 | 0.136 ± 0.024 | 0.426 ± 0.121 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 81.59% ± 1.21 | 273,210 ± 17,943 | 74.29% ± 3.55 | 0.134 ± 0.007 | 0.402 ± 0.055 |
| 200000 | toolkv:predicted~remaining | 3 | 77.18% ± 3.95 | 338,543 ± 58,574 | 59.52% ± 5.42 | 0.162 ± 0.037 | 0.473 ± 0.207 |
| 200000 | toolkv:prior_p90 | 3 | 78.56% ± 3.45 | 318,123 ± 51,257 | 65.71% ± 9.39 | 0.184 ± 0.181 | 0.539 ± 0.557 |
| full | lru | 3 | 85.70% ± 0.46 | 212,180 ± 6,782 | 94.29% ± 3.55 | 0.110 ± 0.006 | 0.390 ± 0.018 |
| full | session_refs | 3 | 87.12% ± 0.00 | 191,161 ± 0 | 100.00% ± 0.00 | 0.102 ± 0.005 | 0.238 ± 0.010 |
| full | toolkv:constant | 3 | 87.12% ± 0.00 | 191,161 ± 0 | 100.00% ± 0.00 | 0.101 ± 0.002 | 0.238 ± 0.015 |
| full | toolkv:oracle | 3 | 87.12% ± 0.00 | 191,161 ± 0 | 100.00% ± 0.00 | 0.101 ± 0.004 | 0.240 ± 0.005 |
| full | toolkv:oracle~remaining | 3 | 87.12% ± 0.00 | 191,161 ± 0 | 100.00% ± 0.00 | 0.101 ± 0.007 | 0.259 ± 0.079 |
| full | toolkv:predicted~remaining | 3 | 87.12% ± 0.00 | 191,161 ± 0 | 100.00% ± 0.00 | 0.101 ± 0.005 | 0.251 ± 0.041 |

### paired vs session_refs (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | -35.2% | [-48.5%, -24.3%] | 0/3 | +0.131 |
| 200000 | toolkv:constant | 3 | 5.1% | [-0.8%, 10.7%] | 2/3 | -0.019 |
| 200000 | toolkv:oracle | 3 | 15.8% | [9.2%, 22.6%] | 3/3 | -0.053 |
| 200000 | toolkv:oracle+maxagg | 3 | 16.2% | [9.6%, 22.5%] | 3/3 | -0.058 |
| 200000 | toolkv:oracle~remaining | 3 | 21.3% | [14.2%, 28.2%] | 3/3 | -0.073 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 20.5% | [13.1%, 27.9%] | 3/3 | -0.056 |
| 200000 | toolkv:predicted~remaining | 3 | 3.4% | [-7.8%, 13.4%] | 2/3 | -0.020 |
| 200000 | toolkv:prior_p90 | 3 | 11.0% | [4.5%, 17.5%] | 3/3 | +0.029 |
| full | lru | 3 | -7.9% | [-14.8%, -3.0%] | 0/3 | +0.013 |
| full | toolkv:constant | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | -0.000 |
| full | toolkv:oracle | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.009 |
| full | toolkv:oracle~remaining | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.008 |
| full | toolkv:predicted~remaining | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.005 |

### paired vs session_refs (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | -42.3% | [-59.0%, -28.3%] | 0/3 | +0.155 |
| 200000 | toolkv:constant | 3 | 8.4% | [2.5%, 14.5%] | 3/3 | -0.067 |
| 200000 | toolkv:oracle | 3 | 19.3% | [11.0%, 28.1%] | 3/3 | -0.115 |
| 200000 | toolkv:oracle+maxagg | 3 | 19.8% | [11.8%, 28.1%] | 3/3 | -0.105 |
| 200000 | toolkv:oracle~remaining | 3 | 25.6% | [16.8%, 34.8%] | 3/3 | -0.088 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 26.0% | [17.2%, 34.9%] | 3/3 | -0.111 |
| 200000 | toolkv:predicted~remaining | 3 | 8.3% | [-4.9%, 21.1%] | 2/3 | -0.040 |
| 200000 | toolkv:prior_p90 | 3 | 13.8% | [6.1%, 21.9%] | 3/3 | +0.025 |
| full | lru | 3 | -11.0% | [-21.3%, -4.0%] | 0/3 | +0.151 |
| full | toolkv:constant | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | -0.000 |
| full | toolkv:oracle | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.002 |
| full | toolkv:oracle~remaining | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.021 |
| full | toolkv:predicted~remaining | 3 | 0.0% | [0.0%, 0.0%] | 0/3 | +0.013 |

### paired vs lru (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 26.0% | [19.1%, 32.6%] | 3/3 | -0.131 |
| 200000 | toolkv:constant | 3 | 29.8% | [22.1%, 36.5%] | 3/3 | -0.149 |
| 200000 | toolkv:oracle | 3 | 37.7% | [30.2%, 43.6%] | 3/3 | -0.184 |
| 200000 | toolkv:oracle+maxagg | 3 | 38.1% | [31.4%, 44.3%] | 3/3 | -0.188 |
| 200000 | toolkv:oracle~remaining | 3 | 41.8% | [35.1%, 48.0%] | 3/3 | -0.204 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 41.2% | [34.5%, 47.0%] | 3/3 | -0.187 |
| 200000 | toolkv:predicted~remaining | 3 | 28.5% | [16.9%, 38.0%] | 3/3 | -0.150 |
| 200000 | toolkv:prior_p90 | 3 | 34.2% | [27.7%, 40.5%] | 3/3 | -0.102 |
| full | session_refs | 3 | 7.3% | [2.7%, 13.2%] | 3/3 | -0.013 |
| full | toolkv:constant | 3 | 7.3% | [2.8%, 12.7%] | 3/3 | -0.013 |
| full | toolkv:oracle | 3 | 7.3% | [2.8%, 13.0%] | 3/3 | -0.004 |
| full | toolkv:oracle~remaining | 3 | 7.3% | [2.7%, 12.9%] | 3/3 | -0.005 |
| full | toolkv:predicted~remaining | 3 | 7.3% | [2.8%, 12.9%] | 3/3 | -0.007 |

### paired vs lru (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 29.7% | [22.1%, 37.1%] | 3/3 | -0.155 |
| 200000 | toolkv:constant | 3 | 35.6% | [28.0%, 42.7%] | 3/3 | -0.222 |
| 200000 | toolkv:oracle | 3 | 43.3% | [35.2%, 51.1%] | 3/3 | -0.270 |
| 200000 | toolkv:oracle+maxagg | 3 | 43.7% | [35.5%, 51.0%] | 3/3 | -0.260 |
| 200000 | toolkv:oracle~remaining | 3 | 47.7% | [39.2%, 55.5%] | 3/3 | -0.243 |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 48.0% | [39.6%, 55.6%] | 3/3 | -0.267 |
| 200000 | toolkv:predicted~remaining | 3 | 35.6% | [23.0%, 46.4%] | 3/3 | -0.195 |
| 200000 | toolkv:prior_p90 | 3 | 39.5% | [32.0%, 46.6%] | 3/3 | -0.130 |
| full | session_refs | 3 | 9.9% | [3.8%, 17.3%] | 3/3 | -0.151 |
| full | toolkv:constant | 3 | 9.9% | [3.7%, 17.5%] | 3/3 | -0.152 |
| full | toolkv:oracle | 3 | 9.9% | [3.8%, 16.9%] | 3/3 | -0.150 |
| full | toolkv:oracle~remaining | 3 | 9.9% | [3.8%, 17.5%] | 3/3 | -0.130 |
| full | toolkv:predicted~remaining | 3 | 9.9% | [3.7%, 17.3%] | 3/3 | -0.139 |

### hint quality (toolkv arms, all resumes)

| cap | arm | seed | hinted | mean abs log error | within 2x |
|---|---|---:|---:|---:|---:|
| 200000 | toolkv:constant | 1 | 131 | 2.18 | 14% |
| 200000 | toolkv:constant | 2 | 131 | 2.18 | 14% |
| 200000 | toolkv:constant | 3 | 131 | 2.18 | 14% |
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle+maxagg | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle+maxagg | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle+maxagg | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining+maxagg | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining+maxagg | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining+maxagg | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:predicted~remaining | 1 | 131 | 1.60 | 27% |
| 200000 | toolkv:predicted~remaining | 2 | 131 | 1.64 | 26% |
| 200000 | toolkv:predicted~remaining | 3 | 131 | 1.63 | 26% |
| 200000 | toolkv:prior_p90 | 1 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90 | 2 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90 | 3 | 131 | 1.68 | 34% |
| full | toolkv:constant | 1 | 131 | 2.18 | 14% |
| full | toolkv:constant | 2 | 131 | 2.18 | 14% |
| full | toolkv:constant | 3 | 131 | 2.18 | 14% |
| full | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| full | toolkv:oracle | 2 | 131 | 0.00 | 100% |
| full | toolkv:oracle | 3 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 1 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 2 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 3 | 131 | 0.00 | 100% |
| full | toolkv:predicted~remaining | 1 | 131 | 1.60 | 27% |
| full | toolkv:predicted~remaining | 2 | 131 | 1.64 | 26% |
| full | toolkv:predicted~remaining | 3 | 131 | 1.63 | 26% |

### output agreement (fraction of rounds with identical output hash)

| run A | run B | agreement |
|---|---|---:|
| lru_s1 | session_refs_s1 | 69.9% |
| lru_s1 | toolkv_constant_s1 | 71.7% |
| lru_s1 | toolkv_oracle_remaining_s1 | 71.1% |
| lru_s1 | toolkv_oracle_s1 | 68.7% |
| lru_s1 | toolkv_predicted_remaining_s1 | 72.3% |
| lru_s1_cap200000 | session_refs_s1_cap200000 | 70.5% |
| lru_s1_cap200000 | toolkv_constant_s1_cap200000 | 71.7% |
| lru_s1_cap200000 | toolkv_oracle_remaining_s1_cap200000 | 62.0% |
| lru_s1_cap200000 | toolkv_oracle_s1_cap200000 | 75.3% |
| lru_s1_cap200000 | toolkv_predicted_remaining_s1_cap200000 | 66.9% |
| lru_s1_cap200000 | toolkv_prior_p90_s1_cap200000 | 69.3% |
| lru_s1_cap200000 | toolkv_oracle_remaining_s1_cap200000 | 62.0% |
| lru_s1_cap200000 | toolkv_oracle_s1_cap200000 | 66.3% |
| lru_s2 | session_refs_s2 | 70.5% |
| lru_s2 | toolkv_constant_s2 | 75.3% |
| lru_s2 | toolkv_oracle_remaining_s2 | 71.7% |
| lru_s2 | toolkv_oracle_s2 | 75.9% |
| lru_s2 | toolkv_predicted_remaining_s2 | 71.7% |
| lru_s2_cap200000 | session_refs_s2_cap200000 | 67.5% |
| lru_s2_cap200000 | toolkv_constant_s2_cap200000 | 62.7% |
| lru_s2_cap200000 | toolkv_oracle_remaining_s2_cap200000 | 62.7% |
| lru_s2_cap200000 | toolkv_oracle_s2_cap200000 | 65.1% |
| lru_s2_cap200000 | toolkv_predicted_remaining_s2_cap200000 | 62.0% |
| lru_s2_cap200000 | toolkv_prior_p90_s2_cap200000 | 66.3% |
| lru_s2_cap200000 | toolkv_oracle_remaining_s2_cap200000 | 59.6% |
| lru_s2_cap200000 | toolkv_oracle_s2_cap200000 | 64.5% |
| lru_s3 | session_refs_s3 | 69.9% |
| lru_s3 | toolkv_constant_s3 | 70.5% |
| lru_s3 | toolkv_oracle_remaining_s3 | 68.7% |
| lru_s3 | toolkv_oracle_s3 | 68.7% |
| lru_s3 | toolkv_predicted_remaining_s3 | 68.7% |
| lru_s3_cap200000 | session_refs_s3_cap200000 | 68.1% |
| lru_s3_cap200000 | toolkv_constant_s3_cap200000 | 65.7% |
| lru_s3_cap200000 | toolkv_oracle_remaining_s3_cap200000 | 62.7% |
| lru_s3_cap200000 | toolkv_oracle_s3_cap200000 | 65.1% |
| lru_s3_cap200000 | toolkv_predicted_remaining_s3_cap200000 | 63.3% |
| lru_s3_cap200000 | toolkv_prior_p90_s3_cap200000 | 48.8% |
| lru_s3_cap200000 | toolkv_oracle_remaining_s3_cap200000 | 65.7% |
| lru_s3_cap200000 | toolkv_oracle_s3_cap200000 | 66.3% |
