# ToolKV P0 results

78 runs; server max_total_num_tokens: 200000, 421463, 421855, 422080, 422081, 422084, 422087, 422211

### all_rounds

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 47.42% ± 2.60 | 1,781,131 ± 87,920 | 49.60% ± 3.12 | 0.310 ± 0.091 | 0.751 ± 0.291 |
| 200000 | session_refs | 3 | 54.52% ± 1.19 | 1,540,622 ± 40,230 | 55.62% ± 2.29 | 0.281 ± 0.083 | 0.732 ± 0.433 |
| 200000 | tlru | 3 | 45.94% ± 0.73 | 1,831,368 ± 24,621 | 32.53% ± 2.59 | 0.337 ± 0.096 | 0.759 ± 0.285 |
| 200000 | toolkv:constant | 3 | 56.07% ± 6.18 | 1,487,969 ± 209,237 | 57.23% ± 7.48 | 0.276 ± 0.102 | 0.694 ± 0.284 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 55.82% ± 3.23 | 1,496,645 ± 109,459 | 56.63% ± 2.59 | 0.279 ± 0.092 | 0.701 ± 0.302 |
| 200000 | toolkv:lgbm_p90 | 3 | 56.85% ± 6.05 | 1,461,852 ± 204,937 | 58.03% ± 8.24 | 0.273 ± 0.127 | 0.722 ± 0.315 |
| 200000 | toolkv:noisy | 3 | 58.00% ± 2.64 | 1,422,766 ± 89,508 | 60.44% ± 3.12 | 0.275 ± 0.088 | 0.802 ± 0.480 |
| 200000 | toolkv:oracle | 3 | 59.66% ± 3.17 | 1,366,404 ± 107,226 | 61.45% ± 4.49 | 0.264 ± 0.110 | 0.725 ± 0.576 |
| 200000 | toolkv:oracle~remaining | 3 | 60.50% ± 3.77 | 1,337,932 ± 127,839 | 62.25% ± 4.57 | 0.246 ± 0.094 | 0.654 ± 0.318 |
| 200000 | toolkv:predicted | 3 | 54.29% ± 4.05 | 1,548,481 ± 137,212 | 56.22% ± 4.32 | 0.293 ± 0.070 | 0.756 ± 0.324 |
| 200000 | toolkv:predicted~remaining | 3 | 55.75% ± 3.16 | 1,498,836 ± 106,979 | 56.02% ± 5.99 | 0.272 ± 0.108 | 0.757 ± 0.375 |
| 200000 | toolkv:prior_p90 | 3 | 57.57% ± 2.92 | 1,437,182 ± 98,977 | 58.84% ± 3.77 | 0.270 ± 0.092 | 0.687 ± 0.327 |
| 200000 | toolkv:prior_p90~remaining | 3 | 54.67% ± 3.95 | 1,535,612 ± 133,888 | 53.82% ± 5.67 | 0.288 ± 0.088 | 0.766 ± 0.257 |
| full | lru | 3 | 64.88% ± 4.17 | 1,189,673 ± 141,396 | 68.67% ± 5.18 | 0.213 ± 0.023 | 0.599 ± 0.091 |
| full | session_refs | 3 | 71.03% ± 2.94 | 981,368 ± 99,551 | 75.70% ± 3.77 | 0.194 ± 0.015 | 0.585 ± 0.017 |
| full | tlru | 3 | 63.48% ± 1.12 | 1,237,121 ± 37,885 | 50.00% ± 2.99 | 0.240 ± 0.024 | 0.566 ± 0.128 |
| full | toolkv:constant | 3 | 72.71% ± 1.31 | 924,504 ± 44,261 | 77.31% ± 0.86 | 0.179 ± 0.024 | 0.566 ± 0.097 |
| full | toolkv:lgbm_p50~survival | 3 | 73.52% ± 1.37 | 896,902 ± 46,454 | 78.11% ± 2.29 | 0.173 ± 0.004 | 0.556 ± 0.105 |
| full | toolkv:lgbm_p90 | 3 | 73.63% ± 0.63 | 893,421 ± 21,252 | 78.71% ± 0.86 | 0.176 ± 0.005 | 0.544 ± 0.085 |
| full | toolkv:noisy | 3 | 73.53% ± 0.86 | 896,660 ± 29,025 | 78.31% ± 0.00 | 0.172 ± 0.021 | 0.542 ± 0.079 |
| full | toolkv:oracle | 3 | 73.93% ± 0.49 | 883,218 ± 16,535 | 78.92% ± 1.50 | 0.173 ± 0.015 | 0.544 ± 0.092 |
| full | toolkv:oracle~remaining | 3 | 73.91% ± 0.52 | 883,681 ± 17,497 | 78.92% ± 1.50 | 0.172 ± 0.015 | 0.551 ± 0.080 |
| full | toolkv:predicted | 3 | 71.82% ± 2.80 | 954,578 ± 94,832 | 76.31% ± 3.12 | 0.180 ± 0.029 | 0.576 ± 0.051 |
| full | toolkv:predicted~remaining | 3 | 73.23% ± 2.24 | 906,803 ± 75,769 | 77.91% ± 2.29 | 0.172 ± 0.012 | 0.534 ± 0.089 |
| full | toolkv:prior_p90 | 3 | 73.61% ± 0.54 | 893,914 ± 18,445 | 78.71% ± 0.86 | 0.178 ± 0.012 | 0.572 ± 0.081 |
| full | toolkv:prior_p90~remaining | 3 | 73.51% ± 2.36 | 897,281 ± 80,113 | 78.51% ± 3.12 | 0.175 ± 0.015 | 0.548 ± 0.114 |

