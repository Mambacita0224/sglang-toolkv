# ToolKV P0 results

57 runs; server max_total_num_tokens: 200000, 421712, 422087, 422163, 422211

### all_rounds

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 56.82% ± 2.92 | 13,519,910 ± 915,713 | 60.76% ± 2.90 | 0.359 ± 0.043 | 0.877 ± 0.391 |
| 200000 | toolkv:lgbm_p90 | 3 | 59.22% ± 3.13 | 12,769,291 ± 981,284 | 61.71% ± 3.00 | 0.341 ± 0.022 | 0.826 ± 0.133 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 58.20% ± 2.62 | 13,087,135 ± 819,444 | 60.09% ± 1.85 | 0.353 ± 0.022 | 0.852 ± 0.154 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 58.22% ± 4.43 | 13,082,783 ± 1,387,986 | 60.51% ± 5.00 | 0.368 ± 0.054 | 0.914 ± 0.477 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 58.00% ± 5.31 | 13,150,420 ± 1,663,519 | 59.63% ± 5.61 | 0.354 ± 0.032 | 0.884 ± 0.372 |
| 200000 | toolkv:oracle | 3 | 62.40% ± 2.28 | 11,771,776 ± 714,838 | 65.53% ± 2.99 | 0.330 ± 0.016 | 0.783 ± 0.262 |
| 200000 | toolkv:oracle~remaining | 3 | 65.05% ± 2.85 | 10,944,097 ± 891,519 | 67.86% ± 3.25 | 0.311 ± 0.018 | 0.755 ± 0.068 |
| 200000 | toolkv:prior_p90 | 3 | 57.83% ± 4.17 | 13,204,831 ± 1,306,233 | 60.26% ± 4.39 | 0.360 ± 0.052 | 0.921 ± 0.571 |
| 200000 | toolkv:prior_p90~remaining | 3 | 55.21% ± 3.30 | 14,025,639 ± 1,033,656 | 56.42% ± 2.64 | 0.377 ± 0.015 | 0.954 ± 0.406 |
| full | lru | 3 | 65.95% ± 1.19 | 10,661,729 ± 371,102 | 70.70% ± 1.41 | 0.255 ± 0.019 | 0.652 ± 0.064 |
| full | session_refs | 3 | 72.00% ± 0.14 | 8,768,271 ± 43,415 | 77.15% ± 0.09 | 0.223 ± 0.020 | 0.574 ± 0.061 |
| full | toolkv:lgbm_p90 | 3 | 73.58% ± 0.74 | 8,271,108 ± 231,368 | 78.13% ± 0.95 | 0.214 ± 0.015 | 0.556 ± 0.034 |
| full | toolkv:lgbm_p90~remaining | 3 | 75.85% ± 1.12 | 7,561,735 ± 349,361 | 80.53% ± 1.28 | 0.203 ± 0.016 | 0.497 ± 0.024 |
| full | toolkv:lgbm_tac_p90 | 3 | 74.08% ± 1.10 | 8,115,373 ± 344,318 | 78.74% ± 1.13 | 0.208 ± 0.016 | 0.530 ± 0.031 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 75.88% ± 0.98 | 7,551,855 ± 305,438 | 80.70% ± 1.01 | 0.199 ± 0.015 | 0.492 ± 0.044 |
| full | toolkv:oracle | 3 | 75.59% ± 0.44 | 7,643,870 ± 137,968 | 80.53% ± 0.68 | 0.203 ± 0.005 | 0.516 ± 0.040 |
| full | toolkv:oracle~remaining | 3 | 77.89% ± 0.18 | 6,924,456 ± 57,129 | 83.36% ± 0.47 | 0.192 ± 0.019 | 0.479 ± 0.023 |
| full | toolkv:prior_p90 | 3 | 73.39% ± 1.52 | 8,330,630 ± 476,156 | 78.13% ± 1.81 | 0.214 ± 0.015 | 0.552 ± 0.082 |
| full | toolkv:prior_p90~remaining | 3 | 75.32% ± 0.79 | 7,727,446 ± 245,888 | 79.54% ± 0.74 | 0.208 ± 0.016 | 0.538 ± 0.063 |

