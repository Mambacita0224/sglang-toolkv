#!/usr/bin/env python3
"""CPU-only KV-retention simulator for the TraceLab trajectory replay.

Replays the request timeline recorded by one GPU run (fixed timing, so policy
does not feed back into latency) against a token-capacity cache and compares
eviction policies, including Belady's offline optimum as an upper bound.

Model: replay content is session-private, so each session's cached KV is a
single chain evicted tail-first (as radix leaves are).  A running request's
chain is locked; a round allocates prompt + output tokens at its start.  The
divergent branch left behind when the next prompt keeps only part of the
previous output is freed immediately, which slightly flatters every policy.

    python offline_sim.py ../../toolkv_trajectory_benchmark_results_30.json \
        --timing-from stock_lru --capacity 422087 --capacity 200000
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from latency_predictor import expected_remaining_wait

POLICIES = (
    "lru",
    "session_lru",
    "toolkv_r_only",
    "toolkv_oracle",
    "toolkv_flat",
    "toolkv_remaining",
    "toolkv_survival",
    "belady",
)
SCOPES = ("all_rounds", "all_resumes", "long_tool_resumes")


def load_timeline(path: Path, timing_from: str | None) -> tuple[list[dict], int]:
    data = json.loads(path.read_text())
    if "results" in data:
        result = data["results"][timing_from or next(iter(data["results"]))]
    else:
        result = data
    capacity = int(result["server_info"]["max_total_num_tokens"])
    return [_session_timeline(session) for session in result["sessions"]], capacity


def _session_timeline(session: dict) -> dict:
    """Use recorded wall times when present, else rebuild them from latencies."""
    rounds = []
    clock = float(session.get("start_offset_s") or 0.0)
    for row in session["rounds"]:
        phase = row["preceding_tool_phase"]
        if phase and "request_start_s" not in row:
            clock += phase["actual_wait_s"]
        start = row.get("request_start_s", clock)
        end = row.get("request_end_s", start + row["latency_s"])
        clock = end
        rounds.append(
            {
                "start": start,
                "end": end,
                "prefix": row["planned_prefix_tokens"],
                "prompt": row["prompt_tokens"],
                "total": row["prompt_tokens"] + row["decode_tokens"],
                "resume": phase is not None,
                "long": bool(phase and phase["is_long_pause"] and not phase["has_human_tool"]),
                "wait_s": phase["planned_wait_s"] if phase else None,
            }
        )
    terminal = session.get("terminal_tool_phase")
    close = session.get("close_s") or clock + (terminal["actual_wait_s"] if terminal else 0.0)
    return {"rounds": rounds, "close": close}


class Cache:
    def __init__(self, sessions: list[dict], capacity: int, policy: str) -> None:
        self.sessions = sessions
        self.capacity = capacity
        self.policy = policy
        self.length = [0] * len(sessions)
        self.locked = [False] * len(sessions)
        self.closed = [False] * len(sessions)
        self.last_use = [0.0] * len(sessions)
        self.next_round = [0] * len(sessions)
        self.wait_since = [None] * len(sessions)
        self.overflow_tokens = 0

    def used(self) -> int:
        return sum(self.length)

    def _victim_key(self, index: int, now: float) -> tuple:
        """Smaller key is evicted first."""
        if self.closed[index]:
            return (0, self.last_use[index])
        if self.policy == "lru":
            return (1, self.last_use[index])
        if self.policy == "session_lru":
            return (1, self.last_use[index])
        upcoming = self._upcoming(index)
        if upcoming is None:
            # Terminal tool phase: the replay sends no hint, and Belady knows it is dead.
            return (1, -math.inf, self.last_use[index])
        if self.policy.startswith("toolkv"):
            return (1, self._toolkv_score(index, upcoming, now), self.last_use[index])
        # Belady: tokens past the next prompt's reusable prefix are dead; then
        # evict the session whose next request is farthest away.
        return (1, -upcoming["start"])

    def _toolkv_score(self, index: int, upcoming: dict, now: float) -> float:
        """Oracle-hint score variants; R is the hinted full sequence length, as in the replay."""
        recompute = self.sessions[index]["rounds"][self.next_round[index] - 1]["total"]
        wait = max(upcoming["wait_s"] or 0.001, 0.001)
        elapsed = max(now - (self.wait_since[index] or now), 0.0)
        if self.policy == "toolkv_oracle":
            return recompute / wait * math.exp(-elapsed / wait)
        if self.policy == "toolkv_flat":
            return recompute / wait
        if self.policy == "toolkv_remaining":
            return recompute / max(wait - elapsed, 0.05 * wait)
        if self.policy == "toolkv_survival":
            quantiles = upcoming.get("wait_quantiles")
            if not quantiles:
                return recompute / wait
            return recompute / max(expected_remaining_wait(quantiles, elapsed), 1e-3)
        return float(recompute)  # toolkv_r_only: drops the timing signal

    def _upcoming(self, index: int) -> dict | None:
        rounds = self.sessions[index]["rounds"]
        position = self.next_round[index]
        return rounds[position] if position < len(rounds) else None

    def _evictable(self, index: int) -> int:
        upcoming = self._upcoming(index)
        if self.policy != "belady" or self.closed[index] or upcoming is None:
            return self.length[index]
        dead = max(self.length[index] - upcoming["prefix"], 0)
        return dead if dead else self.length[index]

    def make_room(self, need: int, now: float) -> None:
        while self.capacity - self.used() < need:
            candidates = [i for i, n in enumerate(self.length) if n and not self.locked[i]]
            if not candidates:
                self.overflow_tokens += need - (self.capacity - self.used())
                return
            if self.policy == "belady":
                dead = [i for i in candidates if not self.closed[i] and self._evictable(i) < self.length[i]]
                closed = [i for i in candidates if self.closed[i]]
                pool = closed or dead or candidates
                victim = min(pool, key=lambda i: self._victim_key(i, now))
            else:
                victim = min(candidates, key=lambda i: self._victim_key(i, now))
            shortfall = need - (self.capacity - self.used())
            self.length[victim] -= min(shortfall, self._evictable(victim))

    def start(self, index: int, position: int, now: float) -> int:
        row = self.sessions[index]["rounds"][position]
        hit = min(self.length[index], row["prefix"], row["prompt"])
        self.length[index] = hit
        self.locked[index] = True
        self.wait_since[index] = None
        self.make_room(row["total"] - hit, now)
        self.length[index] = row["total"]
        self.last_use[index] = now
        return hit

    def end(self, index: int, position: int, now: float) -> None:
        self.locked[index] = False
        self.last_use[index] = now
        self.next_round[index] = position + 1
        self.wait_since[index] = now
        if position + 1 == len(self.sessions[index]["rounds"]) and self.policy == "belady":
            self.closed[index] = True

    def close(self, index: int) -> None:
        # Without session refs, stock LRU never learns that a session is done.
        self.closed[index] = self.policy != "lru"


def simulate(sessions: list[dict], capacity: int, policy: str) -> dict:
    events = []
    for index, session in enumerate(sessions):
        for position, row in enumerate(session["rounds"]):
            events.append((row["start"], 1, index, position))
            events.append((row["end"], 0, index, position))
        events.append((session["close"], 2, index, -1))
    events.sort()
    cache = Cache(sessions, capacity, policy)
    hits: dict[tuple[int, int], int] = {}
    for now, kind, index, position in events:
        if kind == 1:
            hits[(index, position)] = cache.start(index, position, now)
        elif kind == 0:
            cache.end(index, position, now)
        else:
            cache.close(index)
    summary = {}
    for scope in SCOPES:
        selected = [
            (row, hits[(i, p)])
            for i, session in enumerate(sessions)
            for p, row in enumerate(session["rounds"])
            if scope == "all_rounds" or (row["resume"] and (scope == "all_resumes" or row["long"]))
        ]
        prompt = sum(row["prompt"] for row, _ in selected)
        cached = sum(hit for _, hit in selected)
        summary[scope] = {
            "hit": cached / prompt if prompt else None,
            "recomputed": prompt - cached,
            "full_prefix": sum(hit >= row["prefix"] for row, hit in selected) / len(selected),
        }
    summary["overflow_tokens"] = cache.overflow_tokens
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--timing-from", default="stock_lru")
    parser.add_argument("--capacity", type=int, action="append", default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    sessions, recorded_capacity = load_timeline(args.result, args.timing_from)
    output = {}
    lines = [
        "| capacity | policy | hit (all rounds) | hit (all resumes) | hit (long resumes) "
        "| recomputed (long) | full-prefix (long) | overflow |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for capacity in args.capacity or [recorded_capacity]:
        for policy in POLICIES:
            result = simulate(sessions, capacity, policy)
            output[f"{capacity}:{policy}"] = result
            lines.append(
                f"| {capacity:,} | {policy} | {100 * result['all_rounds']['hit']:.2f}% | "
                f"{100 * result['all_resumes']['hit']:.2f}% | "
                f"{100 * result['long_tool_resumes']['hit']:.2f}% | "
                f"{result['long_tool_resumes']['recomputed']:,} | "
                f"{100 * result['long_tool_resumes']['full_prefix']:.2f}% | "
                f"{result['overflow_tokens']:,} |"
            )
    print("\n".join(lines))
    if args.output:
        args.output.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