### all_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 54.26% ± 3.16 | 1,274,262 ± 87,920 | 56.74% ± 3.95 | 0.279 ± 0.084 | 0.714 ± 0.140 |
| 200000 | session_refs | 3 | 62.89% ± 1.44 | 1,033,753 ± 40,230 | 64.38% ± 2.90 | 0.241 ± 0.066 | 0.666 ± 0.250 |
| 200000 | tlru | 3 | 52.46% ± 0.88 | 1,324,499 ± 24,621 | 35.11% ± 3.28 | 0.311 ± 0.078 | 0.710 ± 0.344 |
| 200000 | toolkv:constant | 3 | 64.78% ± 7.51 | 981,100 ± 209,237 | 66.41% ± 9.48 | 0.233 ± 0.098 | 0.622 ± 0.171 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 64.47% ± 3.93 | 989,776 ± 109,459 | 65.65% ± 3.28 | 0.236 ± 0.075 | 0.618 ± 0.085 |
| 200000 | toolkv:lgbm_p90 | 3 | 65.72% ± 7.36 | 954,983 ± 204,937 | 67.43% ± 10.44 | 0.228 ± 0.119 | 0.636 ± 0.297 |
| 200000 | toolkv:noisy | 3 | 67.12% ± 3.21 | 915,897 ± 89,508 | 70.48% ± 3.95 | 0.227 ± 0.074 | 0.710 ± 0.290 |
| 200000 | toolkv:oracle | 3 | 69.15% ± 3.85 | 859,535 ± 107,226 | 71.76% ± 5.69 | 0.210 ± 0.071 | 0.562 ± 0.128 |
| 200000 | toolkv:oracle~remaining | 3 | 70.17% ± 4.59 | 831,063 ± 127,839 | 72.77% ± 5.79 | 0.199 ± 0.089 | 0.552 ± 0.104 |
| 200000 | toolkv:predicted | 3 | 62.61% ± 4.93 | 1,041,612 ± 137,212 | 65.14% ± 5.47 | 0.253 ± 0.058 | 0.666 ± 0.101 |
| 200000 | toolkv:predicted~remaining | 3 | 64.39% ± 3.84 | 991,967 ± 106,979 | 64.89% ± 7.59 | 0.230 ± 0.098 | 0.660 ± 0.326 |
| 200000 | toolkv:prior_p90 | 3 | 66.61% ± 3.55 | 930,313 ± 98,977 | 68.45% ± 4.77 | 0.223 ± 0.072 | 0.588 ± 0.113 |
| 200000 | toolkv:prior_p90~remaining | 3 | 63.07% ± 4.81 | 1,028,743 ± 133,888 | 62.09% ± 7.18 | 0.246 ± 0.081 | 0.694 ± 0.154 |
| full | lru | 3 | 75.49% ± 5.08 | 682,804 ± 141,396 | 80.92% ± 6.57 | 0.158 ± 0.009 | 0.494 ± 0.037 |
| full | session_refs | 3 | 82.97% ± 3.57 | 474,499 ± 99,551 | 89.82% ± 4.77 | 0.129 ± 0.023 | 0.458 ± 0.058 |
| full | tlru | 3 | 73.79% ± 1.36 | 730,252 ± 37,885 | 57.25% ± 3.79 | 0.188 ± 0.003 | 0.444 ± 0.013 |
| full | toolkv:constant | 3 | 85.01% ± 1.59 | 417,635 ± 44,261 | 91.86% ± 1.09 | 0.113 ± 0.009 | 0.440 ± 0.012 |
| full | toolkv:lgbm_p50~survival | 3 | 86.00% ± 1.67 | 390,033 ± 46,454 | 92.88% ± 2.90 | 0.106 ± 0.017 | 0.440 ± 0.009 |
| full | toolkv:lgbm_p90 | 3 | 86.12% ± 0.76 | 386,552 ± 21,252 | 93.64% ± 1.09 | 0.109 ± 0.015 | 0.443 ± 0.018 |
| full | toolkv:noisy | 3 | 86.01% ± 1.04 | 389,791 ± 29,025 | 93.13% ± 0.00 | 0.106 ± 0.006 | 0.437 ± 0.040 |
| full | toolkv:oracle | 3 | 86.49% ± 0.59 | 376,349 ± 16,535 | 93.89% ± 1.90 | 0.106 ± 0.007 | 0.426 ± 0.030 |
| full | toolkv:oracle~remaining | 3 | 86.47% ± 0.63 | 376,812 ± 17,497 | 93.89% ± 1.90 | 0.105 ± 0.011 | 0.430 ± 0.039 |
| full | toolkv:predicted | 3 | 83.93% ± 3.40 | 447,709 ± 94,832 | 90.59% ± 3.95 | 0.117 ± 0.018 | 0.453 ± 0.062 |
| full | toolkv:predicted~remaining | 3 | 85.64% ± 2.72 | 399,934 ± 75,769 | 92.62% ± 2.90 | 0.106 ± 0.009 | 0.425 ± 0.015 |
| full | toolkv:prior_p90 | 3 | 86.11% ± 0.66 | 387,045 ± 18,445 | 93.64% ± 1.09 | 0.110 ± 0.014 | 0.449 ± 0.021 |
| full | toolkv:prior_p90~remaining | 3 | 85.99% ± 2.88 | 390,412 ± 80,113 | 93.38% ± 3.95 | 0.107 ± 0.015 | 0.433 ± 0.025 |