### all_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 63.32% ± 3.34 | 9,719,378 ± 883,919 | 66.15% ± 3.42 | 0.274 ± 0.063 | 0.776 ± 0.261 |
| 200000 | toolkv:lgbm_p90 | 3 | 66.13% ± 3.63 | 8,972,970 ± 960,755 | 67.29% ± 3.50 | 0.255 ± 0.011 | 0.740 ± 0.073 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 64.92% ± 3.06 | 9,293,539 ± 811,546 | 65.26% ± 2.19 | 0.270 ± 0.014 | 0.768 ± 0.088 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 65.03% ± 5.12 | 9,265,182 ± 1,357,411 | 65.94% ± 5.72 | 0.280 ± 0.080 | 0.801 ± 0.280 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 64.73% ± 6.06 | 9,344,023 ± 1,606,505 | 64.74% ± 6.78 | 0.268 ± 0.049 | 0.786 ± 0.219 |
| 200000 | toolkv:oracle | 3 | 69.90% ± 2.64 | 7,976,630 ± 699,307 | 72.03% ± 3.48 | 0.237 ± 0.037 | 0.699 ± 0.155 |
| 200000 | toolkv:oracle~remaining | 3 | 73.01% ± 3.36 | 7,152,433 ± 891,049 | 74.86% ± 4.03 | 0.216 ± 0.019 | 0.658 ± 0.069 |
| 200000 | toolkv:prior_p90 | 3 | 64.59% ± 4.43 | 9,382,294 ± 1,173,497 | 65.63% ± 4.66 | 0.274 ± 0.077 | 0.806 ± 0.317 |
| 200000 | toolkv:prior_p90~remaining | 3 | 61.45% ± 3.60 | 10,215,463 ± 953,552 | 60.79% ± 2.83 | 0.292 ± 0.037 | 0.852 ± 0.233 |
| full | lru | 3 | 74.07% ± 1.40 | 6,870,620 ± 371,102 | 78.38% ± 1.75 | 0.182 ± 0.006 | 0.596 ± 0.035 |
| full | session_refs | 3 | 81.22% ± 0.16 | 4,977,162 ± 43,415 | 86.36% ± 0.11 | 0.142 ± 0.012 | 0.523 ± 0.047 |
| full | toolkv:lgbm_p90 | 3 | 83.09% ± 0.87 | 4,479,999 ± 231,368 | 87.59% ± 1.18 | 0.132 ± 0.003 | 0.483 ± 0.023 |
| full | toolkv:lgbm_p90~remaining | 3 | 85.78% ± 1.35 | 3,767,475 ± 356,513 | 90.58% ± 1.67 | 0.119 ± 0.005 | 0.460 ± 0.023 |
| full | toolkv:lgbm_tac_p90 | 3 | 83.68% ± 1.30 | 4,324,264 ± 344,318 | 88.34% ± 1.40 | 0.126 ± 0.005 | 0.469 ± 0.013 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 85.81% ± 1.15 | 3,760,746 ± 305,438 | 90.76% ± 1.25 | 0.115 ± 0.009 | 0.454 ± 0.026 |
| full | toolkv:oracle | 3 | 85.48% ± 0.46 | 3,847,171 ± 121,955 | 90.58% ± 0.78 | 0.118 ± 0.014 | 0.467 ± 0.033 |
| full | toolkv:oracle~remaining | 3 | 88.17% ± 0.22 | 3,133,347 ± 57,129 | 94.07% ± 0.58 | 0.105 ± 0.009 | 0.419 ± 0.027 |
| full | toolkv:prior_p90 | 3 | 82.87% ± 1.80 | 4,539,521 ± 476,156 | 87.59% ± 2.24 | 0.133 ± 0.018 | 0.498 ± 0.063 |
| full | toolkv:prior_p90~remaining | 3 | 85.16% ± 0.89 | 3,933,166 ± 237,019 | 89.38% ± 0.85 | 0.124 ± 0.012 | 0.476 ± 0.039 |

### long_tool_resumes

