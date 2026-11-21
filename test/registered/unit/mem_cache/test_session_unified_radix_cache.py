"""Tests for session references on UnifiedRadixCache."""

from sglang.test.ci.ci_register import register_cpu_ci

register_cpu_ci(est_time=12, suite="base-a-test-cpu")

import math
import unittest
from array import array
from types import SimpleNamespace

import torch

from sglang.srt.environ import envs
from sglang.srt.mem_cache.allocator import TokenToKVPoolAllocator
from sglang.srt.mem_cache.base_prefix_cache import (
    EvictParams,
    InsertParams,
    MatchPrefixParams,
)
from sglang.srt.mem_cache.cache_init_params import CacheInitParams
from sglang.srt.mem_cache.memory_pool import MHATokenToKVPool, ReqToTokenPool
from sglang.srt.mem_cache.radix_cache import RadixKey
from sglang.srt.mem_cache.unified_cache.components import ComponentType
from sglang.srt.mem_cache.unified_cache.session_ref_tracker import (
    SessionRetentionHint,
    expected_remaining_wait,
)
from sglang.srt.mem_cache.unified_cache.unified_tree_core import UnifiedTreeCore
from sglang.srt.mem_cache.unified_radix_cache import UnifiedRadixCache
from sglang.test.test_utils import CustomTestCase
from sglang.test.tree_slots import tree_slots_of


def make_params(enable_session: bool) -> CacheInitParams:
    dtype = torch.float16
    kv_pool = MHATokenToKVPool(
        size=64,
        page_size=1,
        dtype=dtype,
        head_num=2,
        head_dim=8,
        layer_num=1,
        device="cpu",
        enable_memory_saver=False,
    )
    allocator = TokenToKVPoolAllocator(
        size=64,
        dtype=dtype,
        device="cpu",
        kvcache=kv_pool,
        need_sort=False,
    )
    req_pool = ReqToTokenPool(
        size=8,
        max_context_len=128,
        device="cpu",
        enable_memory_saver=False,
    )
    return CacheInitParams(
        disable=False,
        req_to_token_pool=req_pool,
        token_to_kv_pool_allocator=allocator,
        page_size=1,
        eviction_policy="lru",
        enable_session_radix_cache=enable_session,
        tree_slots=tree_slots_of((ComponentType.FULL,)),
    )


def insert(cache, token_ids):
    """Insert and return the tail node; the cache boundary hands back a NodeId."""
    indices = cache.token_to_kv_pool_allocator.alloc(len(token_ids))
    node_id = cache.insert(
        InsertParams(
            key=RadixKey(array("q", token_ids)),
            value=indices.to(torch.int64),
        )
    ).last_device_node
    return cache.tree_core.node_by_id(node_id)


def match_len(cache, token_ids) -> int:
    return cache.match_prefix(
        MatchPrefixParams(key=RadixKey(array("q", token_ids)))
    ).device_prefix_len


def register(cache, token_ids, session_id, generation=None):
    if generation is None:
        generation = cache.ensure_session_generation(session_id)
    leaf = cache.match_prefix(
        MatchPrefixParams(key=RadixKey(array("q", token_ids)))
    ).last_device_node
    cache.session_refs.register_session_ref(
        SimpleNamespace(
            session_id=session_id,
            session_generation=generation,
            session=None,
            origin_input_ids=array("q", token_ids),
            output_ids=array("q"),
            extra_key=None,
        ),
        leaf=leaf,
    )