### long_tool_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | 21.03% ± 3.73 | 1,171,693 ± 55,278 | 22.86% ± 3.55 | 0.416 ± 0.035 | 0.747 ± 0.093 |
| 200000 | session_refs | 3 | 37.24% ± 0.69 | 931,185 ± 10,290 | 37.14% ± 3.55 | 0.337 ± 0.022 | 0.677 ± 0.039 |
| 200000 | tlru | 3 | 26.13% ± 1.17 | 1,096,078 ± 17,364 | 6.67% ± 4.10 | 0.417 ± 0.052 | 0.701 ± 0.268 |
| 200000 | toolkv:constant | 3 | 42.27% ± 10.59 | 856,635 ± 157,111 | 42.86% ± 14.20 | 0.319 ± 0.033 | 0.675 ± 0.024 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 41.75% ± 5.92 | 864,223 ± 87,913 | 40.95% ± 5.42 | 0.316 ± 0.022 | 0.639 ± 0.043 |
| 200000 | toolkv:lgbm_p90 | 3 | 42.72% ± 8.25 | 849,938 ± 122,462 | 43.33% ± 10.25 | 0.316 ± 0.050 | 0.689 ± 0.163 |
| 200000 | toolkv:noisy | 3 | 46.44% ± 4.40 | 794,635 ± 65,270 | 49.52% ± 4.10 | 0.304 ± 0.021 | 0.676 ± 0.152 |
| 200000 | toolkv:oracle | 3 | 48.80% ± 2.68 | 759,648 ± 39,823 | 50.95% ± 5.42 | 0.285 ± 0.013 | 0.581 ± 0.054 |
| 200000 | toolkv:oracle~remaining | 3 | 50.64% ± 3.63 | 732,433 ± 53,900 | 52.38% ± 5.42 | 0.271 ± 0.023 | 0.610 ± 0.090 |
| 200000 | toolkv:predicted | 3 | 38.80% ± 7.06 | 908,078 ± 104,721 | 40.48% ± 7.39 | 0.345 ± 0.028 | 0.687 ± 0.072 |
| 200000 | toolkv:predicted~remaining | 3 | 41.98% ± 3.70 | 860,835 ± 54,925 | 41.90% ± 7.39 | 0.314 ± 0.047 | 0.705 ± 0.115 |
| 200000 | toolkv:prior_p90 | 3 | 45.17% ± 6.05 | 813,496 ± 89,795 | 46.19% ± 8.93 | 0.303 ± 0.012 | 0.631 ± 0.102 |
| 200000 | toolkv:prior_p90~remaining | 3 | 42.06% ± 7.95 | 859,740 ± 117,930 | 38.57% ± 14.20 | 0.327 ± 0.023 | 0.700 ± 0.036 |
| full | lru | 3 | 59.02% ± 9.53 | 608,120 ± 141,396 | 64.29% ± 12.29 | 0.229 ± 0.023 | 0.527 ± 0.008 |
| full | session_refs | 3 | 73.05% ± 6.71 | 399,815 ± 99,551 | 80.95% ± 8.93 | 0.167 ± 0.025 | 0.500 ± 0.104 |
| full | tlru | 3 | 56.16% ± 2.09 | 650,463 ± 30,995 | 20.95% ± 5.42 | 0.281 ± 0.020 | 0.458 ± 0.015 |
| full | toolkv:constant | 3 | 77.00% ± 3.47 | 341,264 ± 51,519 | 85.24% ± 4.10 | 0.147 ± 0.019 | 0.457 ± 0.015 |
| full | toolkv:lgbm_p50~survival | 3 | 78.86% ± 2.68 | 313,620 ± 39,820 | 87.62% ± 2.05 | 0.134 ± 0.012 | 0.452 ± 0.029 |
| full | toolkv:lgbm_p90 | 3 | 79.17% ± 1.43 | 309,109 ± 21,286 | 89.05% ± 2.05 | 0.135 ± 0.012 | 0.457 ± 0.025 |
| full | toolkv:noisy | 3 | 79.07% ± 1.05 | 310,598 ± 15,548 | 88.10% ± 2.05 | 0.134 ± 0.008 | 0.453 ± 0.040 |
| full | toolkv:oracle | 3 | 79.97% ± 0.79 | 297,248 ± 11,729 | 89.05% ± 4.10 | 0.133 ± 0.013 | 0.445 ± 0.033 |
| full | toolkv:oracle~remaining | 3 | 79.94% ± 0.82 | 297,711 ± 12,168 | 89.05% ± 2.05 | 0.131 ± 0.005 | 0.442 ± 0.036 |
| full | toolkv:predicted | 3 | 76.14% ± 4.93 | 354,033 ± 73,169 | 85.24% ± 5.42 | 0.150 ± 0.025 | 0.487 ± 0.032 |
| full | toolkv:predicted~remaining | 3 | 78.52% ± 4.04 | 318,707 ± 59,913 | 87.14% ± 3.55 | 0.135 ± 0.014 | 0.440 ± 0.008 |
| full | toolkv:prior_p90 | 3 | 79.09% ± 0.67 | 310,236 ± 9,990 | 88.57% ± 0.00 | 0.137 ± 0.003 | 0.465 ± 0.030 |
| full | toolkv:prior_p90~remaining | 3 | 79.02% ± 4.14 | 311,311 ± 61,458 | 88.10% ± 5.42 | 0.136 ± 0.023 | 0.456 ± 0.026 |