| cap / det | arm | seeds | hit | recomputed | full-prefix | TTFT mean (s) | TTFT p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 20.77% ± 2.96 | 8,248,031 ± 308,524 | 21.68% ± 3.32 | 0.456 ± 0.097 | 0.884 ± 0.211 |
| 200000 | toolkv:lgbm_p90 | 3 | 29.37% ± 4.23 | 7,352,743 ± 440,138 | 28.29% ± 2.72 | 0.404 ± 0.026 | 0.836 ± 0.137 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 32.24% ± 4.53 | 7,053,933 ± 471,626 | 30.91% ± 3.25 | 0.404 ± 0.037 | 0.845 ± 0.153 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 26.66% ± 6.76 | 7,635,058 ± 703,619 | 25.34% ± 5.63 | 0.450 ± 0.110 | 0.939 ± 0.326 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 31.36% ± 5.90 | 7,145,887 ± 614,171 | 29.34% ± 6.50 | 0.408 ± 0.083 | 0.885 ± 0.288 |
| 200000 | toolkv:oracle | 3 | 36.53% ± 2.75 | 6,607,697 ± 286,204 | 36.61% ± 2.86 | 0.383 ± 0.066 | 0.829 ± 0.212 |
| 200000 | toolkv:oracle~remaining | 3 | 44.03% ± 6.75 | 5,826,329 ± 702,656 | 43.68% ± 6.06 | 0.338 ± 0.050 | 0.791 ± 0.077 |
| 200000 | toolkv:prior_p90 | 3 | 27.33% ± 5.84 | 7,565,636 ± 608,480 | 26.59% ± 5.38 | 0.434 ± 0.122 | 0.915 ± 0.335 |
| 200000 | toolkv:prior_p90~remaining | 3 | 27.08% ± 5.21 | 7,591,362 ± 542,424 | 24.30% ± 4.37 | 0.432 ± 0.044 | 0.887 ± 0.158 |
| full | lru | 3 | 43.44% ± 3.37 | 5,888,064 ± 350,357 | 46.63% ± 4.06 | 0.331 ± 0.020 | 0.738 ± 0.022 |
| full | session_refs | 3 | 61.63% ± 0.82 | 3,994,607 ± 85,596 | 66.73% ± 1.02 | 0.239 ± 0.031 | 0.634 ± 0.125 |
| full | toolkv:lgbm_p90 | 3 | 66.71% ± 3.10 | 3,465,711 ± 322,584 | 70.73% ± 4.39 | 0.210 ± 0.015 | 0.584 ± 0.043 |
| full | toolkv:lgbm_p90~remaining | 3 | 73.61% ± 3.29 | 2,747,764 ± 342,059 | 78.45% ± 4.43 | 0.178 ± 0.024 | 0.503 ± 0.041 |
| full | toolkv:lgbm_tac_p90 | 3 | 68.19% ± 4.22 | 3,311,899 ± 439,731 | 72.69% ± 6.38 | 0.200 ± 0.027 | 0.563 ± 0.075 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 73.45% ± 3.36 | 2,763,576 ± 350,049 | 78.19% ± 4.26 | 0.175 ± 0.026 | 0.502 ± 0.062 |
| full | toolkv:oracle | 3 | 72.59% ± 1.05 | 2,853,258 ± 109,392 | 77.93% ± 2.20 | 0.180 ± 0.011 | 0.535 ± 0.028 |
| full | toolkv:oracle~remaining | 3 | 79.40% ± 0.61 | 2,144,371 ± 63,911 | 86.38% ± 1.49 | 0.149 ± 0.004 | 0.480 ± 0.019 |
| full | toolkv:prior_p90 | 3 | 66.26% ± 4.94 | 3,512,046 ± 513,912 | 70.73% ± 6.57 | 0.215 ± 0.032 | 0.589 ± 0.084 |
| full | toolkv:prior_p90~remaining | 3 | 72.52% ± 2.61 | 2,860,631 ± 271,720 | 76.36% ± 2.69 | 0.189 ± 0.030 | 0.555 ± 0.056 |

