#!/usr/bin/env python3
"""Tool-wait hints for the ToolKV replay.

The original replay passed the *true* tool-phase duration as
``expected_resume_seconds``, i.e. an oracle.  This module provides the hint
sources used to measure how much of the oracle gain survives realistic
prediction:

* ``oracle``    -- the true wait (upper bound for ToolKV).
* ``noisy``     -- the true wait times a log-normal error, exp(N(0, sigma)).
* ``predicted`` -- an online per-tool-name estimator that only sees tool
                   latencies that have already completed (optionally warmed by
                   a held-out prior exported from TraceLab).
* ``prior_p90`` -- the held-out prior's per-tool p90 latency (static); a
                   deliberate over-estimate for heavy-tailed tools, which the
                   offline screen (predictor_screen.py) found ranks better.
* ``constant``  -- every session gets the same expected wait, so ranking falls
                   back to recompute cost alone (removes the timing signal).
* ``lgbm_*``, ``tooldist_*``, ``lgbm_tac_p90`` -- per-round quantiles exported
                   by a trained model (``--phase-quantiles``); see
                   ``QUANTILE_SOURCES``.  The full quantiles also feed
                   ``--score-mode survival``.

All waits are in replay seconds, i.e. already multiplied by ``--time-scale``.
"""

from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path

# Model modes read phase quantiles exported by train_latency_model.py and
# train_latency_variants.py; each mode maps to a source key in that file.
# "lgbm" uses every feature including session history, "tooldist" only the
# tool name, "lgbm_tac" tool name + arguments + context (no session history).
QUANTILE_SOURCES = {
    "lgbm_p50": "lgbm",
    "lgbm_p90": "lgbm",
    "lgbm_p95": "lgbm",
    "tooldist_p50": "tool_empirical",
    "tooldist_p90": "tool_empirical",
    "lgbm_tac_p90": "lgbm_tac",
}
QUANTILE_TARGETS = {
    "lgbm_p50": 0.5,
    "lgbm_p90": 0.9,
    "lgbm_p95": 0.95,
    "tooldist_p50": 0.5,
    "tooldist_p90": 0.9,
    "lgbm_tac_p90": 0.9,
}
QUANTILE_MODES = tuple(QUANTILE_SOURCES)
HINT_MODES = ("oracle", "noisy", "predicted", "prior_p90", "constant", *QUANTILE_MODES)


def tool_latency_s(tool: dict) -> float:
    emitted = float(tool.get("emitted_offset_ms") or 0.0)
    result = float(tool.get("result_offset_ms") or emitted)
    return max(result - emitted, 0.0) / 1000.0


def phase_wait_s(tools: list[dict]) -> float:
    """True tool-phase wait: the latest tool result, measured from phase start."""
    return max(float(tool.get("result_offset_ms") or 0.0) for tool in tools) / 1000.0


class ToolLatencyPredictor:
    """Online geometric-mean latency estimate per tool name.

    The estimate for a tool is a log-space mean that blends a prior (from a
    held-out trace, weight ``prior_weight`` pseudo-observations) with the
    latencies observed so far in this replay.  Unknown tools fall back to the
    global log-mean and then to ``default_s``.  A phase with parallel tools
    resumes when its slowest tool returns, so the phase estimate is
    ``max(emitted_offset + predicted latency)``.
    """

    def __init__(
        self,
        *,
        prior: dict | None = None,
        prior_weight: float = 5.0,
        default_s: float = 10.0,
        floor_s: float = 0.01,
    ) -> None:
        self.prior_weight = prior_weight
        self.default_s = default_s
        self.floor_s = floor_s
        self._prior_log_mean: dict[str, float] = {}
        self._global_prior_log_mean: float | None = None
        if prior:
            for name, stats in prior.get("tools", {}).items():
                self._prior_log_mean[name] = float(stats["log_mean"])
            if prior.get("global") is not None:
                self._global_prior_log_mean = float(prior["global"]["log_mean"])
        self._sum_log: dict[str, float] = defaultdict(float)
        self._count: dict[str, int] = defaultdict(int)
        self._global_sum_log = 0.0
        self._global_count = 0

    @classmethod
    def from_file(cls, path: Path | None, **kwargs) -> ToolLatencyPredictor:
        prior = json.loads(Path(path).read_text()) if path else None
        return cls(prior=prior, **kwargs)

    def _log(self, seconds: float) -> float:
        return math.log(max(seconds, self.floor_s))

    def _global_log_mean(self) -> float | None:
        if self._global_prior_log_mean is None and self._global_count == 0:
            return None
        weight = self.prior_weight if self._global_prior_log_mean is not None else 0.0
        prior = self._global_prior_log_mean or 0.0
        return (weight * prior + self._global_sum_log) / (weight + self._global_count)

    def predict_tool_s(self, tool_name: str, time_scale: float = 1.0) -> float:
        count = self._count.get(tool_name, 0)
        prior = self._prior_log_mean.get(tool_name)
        if prior is None and count == 0:
            fallback = self._global_log_mean()
            if fallback is None:
                return self.default_s * time_scale
            return math.exp(fallback) * time_scale
        weight = self.prior_weight if prior is not None else 0.0
        log_mean = (weight * (prior or 0.0) + self._sum_log[tool_name]) / (
            weight + count
        )
        return math.exp(log_mean) * time_scale

    def predict_phase_s(self, tools: list[dict], time_scale: float = 1.0) -> float:
        # Emission offsets are known once the LLM has streamed its tool calls.
        return max(
            float(tool.get("emitted_offset_ms") or 0.0) / 1000.0 * time_scale
            + self.predict_tool_s(str(tool.get("tool_name")), time_scale)
            for tool in tools
        )

    def observe(self, tool_name: str, latency_s_unscaled: float) -> None:
        value = self._log(latency_s_unscaled)
        self._sum_log[tool_name] += value
        self._count[tool_name] += 1
        self._global_sum_log += value
        self._global_count += 1