### paired vs session_refs (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | -23.3% | [-32.1%, -15.5%] | 0/3 | +0.047 |
| 200000 | tlru | 3 | -28.1% | [-40.4%, -17.1%] | 0/3 | +0.044 |
| 200000 | toolkv:constant | 3 | 5.1% | [0.7%, 9.5%] | 2/3 | -0.045 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 4.3% | [-3.7%, 12.0%] | 3/3 | -0.048 |
| 200000 | toolkv:lgbm_p90 | 3 | 7.6% | [-0.1%, 14.4%] | 3/3 | -0.030 |
| 200000 | toolkv:noisy | 3 | 11.4% | [5.0%, 17.9%] | 3/3 | +0.043 |
| 200000 | toolkv:oracle | 3 | 16.9% | [11.5%, 22.0%] | 3/3 | -0.104 |
| 200000 | toolkv:oracle~remaining | 3 | 19.6% | [14.0%, 25.3%] | 3/3 | -0.115 |
| 200000 | toolkv:predicted | 3 | -0.8% | [-11.4%, 8.7%] | 2/3 | -0.001 |
| 200000 | toolkv:predicted~remaining | 3 | 4.0% | [-4.5%, 12.3%] | 3/3 | -0.007 |
| 200000 | toolkv:prior_p90 | 3 | 10.0% | [3.9%, 15.8%] | 3/3 | -0.078 |
| 200000 | toolkv:prior_p90~remaining | 3 | 0.5% | [-10.2%, 10.4%] | 2/3 | +0.028 |
| full | lru | 3 | -43.9% | [-63.0%, -29.1%] | 0/3 | +0.037 |
| full | tlru | 3 | -53.9% | [-74.8%, -34.2%] | 0/3 | -0.014 |
| full | toolkv:constant | 3 | 12.0% | [5.5%, 19.0%] | 3/3 | -0.018 |
| full | toolkv:lgbm_p50~survival | 3 | 17.8% | [6.3%, 28.3%] | 3/3 | -0.018 |
| full | toolkv:lgbm_p90 | 3 | 18.5% | [7.4%, 29.0%] | 3/3 | -0.014 |
| full | toolkv:noisy | 3 | 17.9% | [5.6%, 28.7%] | 3/3 | -0.021 |
| full | toolkv:oracle | 3 | 20.7% | [10.5%, 30.2%] | 3/3 | -0.032 |
| full | toolkv:oracle~remaining | 3 | 20.6% | [9.9%, 30.2%] | 3/3 | -0.027 |
| full | toolkv:predicted | 3 | 5.6% | [-6.9%, 16.4%] | 3/3 | -0.005 |
| full | toolkv:predicted~remaining | 3 | 15.7% | [1.7%, 27.7%] | 2/3 | -0.033 |
| full | toolkv:prior_p90 | 3 | 18.4% | [10.0%, 26.7%] | 3/3 | -0.008 |
| full | toolkv:prior_p90~remaining | 3 | 17.7% | [4.3%, 29.6%] | 3/3 | -0.025 |