### paired vs session_refs (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | toolkv:lgbm_p90 | 3 | 7.7% | [5.5%, 9.9%] | 3/3 | -0.036 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 4.4% | [1.6%, 7.2%] | 3/3 | -0.008 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 4.7% | [2.3%, 7.0%] | 3/3 | +0.025 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 3.9% | [0.1%, 7.3%] | 3/3 | +0.010 |
| 200000 | toolkv:oracle | 3 | 17.9% | [15.8%, 20.1%] | 3/3 | -0.077 |
| 200000 | toolkv:oracle~remaining | 3 | 26.4% | [24.0%, 28.8%] | 3/3 | -0.118 |
| 200000 | toolkv:prior_p90 | 3 | 3.5% | [0.9%, 6.0%] | 3/3 | +0.031 |
| 200000 | toolkv:prior_p90~remaining | 3 | -5.1% | [-8.9%, -1.6%] | 0/3 | +0.076 |
| full | lru | 3 | -38.0% | [-43.0%, -33.5%] | 0/3 | +0.074 |
| full | toolkv:lgbm_p90 | 3 | 10.0% | [5.3%, 14.4%] | 3/3 | -0.040 |
| full | toolkv:lgbm_p90~remaining | 3 | 24.3% | [20.6%, 27.8%] | 3/3 | -0.063 |
| full | toolkv:lgbm_tac_p90 | 3 | 13.1% | [8.4%, 17.4%] | 3/3 | -0.054 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 24.4% | [20.5%, 28.1%] | 3/3 | -0.068 |
| full | toolkv:oracle | 3 | 22.7% | [20.0%, 25.5%] | 3/3 | -0.056 |
| full | toolkv:oracle~remaining | 3 | 37.0% | [34.0%, 40.1%] | 3/3 | -0.103 |
| full | toolkv:prior_p90 | 3 | 8.8% | [4.1%, 13.0%] | 3/3 | -0.025 |
| full | toolkv:prior_p90~remaining | 3 | 21.0% | [16.6%, 25.3%] | 3/3 | -0.047 |

### paired vs session_refs (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | toolkv:lgbm_p90 | 3 | 10.9% | [8.5%, 13.3%] | 3/3 | -0.048 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 14.5% | [11.7%, 17.3%] | 3/3 | -0.039 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 7.4% | [5.3%, 9.6%] | 3/3 | +0.055 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 13.4% | [10.3%, 16.5%] | 3/3 | +0.001 |
| 200000 | toolkv:oracle | 3 | 19.9% | [17.6%, 22.3%] | 3/3 | -0.055 |
| 200000 | toolkv:oracle~remaining | 3 | 29.4% | [26.8%, 32.0%] | 3/3 | -0.092 |
| 200000 | toolkv:prior_p90 | 3 | 8.3% | [6.0%, 10.7%] | 3/3 | +0.031 |
| 200000 | toolkv:prior_p90~remaining | 3 | 8.0% | [5.0%, 10.8%] | 3/3 | +0.003 |
| full | lru | 3 | -47.4% | [-53.8%, -41.3%] | 0/3 | +0.104 |
| full | toolkv:lgbm_p90 | 3 | 13.2% | [7.8%, 18.2%] | 3/3 | -0.050 |
| full | toolkv:lgbm_p90~remaining | 3 | 31.2% | [26.9%, 35.5%] | 3/3 | -0.131 |
| full | toolkv:lgbm_tac_p90 | 3 | 17.1% | [11.6%, 22.3%] | 3/3 | -0.071 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 30.8% | [26.2%, 35.2%] | 3/3 | -0.132 |
| full | toolkv:oracle | 3 | 28.6% | [25.4%, 31.7%] | 3/3 | -0.100 |
| full | toolkv:oracle~remaining | 3 | 46.3% | [43.0%, 49.4%] | 3/3 | -0.154 |
| full | toolkv:prior_p90 | 3 | 12.1% | [6.9%, 17.1%] | 3/3 | -0.045 |
| full | toolkv:prior_p90~remaining | 3 | 28.4% | [23.1%, 33.3%] | 3/3 | -0.079 |

### paired vs toolkv:prior_p90 (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | -3.6% | [-6.4%, -1.0%] | 0/3 | -0.031 |
| 200000 | toolkv:lgbm_p90 | 3 | 4.4% | [2.0%, 6.6%] | 3/3 | -0.066 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 0.9% | [-2.2%, 4.1%] | 2/3 | -0.039 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 1.2% | [-1.2%, 3.6%] | 3/3 | -0.006 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 0.4% | [-3.7%, 4.2%] | 2/3 | -0.020 |
| 200000 | toolkv:oracle | 3 | 15.0% | [12.6%, 17.4%] | 3/3 | -0.108 |
| 200000 | toolkv:oracle~remaining | 3 | 23.8% | [21.4%, 26.1%] | 3/3 | -0.148 |
| 200000 | toolkv:prior_p90~remaining | 3 | -8.9% | [-13.1%, -5.1%] | 0/3 | +0.045 |
| full | lru | 3 | -51.4% | [-59.7%, -43.5%] | 0/3 | +0.098 |
| full | session_refs | 3 | -9.6% | [-15.2%, -4.7%] | 0/3 | +0.025 |
| full | toolkv:lgbm_p90 | 3 | 1.3% | [-3.1%, 5.4%] | 2/3 | -0.015 |
| full | toolkv:lgbm_p90~remaining | 3 | 17.0% | [12.1%, 21.9%] | 3/3 | -0.038 |
| full | toolkv:lgbm_tac_p90 | 3 | 4.7% | [0.3%, 9.1%] | 3/3 | -0.029 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 17.2% | [11.9%, 21.9%] | 3/3 | -0.044 |
| full | toolkv:oracle | 3 | 15.3% | [11.5%, 19.0%] | 3/3 | -0.031 |
| full | toolkv:oracle~remaining | 3 | 31.0% | [27.6%, 34.4%] | 3/3 | -0.079 |
| full | toolkv:prior_p90~remaining | 3 | 13.4% | [7.1%, 19.0%] | 3/3 | -0.022 |

