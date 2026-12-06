"""Session ref tracking for UnifiedRadixCache (``--enable-session-radix-cache``):
tag each request's KV by session_id for each tree component; ``release_radix_session``
(close) releases a session's tagged reference.
"""

from __future__ import annotations

import logging
import math
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from sglang.srt.environ import envs
from sglang.srt.mem_cache.unified_cache.unified_tree_core_interface import NodeId

if TYPE_CHECKING:
    from sglang.srt.managers.schedule_batch import Req
    from sglang.srt.mem_cache.unified_cache.components.base import (
        TreeComponent,
    )
    from sglang.srt.mem_cache.unified_cache.unified_tree_core import UnifiedTreeCore

logger = logging.getLogger(__name__)

# Bounded guard against a request finishing after close. If a session id falls
# out of this LRU after 8192 later closes, an extremely late finish can tag
# again; explicit register_session clears the tombstone for intentional id reuse.
_CLOSED_SESSION_TOMBSTONE_LIMIT = 8192
SCORE_MODES = ("exp", "remaining", "survival")


def expected_remaining_wait(
    quantiles: tuple[tuple[float, float], ...], elapsed: float
) -> float:
    """E[T - elapsed | T > elapsed] for a wait T given as (probability, seconds) knots.

    The CDF is piecewise linear through (0, 0) and the knots, with an
    exponential tail past the last knot fitted to the last two knots, so a
    heavy-tailed tool's expected remaining wait grows as it stays outstanding.
    """
    xs = [0.0] + [seconds for _, seconds in quantiles]
    survival = [1.0] + [1.0 - p for p, _ in quantiles]
    tail_s = survival[-1]
    if len(xs) >= 3 and survival[-2] > tail_s > 0:
        theta = max(xs[-1] - xs[-2], 1e-3) / math.log(survival[-2] / tail_s)
    else:
        theta = max(xs[-1], 1e-3)
    if elapsed >= xs[-1]:
        return theta
    area = tail_s * theta
    s_now = tail_s
    for k in range(len(xs) - 1, 0, -1):
        left, right = xs[k - 1], xs[k]
        if right <= elapsed:
            break
        start = max(left, elapsed)
        width = right - left
        s_start = (
            survival[k - 1] + (survival[k] - survival[k - 1]) * (start - left) / width
            if width > 0
            else survival[k]
        )
        area += (s_start + survival[k]) * (right - start) / 2
        s_now = s_start
    return area / max(s_now, 1e-9)


def validate_resume_quantiles(
    quantiles: Optional[list[list[float]]],
) -> tuple[tuple[float, float], ...]:
    """Knots must be strictly increasing in probability within (0, 1) and non-decreasing in seconds."""
    if not quantiles:
        return ()
    knots = tuple((float(p), float(seconds)) for p, seconds in quantiles)
    probabilities = [p for p, _ in knots]
    seconds = [s for _, s in knots]
    if not all(0.0 < p < 1.0 for p in probabilities):
        raise ValueError("resume_quantiles probabilities must lie in (0, 1)")
    if any(b <= a for a, b in zip(probabilities, probabilities[1:])):
        raise ValueError("resume_quantiles probabilities must be strictly increasing")
    if seconds[0] < 0 or any(b < a for a, b in zip(seconds, seconds[1:])):
        raise ValueError("resume_quantiles seconds must be non-negative and non-decreasing")
    return knots


@dataclass(frozen=True, kw_only=True)
class SessionRetentionHint:
    """A tool-wait retention hint supplied by the agent orchestrator.

    The score is recomputation value per expected wait second, exponentially
    decayed while the tool is outstanding.  It is recomputed when an eviction
    walk starts, so no timer or heap mutation is needed while the tool runs.
    """

    expected_resume_seconds: float
    recompute_tokens: int
    created_at: float
    score_mode: str = "exp"
    resume_quantiles: tuple[tuple[float, float], ...] = ()

    def score(self, now: float) -> float:
        elapsed = max(now - self.created_at, 0.0)
        expected = self.expected_resume_seconds
        if self.score_mode == "survival":
            remaining = expected_remaining_wait(self.resume_quantiles, elapsed)
            return self.recompute_tokens / max(remaining, 1e-3)
        if self.score_mode == "remaining":
            # Floor at 5% of the estimate so an overdue tool stays finite and
            # keeps its rank instead of overtaking every on-time session.
            return self.recompute_tokens / max(expected - elapsed, 0.05 * expected)
        return self.recompute_tokens / expected * math.exp(-elapsed / expected)