### paired vs session_refs (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | lru | 3 | -25.8% | [-35.7%, -16.8%] | 0/3 | +0.071 |
| 200000 | tlru | 3 | -17.7% | [-26.2%, -9.5%] | 0/3 | +0.025 |
| 200000 | toolkv:constant | 3 | 8.0% | [3.5%, 12.6%] | 2/3 | -0.001 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 7.2% | [-1.4%, 16.2%] | 3/3 | -0.037 |
| 200000 | toolkv:lgbm_p90 | 3 | 8.7% | [0.4%, 16.0%] | 3/3 | +0.012 |
| 200000 | toolkv:noisy | 3 | 14.7% | [8.3%, 21.1%] | 3/3 | -0.000 |
| 200000 | toolkv:oracle | 3 | 18.4% | [12.0%, 24.8%] | 3/3 | -0.096 |
| 200000 | toolkv:oracle~remaining | 3 | 21.3% | [14.9%, 27.8%] | 3/3 | -0.067 |
| 200000 | toolkv:predicted | 3 | 2.5% | [-8.7%, 11.6%] | 2/3 | +0.010 |
| 200000 | toolkv:predicted~remaining | 3 | 7.6% | [-1.9%, 17.5%] | 3/3 | +0.028 |
| 200000 | toolkv:prior_p90 | 3 | 12.6% | [6.1%, 19.1%] | 3/3 | -0.046 |
| 200000 | toolkv:prior_p90~remaining | 3 | 7.7% | [-3.2%, 17.9%] | 3/3 | +0.023 |
| full | lru | 3 | -52.1% | [-75.5%, -34.8%] | 0/3 | +0.027 |
| full | tlru | 3 | -62.7% | [-90.0%, -40.4%] | 0/3 | -0.041 |
| full | toolkv:constant | 3 | 14.6% | [7.1%, 22.9%] | 3/3 | -0.042 |
| full | toolkv:lgbm_p50~survival | 3 | 21.6% | [8.1%, 34.2%] | 3/3 | -0.048 |
| full | toolkv:lgbm_p90 | 3 | 22.7% | [9.8%, 34.9%] | 3/3 | -0.043 |
| full | toolkv:noisy | 3 | 22.3% | [8.6%, 35.3%] | 3/3 | -0.047 |
| full | toolkv:oracle | 3 | 25.7% | [13.7%, 36.5%] | 3/3 | -0.055 |
| full | toolkv:oracle~remaining | 3 | 25.5% | [13.4%, 36.1%] | 3/3 | -0.058 |
| full | toolkv:predicted | 3 | 11.5% | [-1.6%, 22.6%] | 3/3 | -0.012 |
| full | toolkv:predicted~remaining | 3 | 20.3% | [4.2%, 34.1%] | 3/3 | -0.059 |
| full | toolkv:prior_p90 | 3 | 22.4% | [12.3%, 32.3%] | 3/3 | -0.035 |
| full | toolkv:prior_p90~remaining | 3 | 22.1% | [6.7%, 35.5%] | 3/3 | -0.044 |

### paired vs lru (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 18.9% | [13.3%, 24.4%] | 3/3 | -0.047 |
| 200000 | tlru | 3 | -3.9% | [-11.4%, 2.4%] | 0/3 | -0.003 |
| 200000 | toolkv:constant | 3 | 23.0% | [17.4%, 28.7%] | 3/3 | -0.092 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 22.3% | [14.8%, 29.3%] | 3/3 | -0.096 |
| 200000 | toolkv:lgbm_p90 | 3 | 25.1% | [19.1%, 30.6%] | 3/3 | -0.077 |
| 200000 | toolkv:noisy | 3 | 28.1% | [22.7%, 33.5%] | 3/3 | -0.004 |
| 200000 | toolkv:oracle | 3 | 32.5% | [26.5%, 38.0%] | 3/3 | -0.152 |
| 200000 | toolkv:oracle~remaining | 3 | 34.8% | [28.8%, 40.0%] | 3/3 | -0.162 |
| 200000 | toolkv:predicted | 3 | 18.3% | [11.9%, 23.9%] | 3/3 | -0.048 |
| 200000 | toolkv:predicted~remaining | 3 | 22.2% | [14.8%, 29.7%] | 3/3 | -0.054 |
| 200000 | toolkv:prior_p90 | 3 | 27.0% | [22.0%, 31.6%] | 3/3 | -0.126 |
| 200000 | toolkv:prior_p90~remaining | 3 | 19.3% | [10.9%, 26.8%] | 3/3 | -0.020 |
| full | session_refs | 3 | 30.5% | [22.5%, 38.4%] | 3/3 | -0.037 |
| full | tlru | 3 | -6.9% | [-18.3%, 3.5%] | 0/3 | -0.050 |
| full | toolkv:constant | 3 | 38.8% | [30.5%, 46.6%] | 3/3 | -0.055 |
| full | toolkv:lgbm_p50~survival | 3 | 42.9% | [34.6%, 50.9%] | 3/3 | -0.054 |
| full | toolkv:lgbm_p90 | 3 | 43.4% | [35.2%, 51.3%] | 3/3 | -0.051 |
| full | toolkv:noisy | 3 | 42.9% | [34.2%, 51.1%] | 3/3 | -0.058 |
| full | toolkv:oracle | 3 | 44.9% | [36.3%, 52.9%] | 3/3 | -0.069 |
| full | toolkv:oracle~remaining | 3 | 44.8% | [36.6%, 53.2%] | 3/3 | -0.064 |
| full | toolkv:predicted | 3 | 34.4% | [23.6%, 43.9%] | 3/3 | -0.042 |
| full | toolkv:predicted~remaining | 3 | 41.4% | [32.7%, 49.1%] | 3/3 | -0.070 |
| full | toolkv:prior_p90 | 3 | 43.3% | [35.1%, 51.0%] | 3/3 | -0.045 |
| full | toolkv:prior_p90~remaining | 3 | 42.8% | [34.3%, 50.8%] | 3/3 | -0.062 |