### paired vs toolkv:prior_p90 (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | -9.0% | [-12.0%, -6.2%] | 0/3 | -0.031 |
| 200000 | toolkv:lgbm_p90 | 3 | 2.8% | [0.6%, 4.9%] | 3/3 | -0.079 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 6.8% | [3.6%, 9.8%] | 3/3 | -0.070 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | -0.9% | [-3.2%, 1.3%] | 0/3 | +0.025 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 5.5% | [2.1%, 8.9%] | 3/3 | -0.030 |
| 200000 | toolkv:oracle | 3 | 12.7% | [10.4%, 15.0%] | 3/3 | -0.085 |
| 200000 | toolkv:oracle~remaining | 3 | 23.0% | [20.4%, 25.5%] | 3/3 | -0.123 |
| 200000 | toolkv:prior_p90~remaining | 3 | -0.3% | [-4.0%, 3.1%] | 1/3 | -0.028 |
| full | lru | 3 | -67.7% | [-78.7%, -57.9%] | 0/3 | +0.149 |
| full | session_refs | 3 | -13.7% | [-20.4%, -7.3%] | 0/3 | +0.045 |
| full | toolkv:lgbm_p90 | 3 | 1.3% | [-4.4%, 6.6%] | 1/3 | -0.005 |
| full | toolkv:lgbm_p90~remaining | 3 | 21.8% | [15.4%, 27.6%] | 3/3 | -0.086 |
| full | toolkv:lgbm_tac_p90 | 3 | 5.7% | [-0.1%, 11.1%] | 3/3 | -0.026 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 21.3% | [14.5%, 27.7%] | 3/3 | -0.087 |
| full | toolkv:oracle | 3 | 18.8% | [13.8%, 23.6%] | 3/3 | -0.055 |
| full | toolkv:oracle~remaining | 3 | 38.9% | [34.8%, 42.9%] | 3/3 | -0.109 |
| full | toolkv:prior_p90~remaining | 3 | 18.5% | [11.0%, 25.8%] | 3/3 | -0.034 |

### paired vs toolkv:prior_p90~remaining (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | 4.9% | [1.4%, 8.3%] | 3/3 | -0.076 |
| 200000 | toolkv:lgbm_p90 | 3 | 12.2% | [8.7%, 15.5%] | 3/3 | -0.111 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 9.0% | [5.8%, 12.2%] | 3/3 | -0.084 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 9.3% | [5.7%, 12.7%] | 3/3 | -0.051 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 8.5% | [5.3%, 11.9%] | 3/3 | -0.066 |
| 200000 | toolkv:oracle | 3 | 21.9% | [18.7%, 25.0%] | 3/3 | -0.153 |
| 200000 | toolkv:oracle~remaining | 3 | 30.0% | [27.0%, 33.0%] | 3/3 | -0.194 |
| 200000 | toolkv:prior_p90 | 3 | 8.2% | [4.8%, 11.5%] | 3/3 | -0.045 |
| full | lru | 3 | -74.7% | [-84.3%, -65.5%] | 0/3 | +0.120 |
| full | session_refs | 3 | -26.5% | [-33.4%, -19.8%] | 0/3 | +0.047 |
| full | toolkv:lgbm_p90 | 3 | -13.9% | [-21.1%, -7.1%] | 0/3 | +0.007 |
| full | toolkv:lgbm_p90~remaining | 3 | 4.2% | [-0.2%, 8.6%] | 3/3 | -0.016 |
| full | toolkv:lgbm_tac_p90 | 3 | -9.9% | [-17.6%, -2.8%] | 0/3 | -0.007 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 4.4% | [0.6%, 8.2%] | 3/3 | -0.022 |
| full | toolkv:oracle | 3 | 2.2% | [-3.8%, 7.7%] | 2/3 | -0.009 |
| full | toolkv:oracle~remaining | 3 | 20.3% | [15.3%, 25.2%] | 3/3 | -0.056 |
| full | toolkv:prior_p90 | 3 | -15.4% | [-23.6%, -7.8%] | 0/3 | +0.022 |

