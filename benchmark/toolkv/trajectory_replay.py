#!/usr/bin/env python3
"""Replay complete multi-round TraceLab sessions against an SGLang server."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import statistics
import time
from pathlib import Path

import aiohttp
from transformers import AutoTokenizer

from latency_predictor import HINT_MODES, HintSource, log_error
from replay import generate, json_request, percentile


def synthetic_tokens(
    tokenizer,
    label: str,
    length: int,
    *,
    forbidden_first: int | None = None,
) -> list[int]:
    """Return deterministic valid token ids without cross-round text sharing."""
    if length <= 0:
        return []
    lower = 1000
    upper = int(tokenizer.vocab_size) - 1
    span = upper - lower + 1
    if span <= 0:
        raise ValueError(f"tokenizer vocabulary is unexpectedly small: {upper + 1}")
    digest = hashlib.sha256(label.encode()).digest()
    base = int.from_bytes(digest[:8], "big") % span
    step = 7919
    tokens = [lower + ((base + index * step) % span) for index in range(length)]
    if forbidden_first is not None and tokens[0] == forbidden_first:
        tokens[0] = lower + ((tokens[0] - lower + 1) % span)
    return tokens


SHARED_PREFIX_MODES = ("none", "model", "provider")


def shared_prefix_key(trajectory: dict, mode: str) -> str | None:
    if mode == "model":
        return f"{trajectory['provider']}/{trajectory['model']}"
    if mode == "provider":
        return str(trajectory["provider"])
    return None


def build_shared_blocks(tokenizer, trajectories: list[dict], mode: str) -> dict[str, list[int]]:
    """One synthetic system-prompt block per group, long enough for every member.

    TraceLab's first-round ``prefix_tokens`` is the provider cache hit on that
    session's opening prompt, i.e. content shared with earlier sessions (the
    agent's system prompt and tool schemas); a group's sessions reuse the first
    ``prefix_tokens`` of the same block.
    """
    lengths: dict[str, int] = {}
    for trajectory in trajectories:
        key = shared_prefix_key(trajectory, mode)
        if key is None:
            continue
        first = int(trajectory["rounds"][0]["prefix_tokens"] or 0)
        lengths[key] = max(lengths.get(key, 0), first)
    return {
        key: synthetic_tokens(tokenizer, f"shared-prefix={key}", length)
        for key, length in lengths.items()
        if length > 0
    }


def build_initial_prompt(tokenizer, session_index, round_row, shared_block):
    total_len = int(round_row["input_tokens_total"] or 0)
    shared_len = min(int(round_row["prefix_tokens"] or 0), total_len, len(shared_block or []))
    label = f"session={session_index};round={round_row['session_position']};initial"
    if shared_len == 0:
        return synthetic_tokens(tokenizer, label, total_len), 0
    shared = shared_block[:shared_len]
    forbidden = shared_block[shared_len] if shared_len < len(shared_block) else None
    private = synthetic_tokens(
        tokenizer, label, total_len - shared_len, forbidden_first=forbidden
    )
    return shared + private, shared_len


def build_prompt(tokenizer, session_index, round_row, previous_full):
    prefix_len = int(round_row["prefix_tokens"] or 0)
    append_len = int(round_row["newly_append_tokens"] or 0)
    total_len = int(round_row["input_tokens_total"] or 0)
    if prefix_len + append_len != total_len:
        raise ValueError(
            f"round {round_row['round_pk']}: prefix + append != total input"
        )
    if previous_full is None:
        return synthetic_tokens(
            tokenizer,
            f"session={session_index};round={round_row['session_position']};initial",
            total_len,
        )
    if prefix_len > len(previous_full):
        raise ValueError(
            f"round {round_row['round_pk']}: prefix {prefix_len} exceeds previous "
            f"context {len(previous_full)}"
        )
    prefix = previous_full[:prefix_len]
    forbidden = previous_full[prefix_len] if prefix_len < len(previous_full) else None
    append = synthetic_tokens(
        tokenizer,
        f"session={session_index};round={round_row['session_position']};append",
        append_len,
        forbidden_first=forbidden,
    )
    prompt = prefix + append
    if len(prompt) != total_len:
        raise AssertionError("constructed prompt has the wrong token length")
    return prompt


async def simulate_tool_phase(tools: list[dict], time_scale: float) -> dict:
    phase_start = time.perf_counter()

    async def simulate_one(tool: dict) -> dict:
        emitted_ms = float(tool["emitted_offset_ms"] or 0.0)
        result_ms = float(tool["result_offset_ms"] or emitted_ms)
        await asyncio.sleep(max(emitted_ms, 0.0) / 1000.0 * time_scale)
        actual_emitted_ms = (time.perf_counter() - phase_start) * 1000.0
        await asyncio.sleep(max(result_ms - emitted_ms, 0.0) / 1000.0 * time_scale)
        actual_result_ms = (time.perf_counter() - phase_start) * 1000.0
        return {
            "tool_index": tool["tool_index"],
            "tool_name": tool["tool_name"],
            "planned_emitted_offset_ms": emitted_ms * time_scale,
            "planned_result_offset_ms": result_ms * time_scale,
            "actual_emitted_offset_ms": actual_emitted_ms,
            "actual_result_offset_ms": actual_result_ms,
        }

    completed = await asyncio.gather(*(simulate_one(tool) for tool in tools))
    return {
        "actual_phase_s": time.perf_counter() - phase_start,
        "tools": completed,
    }


async def set_retention_hint(http, args, session_id, wait_s, recompute_tokens, quantiles=None):
    await json_request(
        http,
        "POST",
        args.base_url + "/update_session_retention",
        {
            "session_id": session_id,
            "expected_resume_seconds": max(wait_s, 0.001),
            "recompute_tokens": recompute_tokens,
            "score_mode": args.score_mode,
            **({"resume_quantiles": quantiles} if quantiles else {}),
        },
    )


async def clear_retention_hint(http, args, session_id):
    await json_request(
        http,
        "POST",
        args.base_url + "/update_session_retention",
        {"session_id": session_id},
    )


async def run_trajectory(
    http,
    tokenizer,
    args,
    server_info,
    index,
    trajectory,
    *,
    hints,
    run_start,
    shared_blocks,
):
    session_id = f"toolkv-trajectory-{args.policy}-s{args.seed}-{index:02d}"
    previous_full = None
    shared_block = shared_blocks.get(shared_prefix_key(trajectory, args.shared_prefix))
    rows = []
    preceding_phase = None
    terminal_tool_phase = None
    common_sampling = {
        "temperature": 0,
        "ignore_eos": True,
    }

    for round_row in trajectory["rounds"]:
        shared_len = 0
        if previous_full is None and shared_block:
            prompt, shared_len = build_initial_prompt(
                tokenizer, index, round_row, shared_block
            )
        else:
            prompt = build_prompt(tokenizer, index, round_row, previous_full)
        decode_tokens = max(int(round_row["output_tokens"] or 0), 1)
        request_start_s = time.perf_counter() - run_start
        generated = await generate(
            http,
            args.base_url,
            {
                "input_ids": prompt,
                "session_id": session_id,
                "stream": True,
                "sampling_params": {
                    **common_sampling,
                    "max_new_tokens": decode_tokens,
                },
            },
            server_info.get("incremental_streaming_output", False),
        )
        output_ids = generated["output_ids"]
        if len(output_ids) != decode_tokens:
            raise RuntimeError(
                f"round {round_row['round_pk']}: expected {decode_tokens} output "
                f"tokens, got {len(output_ids)}"
            )
        meta = generated["meta_info"]
        prompt_tokens = int(meta["prompt_tokens"])
        cached_tokens = int(meta.get("cached_tokens", 0))
        rows.append(
            {
                "session_index": index,
                "session_id": session_id,
                "source_session_id": trajectory["session_id"],
                "round_pk": round_row["round_pk"],
                "session_position": round_row["session_position"],
                "round_index": round_row["round_index"],
                "policy": args.policy,
                "hint_mode": args.hint_mode,
                "score_mode": args.score_mode,
                "seed": args.seed,
                "request_start_s": request_start_s,
                "request_end_s": time.perf_counter() - run_start,
                "prompt_tokens": prompt_tokens,
                "planned_prefix_tokens": int(round_row["prefix_tokens"] or 0),
                "shared_prefix_tokens": shared_len,
                "append_tokens": int(round_row["newly_append_tokens"] or 0),
                "decode_tokens": decode_tokens,
                "cached_tokens": cached_tokens,
                "recomputed_tokens": prompt_tokens - cached_tokens,
                "ttft_s": generated["ttft_s"],
                "latency_s": generated["latency_s"],
                "output_sha256": hashlib.sha256(
                    json.dumps(output_ids).encode()
                ).hexdigest(),
                "preceding_tool_phase": preceding_phase,
            }
        )
        previous_full = prompt + output_ids

        tools = round_row["tools"]
        preceding_phase = None
        if tools:
            planned_wait_s = max(
                float(tool["result_offset_ms"] or 0.0) for tool in tools
            ) / 1000.0 * args.time_scale
            should_hint = args.policy == "toolkv" and round_row["has_next_round"]
            hinted_wait_s = None
            if should_hint:
                hinted_wait_s = hints.expected_wait_s(tools, round_row["round_pk"])
                await set_retention_hint(
                    http,
                    args,
                    session_id,
                    hinted_wait_s,
                    len(previous_full),
                    hints.wait_quantiles(round_row["round_pk"]),
                )
            phase_start_s = time.perf_counter() - run_start
            phase = await simulate_tool_phase(tools, args.time_scale)
            if should_hint:
                await clear_retention_hint(http, args, session_id)
            hints.observe_phase(tools)
            source_span_ms = round_row["tool_phase"]["span_ms"]
            phase_record = {
                "source_span_s": (
                    float(source_span_ms) / 1000.0
                    if source_span_ms is not None
                    else None
                ),
                "planned_wait_s": planned_wait_s,
                "hinted_wait_s": hinted_wait_s,
                "hint_log_error": (
                    log_error(hinted_wait_s, planned_wait_s)
                    if hinted_wait_s is not None
                    else None
                ),
                "phase_start_s": phase_start_s,
                "actual_wait_s": phase["actual_phase_s"],
                "tool_count": len(tools),
                "has_human_tool": round_row["tool_phase"]["has_human_tool"],
                "is_long_pause": round_row["tool_phase"]["is_long_pause"],
                "tools": phase["tools"],
            }
            if round_row["has_next_round"]:
                preceding_phase = phase_record
            else:
                terminal_tool_phase = phase_record

    close_s = time.perf_counter() - run_start
    try:
        await json_request(
            http,
            "POST",
            args.base_url + "/close_session",
            {"session_id": session_id},
        )
    except Exception as exc:
        rows[-1]["close_error"] = repr(exc)
    return {
        "session_id": session_id,
        "source_session_id": trajectory["session_id"],
        "close_s": close_s,
        "rounds": rows,
        "terminal_tool_phase": terminal_tool_phase,
    }


def summarize(rounds: list[dict]) -> dict:
    groups = {
        "all_rounds": rounds,
        "all_resumes": [row for row in rounds if row["preceding_tool_phase"]],
        "long_tool_resumes": [
            row
            for row in rounds
            if row["preceding_tool_phase"]
            and row["preceding_tool_phase"]["is_long_pause"]
            and not row["preceding_tool_phase"]["has_human_tool"]
        ],
    }
    result = {}
    for name, selected in groups.items():
        prompt_tokens = sum(row["prompt_tokens"] for row in selected)
        planned_prefix = sum(row["planned_prefix_tokens"] for row in selected)
        cached = sum(row["cached_tokens"] for row in selected)
        ttfts = [row["ttft_s"] for row in selected]
        result[name] = {
            "rounds": len(selected),
            "prompt_tokens": prompt_tokens,
            "planned_prefix_tokens": planned_prefix,
            "cached_tokens": cached,
            "recomputed_tokens": sum(row["recomputed_tokens"] for row in selected),
            "cache_hit_ratio": cached / prompt_tokens if prompt_tokens else None,
            "planned_prefix_survival_ratio": (
                sum(min(row["cached_tokens"], row["planned_prefix_tokens"]) for row in selected)
                / planned_prefix
                if planned_prefix
                else None
            ),
            "full_planned_prefix_survival_rate": (
                sum(
                    row["cached_tokens"] >= row["planned_prefix_tokens"]
                    for row in selected
                )
                / len(selected)
                if selected
                else None
            ),
            "ttft_mean_s": statistics.mean(ttfts) if ttfts else None,
            "ttft_p50_s": percentile(ttfts, 0.50),
            "ttft_p95_s": percentile(ttfts, 0.95),
        }
    first_rounds = [row for row in rounds if row["session_position"] == 0]
    shared = sum(row.get("shared_prefix_tokens", 0) for row in first_rounds)
    result["shared_prefix"] = {
        "first_rounds": len(first_rounds),
        "shared_tokens": shared,
        "first_round_cached_tokens": sum(row["cached_tokens"] for row in first_rounds),
    }
    errors = [
        abs(row["preceding_tool_phase"]["hint_log_error"])
        for row in groups["all_resumes"]
        if row["preceding_tool_phase"]["hint_log_error"] is not None
    ]
    result["hint_quality"] = {
        "hinted_resumes": len(errors),
        "mean_abs_log_error": statistics.mean(errors) if errors else None,
        "within_2x_rate": (
            sum(error <= 0.6931 for error in errors) / len(errors) if errors else None
        ),
    }
    return result


def arrival_plan(count: int, *, seed: int, stagger_s: float) -> list[tuple[int, float]]:
    """Seed 0 with no stagger reproduces the original all-at-once, in-order launch."""
    order = list(range(count))
    if seed == 0 and stagger_s == 0:
        return [(index, 0.0) for index in order]
    rng = random.Random(seed)
    rng.shuffle(order)
    offsets = sorted(rng.uniform(0.0, stagger_s) for _ in order)
    return list(zip(order, offsets))


async def run(args):
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer)
    trace = json.loads(args.trace.read_text())
    trajectories = trace["sessions"]
    timeout = aiohttp.ClientTimeout(total=args.timeout)
    # SGLang/uvicorn may close an idle keep-alive connection while other long
    # streaming generations are still active.  At high replay concurrency,
    # reusing that stale socket surfaces as ServerDisconnectedError before a
    # response is received.  A fresh local connection per request avoids that
    # transport artifact without changing request concurrency or server policy.
    connector = aiohttp.TCPConnector(force_close=True, limit=0)
    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as http:
        server_info = await json_request(http, "GET", args.base_url + "/server_info")
        semaphore = asyncio.Semaphore(args.max_active_sessions)
        hints = HintSource(
            args.hint_mode,
            seed=args.seed,
            time_scale=args.time_scale,
            noise_sigma=args.noise_sigma,
            constant_s=args.constant_wait_s,
            prior_path=args.latency_prior,
            phase_quantiles_path=args.phase_quantiles,
        )
        plan = arrival_plan(
            len(trajectories), seed=args.seed, stagger_s=args.arrival_stagger_s
        )
        shared_blocks = build_shared_blocks(tokenizer, trajectories, args.shared_prefix)
        run_start = time.perf_counter()

        async def bounded(index, offset_s):
            await asyncio.sleep(offset_s)
            async with semaphore:
                session = await run_trajectory(
                    http,
                    tokenizer,
                    args,
                    server_info,
                    index,
                    trajectories[index],
                    hints=hints,
                    run_start=run_start,
                    shared_blocks=shared_blocks,
                )
            session["start_offset_s"] = offset_s
            return session

        sessions = await asyncio.gather(
            *(asyncio.create_task(bounded(index, offset)) for index, offset in plan)
        )
        sessions.sort(key=lambda session: session["rounds"][0]["session_index"])
    rounds = [row for session in sessions for row in session["rounds"]]
    result = {
        "configuration": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in vars(args).items()
            if key != "output"
        },
        "source_summary": trace["summary"],
        "server_info": server_info,
        "summary": summarize(rounds),
        "sessions": sessions,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], indent=2, sort_keys=True), flush=True)
    return result


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:30000")
    parser.add_argument("--tokenizer", default="Qwen/Qwen3-4B")
    parser.add_argument(
        "--policy",
        choices=("stock_lru", "lru", "tlru", "session_refs", "toolkv"),
        required=True,
    )
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--max-active-sessions", type=int, default=30)
    parser.add_argument("--time-scale", type=float, default=1.0)
    parser.add_argument("--timeout", type=float, default=3600.0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--hint-mode",
        choices=HINT_MODES,
        default="oracle",
        help="Source of expected_resume_seconds; only used by --policy toolkv.",
    )
    parser.add_argument(
        "--score-mode",
        choices=("exp", "remaining", "survival"),
        default="exp",
        help="Server-side ToolKV score formula sent with each hint.",
    )
    parser.add_argument(
        "--shared-prefix",
        choices=SHARED_PREFIX_MODES,
        default="none",
        help=(
            "Give sessions of the same model (or provider) one synthetic system "
            "prompt, reused up to each session's first-round prefix_tokens."
        ),
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--arrival-stagger-s",
        type=float,
        default=0.0,
        help="Spread session starts uniformly over this window (shuffled by seed).",
    )
    parser.add_argument(
        "--noise-sigma",
        type=float,
        default=1.0,
        help="Log-normal sigma for --hint-mode noisy (1.0 is about 2.7x typical error).",
    )
    parser.add_argument("--constant-wait-s", type=float, default=10.0)
    parser.add_argument(
        "--latency-prior",
        type=Path,
        default=None,
        help="Held-out per-tool latency prior from export_latency_prior.py.",
    )
    parser.add_argument(
        "--phase-quantiles",
        type=Path,
        default=None,
        help="Per-round wait quantiles from train_latency_model.py (lgbm_*/tooldist_* modes).",
    )
    args = parser.parse_args()
    if args.score_mode == "survival" and args.policy == "toolkv":
        if args.hint_mode not in ("lgbm_p50", "lgbm_p90", "tooldist_p50", "tooldist_p90"):
            parser.error("--score-mode survival needs a quantile hint mode")
    args.base_url = args.base_url.rstrip("/")
    if args.time_scale <= 0:
        parser.error("--time-scale must be positive")
    return args


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
