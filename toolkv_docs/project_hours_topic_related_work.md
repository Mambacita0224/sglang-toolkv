# Project Hours: Research Topic + Related Work

## One-sentence project pitch

ToolKV augments SGLang's session radix-cache eviction with explicit tool-return and recomputation-value hints, so that under KV-memory pressure the server retains the paused agent states that are most valuable to reuse.

## Slide 2 speaking notes: Research topic and motivation (~70 seconds)

> Tool-using agents alternate between short LLM generations and external tool execution. Once the model emits a tool call, its KV state becomes idle while the tool runs. When the tool returns, the agent either reuses that state or pays to prefill a long history again.
>
> This creates a resource-allocation problem under concurrency: keeping every paused session wastes limited KV memory, but evicting the wrong session creates expensive re-prefill and tail latency. Current recency- and reference-count-based policies do not know whether a session will return in 100 milliseconds or 10 seconds, nor how expensive its history is to recompute.
>
> Our research question is: under constrained KV memory, can tool-aware retention reduce post-tool re-prefill and time to first token by prioritizing sessions with high recomputation value and imminent return?

Transition:

> Existing systems give us strong mechanisms for prefix reuse, but they leave an opportunity in deciding which paused state should survive.

## Slide 3 speaking notes: Related work and gap (~80 seconds)

> SGLang's RadixAttention stores shared prefixes in a radix tree, making cross-request KV reuse efficient. Its session cache protects referenced states, but eviction is not informed by tool return time or per-session recomputation value.
>
> InferCept is our closest prior work. It studies interrupted LLM requests and dynamically chooses among preserving, swapping, and discarding KV using a min-waste scheduler. Our focus is narrower and complementary: ranking shared-prefix cache nodes inside SGLang using explicit agent-level hints, with the values of multiple waiting sessions aggregated on shared prefixes.
>
> Two very recent systems, RR-Evict and Penelope, show that ordinary LRU is a poor fit for agent histories. RR-Evict distributes eviction across agent trajectories, while Penelope changes which parts of a history are retained. These policies improve eviction granularity, but do not use explicit expected tool-return time as the ranking signal; RR-Evict explicitly avoids future-arrival prediction.
>
> Finally, TraceLab shows that real coding-agent workloads have long contexts, short outputs, and heavy-tailed tool calls, and identifies tool-latency-aware KV management as an opportunity. We turn that workload observation into an online SGLang retention interface and policy.

## Closest related work

### 1. SGLang / RadixAttention

- Lianmin Zheng et al., *SGLang: Efficient Execution of Structured Language Model Programs*.
- Paper: https://arxiv.org/abs/2312.07104
- Relevant result: radix-tree-based KV sharing across requests with shared prefixes.
- Gap for us: existing reuse machinery does not by itself express that one paused tool session is likely to return sooner or is more expensive to recompute than another.

### 2. InferCept

- Reyna Abhyankar et al., *InferCept: Efficient Intercept Support for Augmented Large Language Model Inference*.
- Paper: https://arxiv.org/abs/2402.01869
- Code: https://github.com/WukLab/InferCept
- Relevant result: dynamically selects preserve, swap, and discard strategies to minimize GPU waste for interrupted augmented-LLM requests.
- Difference to emphasize: ToolKV integrates explicit expected-resume and recompute-token hints into SGLang's session radix-tree eviction and sums session values over shared prefix nodes. Do not claim that ToolKV is the first system to preserve KV across tool calls.

### 3. RR-Evict

- Zaifeng Pan et al., *RR-Evict: Fine-Grained Prefix Cache Eviction beyond LRU for Agentic LLM Serving*.
- Paper: https://arxiv.org/abs/2609.32278
- Relevant result: identifies recency synchronization and evicts across agent trajectories in round-robin order to reduce tail misses.
- Difference to emphasize: RR-Evict deliberately requires no prediction of future arrivals or tool latency; ToolKV tests whether an explicit return-time signal adds value.

### 4. Penelope

- Jiakun Fan et al., *Rethinking KV Cache Eviction for Agentic LLM Serving*.
- Paper: https://arxiv.org/abs/2611.00391
- Relevant result: retains reusable suffix KV and recomputes missing earlier segments, co-designing eviction and GPU/CPU cache management.
- Difference to emphasize: Penelope changes eviction/recomputation granularity; ToolKV changes priority using tool-return and recomputation-value signals. The two approaches are potentially composable.

### 5. TraceLab

- Kan Zhu et al., *TraceLab: Characterizing Coding Agent Workloads for LLM Serving*.
- Paper: https://arxiv.org/abs/2606.30560
- Project and traces: https://tracelab.cs.washington.edu/
- Relevant result: real coding-agent traces exhibit long contexts, short outputs, diverse heavy-tailed tool calls, and high but imperfect prefix-cache hit rates.
- Role in our project: workload motivation and a possible source of realistic tool-delay distributions.

### 6. Tool Waiting and Re-arrival

- Dongkyeom Jang et al., *Tool Waiting and Re-arrival in Compile-Time-Static LLM Serving: Cost Mechanisms and Configuration Selection*.
- Paper: https://arxiv.org/abs/2609.34663
- Relevant result: separates KV survival, prefill interference, and batch alignment effects when tool sessions return.
- Difference: focuses on configuration selection for a compile-time-static NPU substrate; ToolKV proposes an online cache-priority mechanism in SGLang.

## What the current code actually implements

- Adds an `/update_session_retention` endpoint with `session_id`, `expected_resume_seconds`, and `recompute_tokens`.
- Computes a decaying session score:

  `recompute_tokens / expected_resume_seconds * exp(-elapsed_wait / expected_resume_seconds)`

- Sums the scores of sessions that cover the same radix-tree node, naturally incorporating shared-prefix fanout.
- Uses the score in Full-attention KV eviction before session reference count and the configured fallback policy.
- Does not hard-pin KV; low-value referenced KV can still be evicted under pressure.
- SWA and Mamba are not yet covered by the new score.

## Likely TA questions

### How is this different from InferCept?

InferCept establishes the preserve/swap/discard design space for interrupted requests. ToolKV studies a different decision surface: value-aware node ranking inside SGLang's shared-prefix session cache, using explicit expected return time and recomputation cost, with value aggregation across sessions that share cache nodes.

### Why not just use LRU?

Recency is a backward-looking signal. Two sessions can be equally old while one will return in 100 ms with a 32K-token history and the other in 20 seconds with a 2K-token history. ToolKV exposes information the cache otherwise cannot infer reliably.

### Does this require exact shared prefixes?

Cross-session KV sharing requires token-identical prefix blocks. The policy does not require entire sessions to match: shared static prefixes can be reused across sessions, while each session's private history retains its own value. Same-session pause/resume can reuse its existing KV without matching another session.

### What would falsify the idea?

If an oracle with true tool-return times does not improve over SGLang's default session-aware eviction under realistic memory pressure, then expected return time is not a useful signal. The oracle comparison should therefore be an early experiment.