@dataclass(kw_only=True)
class UnifiedSessionRefTracker:
    """Tags radix KV by session id; ``release_radix_session`` (close) releases a
    session's tagged reference. Each component maintains its own session_ids,
    session_ref and so on."""

    components: tuple[TreeComponent, ...]
    tree_core: UnifiedTreeCore
    enable_session_radix_cache: bool

    def __post_init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._closed_session_ids: OrderedDict[str, None] = OrderedDict()
        self._session_incarnation_counter: int = 0
        self._session_generations: dict[str, int] = {}
        self._retention_hints: dict[str, SessionRetentionHint] = {}
        for component in self.components:
            component.reset_session_state()

    def session_id_for_req(self, req: Req) -> Optional[str]:
        session_id = req.session_id
        if session_id is None and req.session is not None:
            session_id = req.session.session_id
        return session_id

    def register_session_ref(self, req: Req, leaf: NodeId) -> None:
        """Register the leaf a finished request's insert ended on with each
        component; the request's lock sits on a different node."""
        if not self.enable_session_radix_cache:
            return

        session = req.session
        if session is not None and session.streaming:
            return

        session_id = self.session_id_for_req(req)
        if session_id is None or session_id in self._closed_session_ids:
            return

        current_generation = self._session_generations.get(session_id)
        if current_generation is None or req.session_generation != current_generation:
            logger.warning("register_session_ref called for stale request; Skip it.")
            return

        node = self.tree_core.node_by_id(leaf)
        if node is self.tree_core.root_node:
            return

        for component in self.components:
            component_leaf = component.resolve_session_leaf(req, node)
            component.register_session_leaf(session_id, component_leaf)

    def _remember_closed_session(self, session_id: str) -> None:
        self._closed_session_ids[session_id] = None
        self._closed_session_ids.move_to_end(session_id)
        while len(self._closed_session_ids) > _CLOSED_SESSION_TOMBSTONE_LIMIT:
            self._closed_session_ids.popitem(last=False)

    def open_radix_session(self, session_id: str) -> Optional[int]:
        self._closed_session_ids.pop(session_id, None)
        self._session_incarnation_counter += 1
        self._session_generations[session_id] = self._session_incarnation_counter
        return self._session_incarnation_counter

    def ensure_session_generation(self, session_id: str) -> int:
        generation = self._session_generations.get(session_id)
        if generation is None:
            generation = self.open_radix_session(session_id)
        return generation

    def release_radix_session(self, session_id: str) -> int:
        if not self.enable_session_radix_cache or session_id is None:
            return 0

        if session_id in self._closed_session_ids:
            return 0

        self._remember_closed_session(session_id)
        self._session_generations.pop(session_id, None)
        self._retention_hints.pop(session_id, None)

        indexed = 0
        for component in self.components:
            indexed += component.release_session(session_id)

        logger.info(
            "release_session %s: indexed %d component leaves",
            session_id,
            indexed,
        )
        return 0

    def update_retention_hint(
        self,
        session_id: str,
        expected_resume_seconds: Optional[float],
        recompute_tokens: Optional[int],
        *,
        score_mode: str = "exp",
        resume_quantiles: Optional[list[list[float]]] = None,
    ) -> None:
        """Set or clear the hint used to rank referenced session KV.

        Passing ``None`` for either value clears the hint. Unknown sessions are
        ignored so a late tool completion cannot resurrect closed-session state.
        """
        if expected_resume_seconds is None or recompute_tokens is None:
            self._retention_hints.pop(session_id, None)
            return
        if session_id not in self._session_generations:
            logger.warning("Ignoring retention hint for unknown session %s", session_id)
            return
        if expected_resume_seconds <= 0:
            raise ValueError("expected_resume_seconds must be greater than 0")
        if recompute_tokens < 0:
            raise ValueError("recompute_tokens must be non-negative")
        if score_mode not in SCORE_MODES:
            raise ValueError(f"score_mode must be one of {SCORE_MODES}")
        knots = validate_resume_quantiles(resume_quantiles)
        if score_mode == "survival" and not knots:
            raise ValueError("score_mode 'survival' needs resume_quantiles")
        self._retention_hints[session_id] = SessionRetentionHint(
            expected_resume_seconds=expected_resume_seconds,
            recompute_tokens=recompute_tokens,
            created_at=time.monotonic(),
            score_mode=score_mode,
            resume_quantiles=knots,
        )

    def build_retention_scores(self, component: TreeComponent) -> dict[object, float]:
        """Aggregate tool-aware scores over every session covering each node.

        Summation naturally accounts for shared-prefix fanout: a node useful to
        several waiting sessions receives each session's value once.
        """
        use_max = envs.SGLANG_USE_RETENTION_MAX_AGGREGATION.get()
        now = time.monotonic()
        scores: dict[object, float] = {}
        root = self.tree_core.root_node
        for session_id, leaves in component._session_leaves.items():
            hint = self._retention_hints.get(session_id)
            if hint is None:
                continue
            session_score = hint.score(now)
            visited = set()
            for leaf in leaves:
                node = leaf
                while node is not None and node is not root:
                    if node not in visited:
                        previous = scores.get(node, 0.0)
                        scores[node] = (
                            max(previous, session_score)
                            if use_max
                            else previous + session_score
                        )
                        visited.add(node)
                    node = node.parent
        return scores