class TestSessionUnifiedRadixCache(CustomTestCase):
    def setUp(self):
        self.cache = UnifiedRadixCache(make_params(enable_session=True))
        self.full = self.cache.components[ComponentType.FULL]

    def test_explicit_rust_selection_uses_python_session_semantics(self):
        with envs.SGLANG_UNIFIED_RADIX_TREE_CORE_BACKEND.override("rust"):
            cache = UnifiedRadixCache(make_params(enable_session=True))
        self.assertEqual(cache._tree_core_backend, "python")
        self.assertIsInstance(cache.tree_core, UnifiedTreeCore)
        leaf = insert(cache, [1, 2, 3, 4])
        generation = cache.open_radix_session("fallback")
        register(cache, [1, 2, 3, 4], "fallback", generation)
        full = cache.components[ComponentType.FULL]
        self.assertEqual(full.session_ref(leaf), 1)
        cache.release_radix_session("fallback")
        self.assertEqual(full.session_ref(leaf), 0)
        cache.sanity_check()

    def test_register_and_release_update_full_component_reference(self):
        leaf = insert(self.cache, [1, 2, 3, 4])
        generation = self.cache.open_radix_session("s1")

        register(self.cache, [1, 2, 3, 4], "s1", generation)
        self.assertEqual(self.full.session_ref(leaf), 1)

        self.cache.release_radix_session("s1")
        self.assertEqual(self.full.session_ref(leaf), 0)

    def test_reopen_rejects_stale_generation(self):
        leaf = insert(self.cache, [1, 2, 3, 4])
        old_generation = self.cache.open_radix_session("s1")
        self.cache.release_radix_session("s1")
        self.cache.open_radix_session("s1")

        register(self.cache, [1, 2, 3, 4], "s1", old_generation)

        self.assertEqual(self.full.session_ref(leaf), 0)

    def test_eviction_prefers_unreferenced_full_kv(self):
        referenced = insert(self.cache, [1, 2, 3, 4])
        insert(self.cache, [7, 8, 9])
        register(self.cache, [1, 2, 3, 4], "s1")

        self.cache.evict(EvictParams(num_tokens=3))

        self.assertEqual(match_len(self.cache, [7, 8, 9]), 0)
        self.assertEqual(match_len(self.cache, [1, 2, 3, 4]), 4)
        self.assertEqual(self.full.session_ref(referenced), 1)

    def test_tool_retention_hint_orders_referenced_sessions(self):
        insert(self.cache, [1, 2, 3])
        insert(self.cache, [7, 8, 9])
        register(self.cache, [1, 2, 3], "slow-low-value")
        register(self.cache, [7, 8, 9], "soon-high-value")
        self.cache.update_session_retention("slow-low-value", 30.0, 3)
        self.cache.update_session_retention("soon-high-value", 1.0, 3000)

        self.cache.evict(EvictParams(num_tokens=3))

        self.assertEqual(match_len(self.cache, [1, 2, 3]), 0)
        self.assertEqual(match_len(self.cache, [7, 8, 9]), 3)

    def test_retention_hint_clear_restores_default_ordering(self):
        insert(self.cache, [1, 2, 3])
        register(self.cache, [1, 2, 3], "s1")
        self.cache.update_session_retention("s1", 1.0, 3000)
        self.assertTrue(self.cache.session_refs._retention_hints)

        self.cache.update_session_retention("s1", None, None)

        self.assertFalse(self.cache.session_refs._retention_hints)

    def test_remaining_score_grows_toward_expected_return(self):
        exp_hint = SessionRetentionHint(
            expected_resume_seconds=10.0, recompute_tokens=1000, created_at=0.0
        )
        remaining_hint = SessionRetentionHint(
            expected_resume_seconds=10.0,
            recompute_tokens=1000,
            created_at=0.0,
            score_mode="remaining",
        )

        self.assertAlmostEqual(exp_hint.score(0.0), remaining_hint.score(0.0))
        self.assertLess(exp_hint.score(8.0), exp_hint.score(0.0))
        self.assertAlmostEqual(remaining_hint.score(8.0), 500.0)
        # Overdue tools are capped at the 5% floor instead of diverging.
        self.assertAlmostEqual(remaining_hint.score(30.0), 2000.0)

    def test_remaining_mode_keeps_session_about_to_return(self):
        insert(self.cache, [1, 2, 3])
        insert(self.cache, [7, 8, 9])
        register(self.cache, [1, 2, 3], "fresh-long-wait")
        register(self.cache, [7, 8, 9], "almost-back")
        self.cache.update_session_retention(
            "fresh-long-wait", 100.0, 3000, score_mode="remaining"
        )
        self.cache.update_session_retention(
            "almost-back", 100.0, 3000, score_mode="remaining"
        )
        tracker = self.cache.session_refs
        hint = tracker._retention_hints["almost-back"]
        tracker._retention_hints["almost-back"] = SessionRetentionHint(
            expected_resume_seconds=hint.expected_resume_seconds,
            recompute_tokens=hint.recompute_tokens,
            created_at=hint.created_at - 90.0,
            score_mode="remaining",
        )

        self.cache.evict(EvictParams(num_tokens=3))

        self.assertEqual(match_len(self.cache, [1, 2, 3]), 0)
        self.assertEqual(match_len(self.cache, [7, 8, 9]), 3)

    def test_shared_prefix_score_sums_sessions_unless_max_ablation(self):
        insert(self.cache, [1, 2, 3, 4, 5])
        insert(self.cache, [1, 2, 3, 6, 7])
        register(self.cache, [1, 2, 3, 4, 5], "a")
        register(self.cache, [1, 2, 3, 6, 7], "b")
        self.cache.update_session_retention("a", 1.0, 100)
        self.cache.update_session_retention("b", 1.0, 300)
        shared = self.cache.tree_core.node_by_id(
            self.cache.match_prefix(
                MatchPrefixParams(key=RadixKey(array("q", [1, 2, 3])))
            ).last_device_node
        )
        tracker = self.cache.session_refs

        summed = tracker.build_retention_scores(self.full)
        with envs.SGLANG_USE_RETENTION_MAX_AGGREGATION.override(True):
            maxed = tracker.build_retention_scores(self.full)

        self.assertAlmostEqual(summed[shared], 400.0, delta=1.0)
        self.assertAlmostEqual(maxed[shared], 300.0, delta=1.0)

    def test_expected_remaining_wait_tracks_tail_shape(self):
        # Exponential waits are memoryless: remaining wait stays near the mean.
        memoryless = tuple(
            (p, -10.0 * math.log(1.0 - p)) for p in (0.1, 0.25, 0.5, 0.75, 0.9)
        )
        for elapsed in (0.0, 5.0, 30.0):
            self.assertAlmostEqual(
                expected_remaining_wait(memoryless, elapsed), 10.0, delta=0.5
            )
        # Heavy-tailed waits: the longer a tool has run, the longer it will run.
        heavy = ((0.1, 0.2), (0.25, 0.5), (0.5, 2.0), (0.75, 20.0), (0.9, 120.0))
        waits = [expected_remaining_wait(heavy, t) for t in (0.0, 1.0, 5.0, 30.0)]
        self.assertEqual(waits, sorted(waits))
        self.assertGreater(waits[-1], 2 * waits[0])

    def test_survival_mode_demotes_long_outstanding_heavy_tail_session(self):
        heavy = [[0.1, 0.2], [0.25, 0.5], [0.5, 2.0], [0.75, 20.0], [0.9, 120.0]]
        insert(self.cache, [1, 2, 3])
        insert(self.cache, [7, 8, 9])
        register(self.cache, [1, 2, 3], "just-started")
        register(self.cache, [7, 8, 9], "running-long")
        for session_id in ("just-started", "running-long"):
            self.cache.update_session_retention(
                session_id, 2.0, 3000, score_mode="survival", resume_quantiles=heavy
            )
        tracker = self.cache.session_refs
        hint = tracker._retention_hints["running-long"]
        tracker._retention_hints["running-long"] = SessionRetentionHint(
            expected_resume_seconds=hint.expected_resume_seconds,
            recompute_tokens=hint.recompute_tokens,
            created_at=hint.created_at - 60.0,
            score_mode="survival",
            resume_quantiles=hint.resume_quantiles,
        )

        self.cache.evict(EvictParams(num_tokens=3))

        self.assertEqual(match_len(self.cache, [7, 8, 9]), 0)
        self.assertEqual(match_len(self.cache, [1, 2, 3]), 3)

    def test_survival_mode_requires_valid_quantiles(self):
        insert(self.cache, [1, 2, 3])
        register(self.cache, [1, 2, 3], "s1")
        with self.assertRaises(ValueError):
            self.cache.update_session_retention("s1", 1.0, 10, score_mode="survival")
        with self.assertRaises(ValueError):
            self.cache.update_session_retention(
                "s1", 1.0, 10, score_mode="survival",
                resume_quantiles=[[0.5, 2.0], [0.25, 1.0]],
            )

    def test_invalid_score_mode_is_rejected(self):
        insert(self.cache, [1, 2, 3])
        register(self.cache, [1, 2, 3], "s1")
        with self.assertRaises(ValueError):
            self.cache.update_session_retention("s1", 1.0, 10, score_mode="bogus")


if __name__ == "__main__":
    unittest.main()