### paired vs lru (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 20.5% | [14.1%, 26.3%] | 3/3 | -0.071 |
| 200000 | tlru | 3 | 6.5% | [1.6%, 11.0%] | 3/3 | -0.046 |
| 200000 | toolkv:constant | 3 | 26.9% | [20.6%, 33.0%] | 3/3 | -0.072 |
| 200000 | toolkv:lgbm_p50~survival | 3 | 26.2% | [17.7%, 34.7%] | 3/3 | -0.108 |
| 200000 | toolkv:lgbm_p90 | 3 | 27.5% | [21.1%, 33.5%] | 3/3 | -0.059 |
| 200000 | toolkv:noisy | 3 | 32.2% | [25.8%, 38.0%] | 3/3 | -0.071 |
| 200000 | toolkv:oracle | 3 | 35.2% | [28.0%, 41.9%] | 3/3 | -0.167 |
| 200000 | toolkv:oracle~remaining | 3 | 37.5% | [31.1%, 43.7%] | 3/3 | -0.138 |
| 200000 | toolkv:predicted | 3 | 22.5% | [16.7%, 27.6%] | 3/3 | -0.061 |
| 200000 | toolkv:predicted~remaining | 3 | 26.5% | [17.7%, 35.6%] | 3/3 | -0.043 |
| 200000 | toolkv:prior_p90 | 3 | 30.6% | [24.6%, 35.9%] | 3/3 | -0.116 |
| 200000 | toolkv:prior_p90~remaining | 3 | 26.6% | [18.0%, 35.0%] | 3/3 | -0.048 |
| full | session_refs | 3 | 34.3% | [25.7%, 42.6%] | 3/3 | -0.027 |
| full | tlru | 3 | -7.0% | [-20.0%, 4.3%] | 0/3 | -0.068 |
| full | toolkv:constant | 3 | 43.9% | [34.9%, 52.4%] | 3/3 | -0.070 |
| full | toolkv:lgbm_p50~survival | 3 | 48.4% | [39.6%, 56.6%] | 3/3 | -0.075 |
| full | toolkv:lgbm_p90 | 3 | 49.2% | [41.0%, 57.3%] | 3/3 | -0.070 |
| full | toolkv:noisy | 3 | 48.9% | [40.0%, 57.6%] | 3/3 | -0.074 |
| full | toolkv:oracle | 3 | 51.1% | [42.2%, 59.6%] | 3/3 | -0.082 |
| full | toolkv:oracle~remaining | 3 | 51.0% | [42.4%, 59.1%] | 3/3 | -0.085 |
| full | toolkv:predicted | 3 | 41.8% | [30.4%, 51.9%] | 3/3 | -0.039 |
| full | toolkv:predicted~remaining | 3 | 47.6% | [38.9%, 55.3%] | 3/3 | -0.087 |
| full | toolkv:prior_p90 | 3 | 49.0% | [40.7%, 56.8%] | 3/3 | -0.062 |
| full | toolkv:prior_p90~remaining | 3 | 48.8% | [39.8%, 57.1%] | 3/3 | -0.071 |

### hint quality (toolkv arms, all resumes)