### paired vs toolkv:prior_p90~remaining (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | -8.7% | [-12.2%, -5.3%] | 0/3 | -0.003 |
| 200000 | toolkv:lgbm_p90 | 3 | 3.1% | [-0.2%, 6.4%] | 3/3 | -0.051 |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 7.1% | [4.2%, 9.9%] | 3/3 | -0.042 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | -0.6% | [-4.0%, 2.9%] | 1/3 | +0.053 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 5.9% | [2.9%, 8.6%] | 3/3 | -0.002 |
| 200000 | toolkv:oracle | 3 | 13.0% | [9.9%, 16.0%] | 3/3 | -0.057 |
| 200000 | toolkv:oracle~remaining | 3 | 23.3% | [20.1%, 26.4%] | 3/3 | -0.095 |
| 200000 | toolkv:prior_p90 | 3 | 0.3% | [-3.2%, 3.7%] | 2/3 | +0.028 |
| full | lru | 3 | -105.8% | [-120.4%, -92.7%] | 0/3 | +0.183 |
| full | session_refs | 3 | -39.6% | [-49.9%, -30.0%] | 0/3 | +0.079 |
| full | toolkv:lgbm_p90 | 3 | -21.2% | [-31.8%, -11.7%] | 0/3 | +0.029 |
| full | toolkv:lgbm_p90~remaining | 3 | 3.9% | [-2.0%, 9.5%] | 3/3 | -0.052 |
| full | toolkv:lgbm_tac_p90 | 3 | -15.8% | [-26.7%, -6.1%] | 0/3 | +0.008 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 3.4% | [-2.0%, 8.5%] | 3/3 | -0.053 |
| full | toolkv:oracle | 3 | 0.3% | [-7.5%, 7.6%] | 2/3 | -0.020 |
| full | toolkv:oracle~remaining | 3 | 25.0% | [18.6%, 31.1%] | 3/3 | -0.075 |
| full | toolkv:prior_p90 | 3 | -22.8% | [-34.4%, -12.3%] | 0/3 | +0.034 |

### paired vs toolkv:lgbm_p90~remaining (all_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | -4.6% | [-7.7%, -1.5%] | 0/3 | +0.008 |
| 200000 | toolkv:lgbm_p90 | 3 | 3.4% | [0.5%, 6.3%] | 3/3 | -0.027 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 0.3% | [-2.9%, 3.5%] | 2/3 | +0.033 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | -0.5% | [-3.6%, 2.3%] | 2/3 | +0.019 |
| 200000 | toolkv:oracle | 3 | 14.2% | [11.4%, 16.8%] | 3/3 | -0.069 |
| 200000 | toolkv:oracle~remaining | 3 | 23.0% | [20.3%, 25.7%] | 3/3 | -0.109 |
| 200000 | toolkv:prior_p90 | 3 | -1.0% | [-4.3%, 2.3%] | 1/3 | +0.039 |
| 200000 | toolkv:prior_p90~remaining | 3 | -9.9% | [-13.7%, -6.2%] | 0/3 | +0.084 |
| full | lru | 3 | -82.4% | [-91.6%, -73.7%] | 0/3 | +0.137 |
| full | session_refs | 3 | -32.1% | [-39.1%, -25.9%] | 0/3 | +0.063 |
| full | toolkv:lgbm_p90 | 3 | -18.9% | [-25.7%, -12.6%] | 0/3 | +0.023 |
| full | toolkv:lgbm_tac_p90 | 3 | -14.8% | [-21.9%, -8.4%] | 0/3 | +0.009 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 0.2% | [-3.1%, 3.3%] | 2/3 | -0.005 |
| full | toolkv:oracle | 3 | -2.1% | [-7.2%, 2.9%] | 1/3 | +0.007 |
| full | toolkv:oracle~remaining | 3 | 16.8% | [12.3%, 21.1%] | 3/3 | -0.040 |
| full | toolkv:prior_p90 | 3 | -20.5% | [-27.5%, -13.5%] | 0/3 | +0.038 |
| full | toolkv:prior_p90~remaining | 3 | -4.4% | [-9.3%, 0.2%] | 0/3 | +0.016 |