class HintSource:
    """Produces ``expected_resume_seconds`` for one replay run."""

    def __init__(
        self,
        mode: str,
        *,
        seed: int,
        time_scale: float,
        noise_sigma: float = 1.0,
        constant_s: float = 10.0,
        prior_path: Path | None = None,
        phase_quantiles_path: Path | None = None,
    ) -> None:
        if mode not in HINT_MODES:
            raise ValueError(f"unknown hint mode {mode!r}")
        self.mode = mode
        self.time_scale = time_scale
        self.noise_sigma = noise_sigma
        self.constant_s = constant_s
        self.rng = random.Random(seed)
        self.predictor = ToolLatencyPredictor.from_file(prior_path)
        prior = (
            json.loads(Path(prior_path).read_text()) if prior_path else {"tools": {}}
        )
        self.prior_p90 = {
            name: float(stats["p90_s"]) for name, stats in prior["tools"].items()
        }
        if mode == "prior_p90" and not self.prior_p90:
            raise ValueError("--hint-mode prior_p90 needs --latency-prior")
        values = sorted(self.prior_p90.values())
        self.prior_p90_fallback = values[len(values) // 2] if values else constant_s
        self.phase_quantiles = (
            json.loads(Path(phase_quantiles_path).read_text())
            if phase_quantiles_path
            else {}
        )
        if mode in QUANTILE_MODES and not self.phase_quantiles:
            raise ValueError(f"--hint-mode {mode} needs --phase-quantiles")

    def wait_quantiles(self, round_pk) -> list[list[float]] | None:
        """[[p, seconds], ...] for the round's tool phase, in replay seconds."""
        if self.mode not in QUANTILE_MODES:
            return None
        knots = self.phase_quantiles[str(round_pk)][QUANTILE_SOURCES[self.mode]]
        return [[p, max(seconds, 0.001) * self.time_scale] for p, seconds in knots]

    def expected_wait_s(self, tools: list[dict], round_pk=None) -> float:
        true_wait = phase_wait_s(tools) * self.time_scale
        if self.mode == "oracle":
            value = true_wait
        elif self.mode == "noisy":
            value = true_wait * math.exp(self.rng.gauss(0.0, self.noise_sigma))
        elif self.mode == "predicted":
            value = self.predictor.predict_phase_s(tools, self.time_scale)
        elif self.mode in QUANTILE_MODES:
            target = QUANTILE_TARGETS[self.mode]
            value = next(
                s for p, s in self.wait_quantiles(round_pk) if abs(p - target) < 1e-9
            )
        elif self.mode == "prior_p90":
            value = max(
                float(tool.get("emitted_offset_ms") or 0.0) / 1000.0 * self.time_scale
                + max(
                    self.prior_p90.get(
                        str(tool.get("tool_name")), self.prior_p90_fallback
                    ),
                    0.01,
                )
                * self.time_scale
                for tool in tools
            )
        else:
            value = self.constant_s * self.time_scale
        return max(value, 0.001)

    def observe_phase(self, tools: list[dict]) -> None:
        """Feed completed tool latencies back (only used by ``predicted``)."""
        for tool in tools:
            self.predictor.observe(str(tool.get("tool_name")), tool_latency_s(tool))


def expected_remaining_wait(quantiles, elapsed: float) -> float:
    """Mirror of the server's session_ref_tracker.expected_remaining_wait for the offline sim."""
    xs = [0.0] + [seconds for _, seconds in quantiles]
    survival = [1.0] + [1.0 - p for p, _ in quantiles]
    tail_s = survival[-1]
    if len(xs) >= 3 and survival[-2] > tail_s > 0:
        theta = max(xs[-1] - xs[-2], 1e-3) / math.log(survival[-2] / tail_s)
    else:
        theta = max(xs[-1], 1e-3)
    if elapsed >= xs[-1]:
        return theta
    area, s_now = tail_s * theta, tail_s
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


def log_error(predicted_s: float, true_s: float) -> float:
    """Signed log-ratio error; 0 is perfect, +0.69 is a 2x over-estimate."""
    return math.log(max(predicted_s, 1e-3) / max(true_s, 1e-3))
