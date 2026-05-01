"""Benchmark Llama 3 8B vs Phi-3 on the host (laptop or Pi).

Logs: tokens/sec, prompt eval time, total latency, system RAM delta.
The original placeholder measured the *Python client* RSS, which is misleading
for an out-of-process Ollama server. Here we sample *system-wide* memory via
`psutil.virtual_memory()` and use Ollama's own timing fields for token speed.

Results are appended to `benchmarks/results/<date>.jsonl` so we can compare
runs across hardware (Mac → Pi5).
"""

from __future__ import annotations

import asyncio
import json
import time
from datetime import date
from pathlib import Path

import psutil

from core.config import REPO_ROOT, get_settings
from core.events import LLMRequest
from core.logging import configure_logging, get_logger
from phase_1_llm_brain.query_ollama import query_model

log = get_logger(__name__)

PROMPTS = {
    "short": "Write a haiku about edge computing.",
    "medium": "Explain the trade-offs of running an 8B-parameter LLM on a Raspberry Pi 5 with 16GB RAM. Cover thermal, latency, and quantization concerns.",
    "long": (
        "You are a Principal AI architect. Draft a 6-paragraph design review "
        "of a system that combines a Hailo-8 NPU for vision with an Ollama "
        "Llama 3 8B model for reasoning, on a Pi 5. Cover bottlenecks, "
        "memory contention, and a recommended deployment topology."
    ),
}

RESULTS_DIR = REPO_ROOT / "benchmarks" / "results"


async def benchmark_one(model: str, prompt_label: str, prompt: str) -> dict:
    mem_before = psutil.virtual_memory().used / (1024**2)
    t0 = time.perf_counter()

    request = LLMRequest(model=model, user_prompt=prompt)
    response = await query_model(request)

    elapsed = time.perf_counter() - t0
    mem_after = psutil.virtual_memory().used / (1024**2)

    return {
        "model": model,
        "prompt_label": prompt_label,
        "wall_time_s": round(elapsed, 3),
        "tokens": response.eval_count,
        "tokens_per_sec": round(response.tokens_per_second, 2),
        "prompt_eval_ns": response.total_duration_ns - response.eval_duration_ns,
        "system_mem_delta_mb": round(mem_after - mem_before, 1),
    }


async def main() -> None:
    configure_logging()
    settings = get_settings()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RESULTS_DIR / f"{date.today().isoformat()}.jsonl"

    models = [settings.ollama_default_model, settings.ollama_fallback_model]
    rows: list[dict] = []
    for model in models:
        for label, prompt in PROMPTS.items():
            log.info("benchmark.start", model=model, prompt=label)
            row = await benchmark_one(model, label, prompt)
            rows.append(row)
            log.info("benchmark.row", **row)

    with out_file.open("a") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")

    log.info("benchmark.done", results=str(out_file), n=len(rows))
    _print_summary(rows)


def _print_summary(rows: list[dict]) -> None:
    print("\n=== Benchmark summary ===")
    print(f"{'model':<20} {'prompt':<8} {'tps':>8} {'wall':>8} {'memΔ':>10}")
    for r in rows:
        print(
            f"{r['model']:<20} {r['prompt_label']:<8} "
            f"{r['tokens_per_sec']:>8.1f} {r['wall_time_s']:>8.2f} "
            f"{r['system_mem_delta_mb']:>10.1f}"
        )


if __name__ == "__main__":
    asyncio.run(main())
