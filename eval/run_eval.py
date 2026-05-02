"""Offline eval harness — picks which agent to run by --agent flag.

Usage:
    .venv/bin/python -m eval.run_eval --agent retail
    .venv/bin/python -m eval.run_eval --agent proptech
    .venv/bin/python -m eval.run_eval --agent manufacturing

Metrics: tool-call F1 vs expected_tools, p50/p95 latency. Saves a JSON
trace to eval/last_run_<agent>.json for inspection.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import statistics
import time
from pathlib import Path

from google.adk.runners import InMemoryRunner
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_DIR = ROOT / "eval" / "golden"

AGENT_PACKAGES = {
    "retail": "retail_agent",
    "proptech": "proptech_agent",
    "manufacturing": "manufacturing_agent",
}


async def run_one(runner: InMemoryRunner, session, query: str):
    t0 = time.perf_counter()
    final_text = ""
    tool_calls: list[str] = []
    async for ev in runner.run_async(
        user_id=session.user_id,
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=query)]),
    ):
        if ev.content and ev.content.parts:
            for p in ev.content.parts:
                if p.function_call:
                    tool_calls.append(p.function_call.name)
                if p.text and ev.is_final_response():
                    final_text = p.text
    return final_text, tool_calls, time.perf_counter() - t0


def f1(expected: list[str], actual: list[str]) -> float:
    if not expected and not actual:
        return 1.0
    e, a = set(expected), set(actual)
    if not e or not a:
        return 0.0
    p = len(e & a) / len(a)
    r = len(e & a) / len(e)
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


async def main(agent: str) -> None:
    pkg = AGENT_PACKAGES[agent]
    root_agent = importlib.import_module(f"{pkg}.agent").root_agent

    golden = GOLDEN_DIR / f"{agent}.jsonl"
    if not golden.exists():
        raise SystemExit(f"missing {golden}")

    runner = InMemoryRunner(agent=root_agent, app_name=f"{agent}-eval")
    session = await runner.session_service.create_session(
        app_name=f"{agent}-eval", user_id="eval-user"
    )

    cases = [json.loads(line) for line in golden.read_text().splitlines() if line.strip()]
    latencies, f1s, results = [], [], []

    print(f"\n=== {agent} ({len(cases)} cases) ===")
    for c in cases:
        try:
            text, tools, dur = await run_one(runner, session, c["query"])
            score = f1(c.get("expected_tools", []), tools)
        except Exception as e:  # noqa: BLE001
            text, tools, dur, score = f"ERROR: {e}", [], 0.0, 0.0
        latencies.append(dur)
        f1s.append(score)
        results.append({"id": c["id"], "tools": tools, "tool_f1": score, "lat_s": round(dur, 3)})
        print(f"  {c['id']:>6}  f1={score:.2f}  {dur:5.2f}s  tools={tools}")

    print("--- summary ---")
    print(f"  n={len(cases)}  mean_tool_f1={statistics.mean(f1s):.3f}")
    if len(latencies) >= 2:
        print(
            f"  p50={statistics.median(latencies):.2f}s  "
            f"p95={statistics.quantiles(latencies, n=20)[-1]:.2f}s"
        )

    out = ROOT / "eval" / f"last_run_{agent}.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"  -> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=list(AGENT_PACKAGES), required=True)
    args = ap.parse_args()
    asyncio.run(main(args.agent))