| cap | arm | seed | hinted | mean abs log error | within 2x |
|---|---|---:|---:|---:|---:|
| 200000 | toolkv:constant | 1 | 131 | 2.18 | 14% |
| 200000 | toolkv:constant | 2 | 131 | 2.18 | 14% |
| 200000 | toolkv:constant | 3 | 131 | 2.18 | 14% |
| 200000 | toolkv:lgbm_p50~survival | 1 | 131 | 1.29 | 40% |
| 200000 | toolkv:lgbm_p50~survival | 2 | 131 | 1.29 | 40% |
| 200000 | toolkv:lgbm_p50~survival | 3 | 131 | 1.29 | 40% |
| 200000 | toolkv:lgbm_p90 | 1 | 131 | 1.81 | 24% |
| 200000 | toolkv:lgbm_p90 | 2 | 131 | 1.81 | 24% |
| 200000 | toolkv:lgbm_p90 | 3 | 131 | 1.81 | 24% |
| 200000 | toolkv:noisy | 1 | 131 | 0.73 | 53% |
| 200000 | toolkv:noisy | 2 | 131 | 0.82 | 53% |
| 200000 | toolkv:noisy | 3 | 131 | 0.83 | 51% |
| 200000 | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 1 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 2 | 131 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 3 | 131 | 0.00 | 100% |
| 200000 | toolkv:predicted | 1 | 131 | 1.60 | 27% |
| 200000 | toolkv:predicted | 2 | 131 | 1.64 | 26% |
| 200000 | toolkv:predicted | 3 | 131 | 1.63 | 26% |
| 200000 | toolkv:predicted~remaining | 1 | 131 | 1.60 | 27% |
| 200000 | toolkv:predicted~remaining | 2 | 131 | 1.64 | 26% |
| 200000 | toolkv:predicted~remaining | 3 | 131 | 1.63 | 26% |
| 200000 | toolkv:prior_p90 | 1 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90 | 2 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90 | 3 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90~remaining | 1 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90~remaining | 2 | 131 | 1.68 | 34% |
| 200000 | toolkv:prior_p90~remaining | 3 | 131 | 1.68 | 34% |
| full | toolkv:constant | 1 | 131 | 2.18 | 14% |
| full | toolkv:constant | 2 | 131 | 2.18 | 14% |
| full | toolkv:constant | 3 | 131 | 2.18 | 14% |
| full | toolkv:lgbm_p50~survival | 1 | 131 | 1.29 | 40% |
| full | toolkv:lgbm_p50~survival | 2 | 131 | 1.29 | 40% |
| full | toolkv:lgbm_p50~survival | 3 | 131 | 1.29 | 40% |
| full | toolkv:lgbm_p90 | 1 | 131 | 1.81 | 24% |
| full | toolkv:lgbm_p90 | 2 | 131 | 1.81 | 24% |
| full | toolkv:lgbm_p90 | 3 | 131 | 1.81 | 24% |
| full | toolkv:noisy | 1 | 131 | 0.73 | 53% |
| full | toolkv:noisy | 2 | 131 | 0.82 | 53% |
| full | toolkv:noisy | 3 | 131 | 0.83 | 51% |
| full | toolkv:oracle | 1 | 131 | 0.00 | 100% |
| full | toolkv:oracle | 2 | 131 | 0.00 | 100% |
| full | toolkv:oracle | 3 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 1 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 2 | 131 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 3 | 131 | 0.00 | 100% |
| full | toolkv:predicted | 1 | 131 | 1.60 | 27% |
| full | toolkv:predicted | 2 | 131 | 1.64 | 26% |
| full | toolkv:predicted | 3 | 131 | 1.63 | 26% |
| full | toolkv:predicted~remaining | 1 | 131 | 1.60 | 27% |
| full | toolkv:predicted~remaining | 2 | 131 | 1.64 | 26% |
| full | toolkv:predicted~remaining | 3 | 131 | 1.63 | 26% |
| full | toolkv:prior_p90 | 1 | 131 | 1.68 | 34% |
| full | toolkv:prior_p90 | 2 | 131 | 1.68 | 34% |
| full | toolkv:prior_p90 | 3 | 131 | 1.68 | 34% |
| full | toolkv:prior_p90~remaining | 1 | 131 | 1.68 | 34% |
| full | toolkv:prior_p90~remaining | 2 | 131 | 1.68 | 34% |
| full | toolkv:prior_p90~remaining | 3 | 131 | 1.68 | 34% |

### output agreement (fraction of rounds with identical output hash)