### paired vs toolkv:lgbm_p90~remaining (long_tool_resumes, recomputed tokens)

| cap / det | arm | seeds | reduction | 95% CI | seeds won | TTFT p95 delta (s) |
|---|---|---:|---:|---:|---:|---:|
| 200000 | session_refs | 3 | -16.9% | [-20.9%, -13.4%] | 0/3 | +0.039 |
| 200000 | toolkv:lgbm_p90 | 3 | -4.2% | [-7.8%, -0.9%] | 0/3 | -0.009 |
| 200000 | toolkv:lgbm_tac_p90 | 3 | -8.2% | [-12.2%, -4.7%] | 0/3 | +0.095 |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | -1.3% | [-3.9%, 1.2%] | 1/3 | +0.040 |
| 200000 | toolkv:oracle | 3 | 6.3% | [3.4%, 9.2%] | 3/3 | -0.015 |
| 200000 | toolkv:oracle~remaining | 3 | 17.4% | [14.6%, 20.2%] | 3/3 | -0.053 |
| 200000 | toolkv:prior_p90 | 3 | -7.3% | [-10.9%, -3.8%] | 0/3 | +0.070 |
| 200000 | toolkv:prior_p90~remaining | 3 | -7.6% | [-11.0%, -4.5%] | 0/3 | +0.042 |
| full | lru | 3 | -114.3% | [-128.0%, -101.3%] | 0/3 | +0.235 |
| full | session_refs | 3 | -45.4% | [-54.5%, -36.7%] | 0/3 | +0.131 |
| full | toolkv:lgbm_p90 | 3 | -26.1% | [-35.7%, -17.1%] | 0/3 | +0.081 |
| full | toolkv:lgbm_tac_p90 | 3 | -20.5% | [-30.8%, -11.4%] | 0/3 | +0.060 |
| full | toolkv:lgbm_tac_p90~remaining | 3 | -0.6% | [-5.0%, 3.7%] | 2/3 | -0.001 |
| full | toolkv:oracle | 3 | -3.8% | [-11.1%, 2.9%] | 1/3 | +0.031 |
| full | toolkv:oracle~remaining | 3 | 22.0% | [16.2%, 27.3%] | 3/3 | -0.023 |
| full | toolkv:prior_p90 | 3 | -27.8% | [-38.5%, -17.7%] | 0/3 | +0.086 |
| full | toolkv:prior_p90~remaining | 3 | -4.1% | [-10.5%, 2.0%] | 0/3 | +0.052 |

### hint quality (toolkv arms, all resumes)

