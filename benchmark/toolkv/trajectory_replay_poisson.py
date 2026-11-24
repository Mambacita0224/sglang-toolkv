#!/usr/bin/env python3
"""Run the trajectory replay with open-loop Poisson session arrivals.

This is a thin wrapper around ``trajectory_replay.py``.  It leaves the
existing replay implementation unchanged while replacing its uniform burst
arrival plan with cumulative exponential inter-arrival times.
"""

from __future__ import annotations

import argparse
import asyncio
import random
import sys

import trajectory_replay


def poisson_arrival_plan(
    count: int, *, seed: int, mean_interarrival_s: float
) -> list[tuple[int, float]]:
    """Return shuffled sessions with cumulative exponential arrival times."""
    if mean_interarrival_s <= 0:
        raise ValueError("mean_interarrival_s must be positive")

    rng = random.Random(seed)
    order = list(range(count))
    rng.shuffle(order)

    offsets = []
    arrival_s = 0.0
    for position in range(count):
        if position:
            arrival_s += rng.expovariate(1.0 / mean_interarrival_s)
        offsets.append(arrival_s)
    return list(zip(order, offsets))


def main() -> None:
    wrapper_parser = argparse.ArgumentParser(add_help=False)
    wrapper_parser.add_argument(
        "--poisson-mean-interarrival-s", required=True, type=float
    )
    wrapper_args, replay_argv = wrapper_parser.parse_known_args()
    if wrapper_args.poisson_mean_interarrival_s <= 0:
        wrapper_parser.error("--poisson-mean-interarrival-s must be positive")

    # Let the existing parser own every standard replay argument.
    sys.argv = [sys.argv[0], *replay_argv]
    args = trajectory_replay.parse_args()
    args.poisson_mean_interarrival_s = wrapper_args.poisson_mean_interarrival_s
    args.arrival_process = "poisson"

    trajectory_replay.arrival_plan = lambda count, *, seed, stagger_s: (
        poisson_arrival_plan(
            count,
            seed=seed,
            mean_interarrival_s=wrapper_args.poisson_mean_interarrival_s,
        )
    )
    asyncio.run(trajectory_replay.run(args))


if __name__ == "__main__":
    main()
