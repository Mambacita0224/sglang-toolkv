#!/usr/bin/env python3
"""CPU cost of ToolKV's score build and eviction walk on a real UnifiedRadixCache.

Builds S sessions of R rounds (each round extends the session's sequence, so a
session path is R radix nodes deep), optionally behind one shared system prefix,
registers each round's leaf, then times:

* ``build_retention_scores`` (run once at the start of every eviction walk), and
* a full ``evict`` call, with hints (toolkv) and without (session_refs).

Token counts are kept small: the walk's cost depends on node count, not tokens.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from array import array
from types import SimpleNamespace

import torch

from sglang.srt.mem_cache.allocator import TokenToKVPoolAllocator
from sglang.srt.mem_cache.base_prefix_cache import EvictParams, InsertParams, MatchPrefixParams
from sglang.srt.mem_cache.cache_init_params import CacheInitParams
from sglang.srt.mem_cache.memory_pool import MHATokenToKVPool, ReqToTokenPool
from sglang.srt.mem_cache.radix_cache import RadixKey
from sglang.srt.mem_cache.unified_cache.components import ComponentType
from sglang.srt.mem_cache.unified_radix_cache import UnifiedRadixCache
from sglang.test.tree_slots import tree_slots_of


def make_cache(pool_tokens: int) -> UnifiedRadixCache:
    kv_pool = MHATokenToKVPool(
        size=pool_tokens, page_size=1, dtype=torch.float16, head_num=1, head_dim=8,
        layer_num=1, device="cpu", enable_memory_saver=False,
    )
    allocator = TokenToKVPoolAllocator(
        size=pool_tokens, dtype=torch.float16, device="cpu", kvcache=kv_pool, need_sort=False
    )
    req_pool = ReqToTokenPool(size=8, max_context_len=128, device="cpu", enable_memory_saver=False)
    return UnifiedRadixCache(
        CacheInitParams(
            disable=False,
            req_to_token_pool=req_pool,
            token_to_kv_pool_allocator=allocator,
            page_size=1,
            eviction_policy="lru",
            enable_session_radix_cache=True,
            tree_slots=tree_slots_of((ComponentType.FULL,)),
        )
    )


def insert_and_register(cache, tokens: list[int], session_id: str) -> None:
    indices = cache.token_to_kv_pool_allocator.alloc(len(tokens))
    cache.insert(InsertParams(key=RadixKey(array("q", tokens)), value=indices.to(torch.int64)))
    leaf = cache.match_prefix(MatchPrefixParams(key=RadixKey(array("q", tokens)))).last_device_node
    cache.session_refs.register_session_ref(
        SimpleNamespace(
            session_id=session_id,
            session_generation=cache.ensure_session_generation(session_id),
            session=None,
            origin_input_ids=array("q", tokens),
            output_ids=array("q"),
            extra_key=None,
        ),
        leaf=leaf,
    )


def build(sessions: int, rounds: int, tokens_per_round: int, shared: int, hinted: bool):
    total = sessions * (shared + rounds * tokens_per_round) + shared + 64
    cache = make_cache(total)
    prefix = list(range(1, shared + 1))
    for s in range(sessions):
        session_id = f"s{s}"
        seq = list(prefix)
        base = 10_000 + s * rounds * tokens_per_round
        for r in range(rounds):
            seq += list(range(base + r * tokens_per_round, base + (r + 1) * tokens_per_round))
            insert_and_register(cache, seq, session_id)
        if hinted:
            cache.update_session_retention(session_id, 1.0 + s % 7, len(seq))
    return cache


def time_ms(fn, repeats: int) -> tuple[float, float]:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples), max(samples)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=int, nargs="+", default=[30, 100, 300, 1000])
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--tokens-per-round", type=int, default=4)
    parser.add_argument("--shared", type=int, default=16)
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()

    rows = []
    for sessions in args.sessions:
        hinted = build(sessions, args.rounds, args.tokens_per_round, args.shared, hinted=True)
        full = hinted.components[ComponentType.FULL]
        score_med, score_max = time_ms(lambda: hinted.session_refs.build_retention_scores(full), args.repeats)
        row = {"sessions": sessions, "nodes": len(hinted.session_refs.build_retention_scores(full)),
               "score_build_ms_p50": score_med, "score_build_ms_max": score_max}
        for label, hint in (("toolkv", True), ("session_refs", False)):
            evict_samples = []
            for _ in range(max(args.repeats // 4, 3)):
                cache = build(sessions, args.rounds, args.tokens_per_round, args.shared, hinted=hint)
                start = time.perf_counter()
                cache.evict(EvictParams(num_tokens=args.tokens_per_round * sessions // 2))
                evict_samples.append((time.perf_counter() - start) * 1000)
            row[f"evict_ms_p50_{label}"] = statistics.median(evict_samples)
        rows.append(row)
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