| cap | arm | seed | hinted | mean abs log error | within 2x |
|---|---|---:|---:|---:|---:|
| 200000 | toolkv:lgbm_p90 | 1 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_p90 | 2 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_p90 | 3 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_p90~remaining | 1 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_p90~remaining | 2 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_p90~remaining | 3 | 1281 | 1.86 | 27% |
| 200000 | toolkv:lgbm_tac_p90 | 1 | 1281 | 1.80 | 24% |
| 200000 | toolkv:lgbm_tac_p90 | 2 | 1281 | 1.80 | 24% |
| 200000 | toolkv:lgbm_tac_p90 | 3 | 1281 | 1.80 | 24% |
| 200000 | toolkv:lgbm_tac_p90~remaining | 1 | 1281 | 1.80 | 24% |
| 200000 | toolkv:lgbm_tac_p90~remaining | 2 | 1281 | 1.80 | 24% |
| 200000 | toolkv:lgbm_tac_p90~remaining | 3 | 1281 | 1.80 | 24% |
| 200000 | toolkv:oracle | 1 | 1281 | 0.00 | 100% |
| 200000 | toolkv:oracle | 2 | 1281 | 0.00 | 100% |
| 200000 | toolkv:oracle | 3 | 1281 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 1 | 1281 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 2 | 1281 | 0.00 | 100% |
| 200000 | toolkv:oracle~remaining | 3 | 1281 | 0.00 | 100% |
| 200000 | toolkv:prior_p90 | 1 | 1281 | 2.17 | 24% |
| 200000 | toolkv:prior_p90 | 2 | 1281 | 2.17 | 24% |
| 200000 | toolkv:prior_p90 | 3 | 1281 | 2.17 | 24% |
| 200000 | toolkv:prior_p90~remaining | 1 | 1281 | 2.17 | 24% |
| 200000 | toolkv:prior_p90~remaining | 2 | 1281 | 2.17 | 24% |
| 200000 | toolkv:prior_p90~remaining | 3 | 1281 | 2.17 | 24% |
| full | toolkv:lgbm_p90 | 1 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_p90 | 2 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_p90 | 3 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_p90~remaining | 1 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_p90~remaining | 2 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_p90~remaining | 3 | 1281 | 1.86 | 27% |
| full | toolkv:lgbm_tac_p90 | 1 | 1281 | 1.80 | 24% |
| full | toolkv:lgbm_tac_p90 | 2 | 1281 | 1.80 | 24% |
| full | toolkv:lgbm_tac_p90 | 3 | 1281 | 1.80 | 24% |
| full | toolkv:lgbm_tac_p90~remaining | 1 | 1281 | 1.80 | 24% |
| full | toolkv:lgbm_tac_p90~remaining | 2 | 1281 | 1.80 | 24% |
| full | toolkv:lgbm_tac_p90~remaining | 3 | 1281 | 1.80 | 24% |
| full | toolkv:oracle | 1 | 1281 | 0.00 | 100% |
| full | toolkv:oracle | 2 | 1281 | 0.00 | 100% |
| full | toolkv:oracle | 3 | 1281 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 1 | 1281 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 2 | 1281 | 0.00 | 100% |
| full | toolkv:oracle~remaining | 3 | 1281 | 0.00 | 100% |
| full | toolkv:prior_p90 | 1 | 1281 | 2.17 | 24% |
| full | toolkv:prior_p90 | 2 | 1281 | 2.17 | 24% |
| full | toolkv:prior_p90 | 3 | 1281 | 2.17 | 24% |
| full | toolkv:prior_p90~remaining | 1 | 1281 | 2.17 | 24% |
| full | toolkv:prior_p90~remaining | 2 | 1281 | 2.17 | 24% |
| full | toolkv:prior_p90~remaining | 3 | 1281 | 2.17 | 24% |

### output agreement (fraction of rounds with identical output hash)

| run A | run B | agreement |
|---|---|---:|
| lru_s1 | session_refs_s1 | 49.8% |
| lru_s1 | toolkv_lgbm_p90_remaining_s1 | 46.7% |
| lru_s1 | toolkv_lgbm_p90_s1 | 46.6% |
| lru_s1 | toolkv_lgbm_tac_p90_remaining_s1 | 48.1% |
| lru_s1 | toolkv_lgbm_tac_p90_s1 | 48.3% |
| lru_s1 | toolkv_oracle_remaining_s1 | 46.9% |
| lru_s1 | toolkv_oracle_s1 | 47.5% |
| lru_s1 | toolkv_prior_p90_remaining_s1 | 48.9% |
| lru_s1 | toolkv_prior_p90_s1 | 47.4% |
| lru_s2 | session_refs_s2 | 47.8% |
| lru_s2 | toolkv_lgbm_p90_remaining_s2 | 47.1% |
| lru_s2 | toolkv_lgbm_p90_s2 | 46.2% |
| lru_s2 | toolkv_lgbm_tac_p90_remaining_s2 | 46.9% |
| lru_s2 | toolkv_lgbm_tac_p90_s2 | 48.1% |
| lru_s2 | toolkv_oracle_remaining_s2 | 46.9% |
| lru_s2 | toolkv_oracle_s2 | 45.3% |
| lru_s2 | toolkv_prior_p90_remaining_s2 | 46.4% |
| lru_s2 | toolkv_prior_p90_s2 | 49.8% |
| lru_s3 | session_refs_s3 | 50.7% |
| lru_s3 | toolkv_lgbm_p90_remaining_s3 | 48.6% |
| lru_s3 | toolkv_lgbm_p90_s3 | 47.2% |
| lru_s3 | toolkv_lgbm_tac_p90_remaining_s3 | 47.3% |
| lru_s3 | toolkv_lgbm_tac_p90_s3 | 48.7% |
| lru_s3 | toolkv_oracle_remaining_s3 | 50.0% |
| lru_s3 | toolkv_oracle_s3 | 49.8% |
| lru_s3 | toolkv_prior_p90_remaining_s3 | 48.5% |
| lru_s3 | toolkv_prior_p90_s3 | 49.2% |