| run A | run B | agreement |
|---|---|---:|
| lru_s1 | session_refs_s1 | 72.9% |
| lru_s1 | tlru_s1 | 68.7% |
| lru_s1 | toolkv_constant_s1 | 68.7% |
| lru_s1 | toolkv_lgbm_p50_survival_s1 | 65.7% |
| lru_s1 | toolkv_lgbm_p90_s1 | 66.9% |
| lru_s1 | toolkv_noisy_s1 | 63.3% |
| lru_s1 | toolkv_oracle_remaining_s1 | 66.3% |
| lru_s1 | toolkv_oracle_s1 | 65.7% |
| lru_s1 | toolkv_predicted_remaining_s1 | 60.2% |
| lru_s1 | toolkv_predicted_s1 | 68.7% |
| lru_s1 | toolkv_prior_p90_remaining_s1 | 61.4% |
| lru_s1 | toolkv_prior_p90_s1 | 64.5% |
| lru_s1_cap200000 | session_refs_s1_cap200000 | 70.5% |
| lru_s1_cap200000 | tlru_s1_cap200000 | 62.0% |
| lru_s1_cap200000 | toolkv_constant_s1_cap200000 | 63.9% |
| lru_s1_cap200000 | toolkv_lgbm_p50_survival_s1_cap200000 | 66.9% |
| lru_s1_cap200000 | toolkv_lgbm_p90_s1_cap200000 | 62.7% |
| lru_s1_cap200000 | toolkv_noisy_s1_cap200000 | 68.1% |
| lru_s1_cap200000 | toolkv_oracle_remaining_s1_cap200000 | 66.9% |
| lru_s1_cap200000 | toolkv_oracle_s1_cap200000 | 63.3% |
| lru_s1_cap200000 | toolkv_predicted_remaining_s1_cap200000 | 65.7% |
| lru_s1_cap200000 | toolkv_predicted_s1_cap200000 | 63.3% |
| lru_s1_cap200000 | toolkv_prior_p90_remaining_s1_cap200000 | 64.5% |
| lru_s1_cap200000 | toolkv_prior_p90_s1_cap200000 | 57.2% |
| lru_s2 | session_refs_s2 | 67.5% |
| lru_s2 | tlru_s2 | 60.2% |
| lru_s2 | toolkv_constant_s2 | 66.9% |
| lru_s2 | toolkv_lgbm_p50_survival_s2 | 63.3% |
| lru_s2 | toolkv_lgbm_p90_s2 | 63.3% |
| lru_s2 | toolkv_noisy_s2 | 67.5% |
| lru_s2 | toolkv_oracle_remaining_s2 | 69.3% |
| lru_s2 | toolkv_oracle_s2 | 66.3% |
| lru_s2 | toolkv_predicted_remaining_s2 | 65.7% |
| lru_s2 | toolkv_predicted_s2 | 62.0% |
| lru_s2 | toolkv_prior_p90_remaining_s2 | 71.1% |
| lru_s2 | toolkv_prior_p90_s2 | 65.7% |
| lru_s2_cap200000 | session_refs_s2_cap200000 | 61.4% |
| lru_s2_cap200000 | tlru_s2_cap200000 | 61.4% |
| lru_s2_cap200000 | toolkv_constant_s2_cap200000 | 64.5% |
| lru_s2_cap200000 | toolkv_lgbm_p50_survival_s2_cap200000 | 55.4% |
| lru_s2_cap200000 | toolkv_lgbm_p90_s2_cap200000 | 59.6% |
| lru_s2_cap200000 | toolkv_noisy_s2_cap200000 | 59.6% |
| lru_s2_cap200000 | toolkv_oracle_remaining_s2_cap200000 | 61.4% |
| lru_s2_cap200000 | toolkv_oracle_s2_cap200000 | 63.3% |
| lru_s2_cap200000 | toolkv_predicted_remaining_s2_cap200000 | 60.2% |
| lru_s2_cap200000 | toolkv_predicted_s2_cap200000 | 60.8% |
| lru_s2_cap200000 | toolkv_prior_p90_remaining_s2_cap200000 | 62.0% |
| lru_s2_cap200000 | toolkv_prior_p90_s2_cap200000 | 59.6% |
| lru_s3 | session_refs_s3 | 65.1% |
| lru_s3 | tlru_s3 | 65.1% |
| lru_s3 | toolkv_constant_s3 | 66.3% |
| lru_s3 | toolkv_lgbm_p50_survival_s3 | 62.7% |
| lru_s3 | toolkv_lgbm_p90_s3 | 62.0% |
| lru_s3 | toolkv_noisy_s3 | 63.9% |
| lru_s3 | toolkv_oracle_remaining_s3 | 69.3% |
| lru_s3 | toolkv_oracle_s3 | 65.7% |
| lru_s3 | toolkv_predicted_remaining_s3 | 62.7% |
| lru_s3 | toolkv_predicted_s3 | 62.7% |
| lru_s3 | toolkv_prior_p90_remaining_s3 | 65.7% |
| lru_s3 | toolkv_prior_p90_s3 | 63.3% |
| lru_s3_cap200000 | session_refs_s3_cap200000 | 70.5% |
| lru_s3_cap200000 | tlru_s3_cap200000 | 62.7% |
| lru_s3_cap200000 | toolkv_constant_s3_cap200000 | 65.7% |
| lru_s3_cap200000 | toolkv_lgbm_p50_survival_s3_cap200000 | 58.4% |
| lru_s3_cap200000 | toolkv_lgbm_p90_s3_cap200000 | 63.3% |
| lru_s3_cap200000 | toolkv_noisy_s3_cap200000 | 66.3% |
| lru_s3_cap200000 | toolkv_oracle_remaining_s3_cap200000 | 63.9% |
| lru_s3_cap200000 | toolkv_oracle_s3_cap200000 | 64.5% |
| lru_s3_cap200000 | toolkv_predicted_remaining_s3_cap200000 | 61.4% |
| lru_s3_cap200000 | toolkv_predicted_s3_cap200000 | 62.7% |
| lru_s3_cap200000 | toolkv_prior_p90_remaining_s3_cap200000 | 63.3% |
| lru_s3_cap200000 | toolkv_prior_p90_s3_cap200000 | 57.2% |
