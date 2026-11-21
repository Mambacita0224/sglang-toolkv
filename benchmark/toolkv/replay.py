#!/usr/bin/env python3
"""Replay private long-context tool waits against an SGLang server."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

import aiohttp
from transformers import AutoTokenizer


async def check_response(response: aiohttp.ClientResponse) -> None:
    if response.status >= 400:
        detail = (await response.text())[:4000]
        raise RuntimeError(f"HTTP {response.status} {response.url}: {detail}")


async def json_request(http, method: str, url: str, payload: dict | None = None):
    async with http.request(method, url, json=payload) as response:
        await check_response(response)
        raw = await response.read()
        return json.loads(raw) if raw else None


async def sse_data(content):
    data = []
    async for raw in content:
        line = raw.decode("utf-8").rstrip("\r\n")
        if not line:
            if data:
                yield "\n".join(data)
                data.clear()
        elif line.startswith("data:"):
            data.append(line[5:].lstrip())
    if data:
        yield "\n".join(data)


async def generate(http, base_url: str, payload: dict, incremental: bool) -> dict:
    start = time.perf_counter()
    first_token = None
    output_ids: list[int] = []
    meta = {}
    async with http.post(base_url + "/generate", json=payload) as response:
        await check_response(response)
        async for event in sse_data(response.content):
            if event == "[DONE]":
                break
            message = json.loads(event)
            if "error" in message:
                raise RuntimeError(str(message["error"]))
            meta = message.get("meta_info") or meta
            ids = message.get("output_ids")
            if ids:
                if first_token is None:
                    first_token = time.perf_counter()
                if incremental:
                    output_ids.extend(ids)
                else:
                    output_ids = list(ids)
    end = time.perf_counter()
    if first_token is None:
        raise RuntimeError(f"Generation returned no output token: {meta}")
    return {
        "ttft_s": first_token - start,
        "latency_s": end - start,
        "output_ids": output_ids,
        "meta_info": meta,
    }


def exact_tokens(tokenizer, label: str, length: int) -> list[int]:
    seed = tokenizer.encode(label, add_special_tokens=False)
    if not seed:
        raise RuntimeError(f"Tokenizer produced no tokens for {label!r}")
    return (seed * math.ceil(length / len(seed)))[:length]


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(quantile * len(ordered)) - 1)]


def summarize(rows: list[dict]) -> dict:
    result = {}
    groups = [("all", rows)]
    if any(row.get("source_pause_s") is not None for row in rows):
        groups.extend(
            [
                ("10-30s", [row for row in rows if 10 < row["source_pause_s"] <= 30]),
                ("30-60s", [row for row in rows if 30 < row["source_pause_s"] <= 60]),
                ("1-5m", [row for row in rows if 60 < row["source_pause_s"] <= 300]),
                ("5m-1h", [row for row in rows if 300 < row["source_pause_s"] <= 3600]),
            ]
        )
    else:
        groups.extend(
            [
                ("short", [row for row in rows if row["wait_s"] <= 1.0]),
                ("long", [row for row in rows if row["wait_s"] > 1.0]),
            ]
        )
    for group, selected in groups:
        recomputed = [row["recomputed_tokens"] for row in selected]
        cached = [row["cached_tokens"] for row in selected]
        ttfts = [row["resume_ttft_s"] for row in selected]
        result[group] = {
            "sessions": len(selected),
            "cached_tokens": sum(cached),
            "recomputed_tokens": sum(recomputed),
            "cache_hit_ratio": (
                sum(cached) / sum(row["prompt_tokens"] for row in selected)
                if selected
                else None
            ),
            "full_private_history_survival_rate": (
                sum(row["cached_tokens"] >= row["private_tokens"] for row in selected)
                / len(selected)
                if selected
                else None
            ),
            "resume_ttft_p50_s": percentile(ttfts, 0.50),
            "resume_ttft_p95_s": percentile(ttfts, 0.95),
            "resume_ttft_mean_s": statistics.mean(ttfts) if ttfts else None,
        }
    return result


async def run_session(
    http, tokenizer, args, server_info, index: int, source: dict | None = None
) -> dict:
    session_id = f"toolkv-replay-{args.policy}-{index:02d}"
    source_pause_s = None if source is None else float(source["pause_seconds"])
    wait_s = (
        args.short_wait if index < args.short_sessions else args.long_wait
    ) if source is None else source_pause_s * args.time_scale
    history = exact_tokens(
        tokenizer,
        f"Private context for isolated session {index:02d}. ",
        args.private_tokens,
    )
    common_sampling = {
        "temperature": 0,
        "ignore_eos": True,
        "max_new_tokens": args.output_tokens,
    }
    initial = await generate(
        http,
        args.base_url,
        {
            "input_ids": history,
            "session_id": session_id,
            "stream": True,
            "sampling_params": common_sampling,
        },
        server_info.get("incremental_streaming_output", False),
    )
    history.extend(initial["output_ids"])

    if args.policy == "toolkv":
        await json_request(
            http,
            "POST",
            args.base_url + "/update_session_retention",
            {
                "session_id": session_id,
                "expected_resume_seconds": wait_s,
                "recompute_tokens": len(history),
            },
        )

    tool_started = time.time()
    await asyncio.sleep(wait_s)
    actual_wait_s = time.time() - tool_started
    if args.policy == "toolkv":
        await json_request(
            http,
            "POST",
            args.base_url + "/update_session_retention",
            {"session_id": session_id},
        )
    history.extend(
        exact_tokens(tokenizer, f" Tool result for session {index:02d}. ", args.tool_tokens)
    )
    resumed = await generate(
        http,
        args.base_url,
        {
            "input_ids": history,
            "session_id": session_id,
            "stream": True,
            "sampling_params": common_sampling,
        },
        server_info.get("incremental_streaming_output", False),
    )
    meta = resumed["meta_info"]
    prompt_tokens = int(meta["prompt_tokens"])
    cached_tokens = int(meta.get("cached_tokens", 0))
    row = {
        "session_index": index,
        "session_id": session_id,
        "policy": args.policy,
        "wait_s": wait_s,
        "source_pause_s": source_pause_s,
        "source_round_pk": None if source is None else int(source["round_pk"]),
        "recorded_context_tokens": (
            None if source is None else int(source["recorded_context_tokens"])
        ),
        "actual_wait_s": actual_wait_s,
        "private_tokens": args.private_tokens,
        "prompt_tokens": prompt_tokens,
        "cached_tokens": cached_tokens,
        "recomputed_tokens": prompt_tokens - cached_tokens,
        "initial_ttft_s": initial["ttft_s"],
        "resume_ttft_s": resumed["ttft_s"],
        "resume_latency_s": resumed["latency_s"],
        "output_sha256": hashlib.sha256(
            json.dumps(resumed["output_ids"]).encode()
        ).hexdigest(),
    }
    try:
        await json_request(
            http,
            "POST",
            args.base_url + "/close_session",
            {"session_id": session_id},
        )
    except Exception as exc:
        row["close_error"] = repr(exc)
    return row


async def run(args) -> dict:
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer)
    sources = json.loads(args.trace.read_text()) if args.trace else [None] * args.sessions
    if not isinstance(sources, list) or not sources:
        raise ValueError("--trace must contain a non-empty JSON list")
    timeout = aiohttp.ClientTimeout(total=args.timeout)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        server_info = await json_request(http, "GET", args.base_url + "/server_info")
        semaphore = asyncio.Semaphore(args.max_active_sessions)

        async def bounded(index, source):
            async with semaphore:
                return await run_session(
                    http, tokenizer, args, server_info, index, source
                )

        tasks = [asyncio.create_task(bounded(i, source)) for i, source in enumerate(sources)]
        rows = await asyncio.gather(*tasks)
    result = {
        "configuration": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in vars(args).items()
            if key not in {"output"}
        },
        "server_info": server_info,
        "summary": summarize(rows),
        "sessions": rows,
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
        "--policy", choices=("lru", "tlru", "session_refs", "toolkv"), required=True
    )
    parser.add_argument("--sessions", type=int, default=16)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--max-active-sessions", type=int, default=16)
    parser.add_argument("--time-scale", type=float, default=1.0)
    parser.add_argument("--short-sessions", type=int, default=13)
    parser.add_argument("--private-tokens", type=int, default=28 * 1024)
    parser.add_argument("--tool-tokens", type=int, default=128)
    parser.add_argument("--output-tokens", type=int, default=1)
    parser.add_argument("--short-wait", type=float, default=1.0)
    parser.add_argument("--long-wait", type=float, default=120.0)
    parser.add_argument("--timeout", type=float, default=1200.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.base_url = args.base_url.rstrip("/")
    if not 0 <= args.short_sessions <= args.sessions:
        parser.error("--short-sessions must be between zero and --sessions")
    if args.time_scale <= 0:
        parser.error("--time-scale must be positive")
    return args


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
