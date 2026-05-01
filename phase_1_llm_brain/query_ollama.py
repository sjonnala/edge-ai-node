"""Async Ollama client for the Phase 1 brain.

Exposes a single coroutine `query_model` that returns a typed `LLMResponse`,
plus a CLI entry point for ad-hoc exploration.

Improvements over the v0 placeholder:
- httpx async client (the orchestrator runs an async event loop)
- config-driven base URL & timeouts
- streaming optional, default off
- returns the full Ollama timing payload so the benchmark can use it
"""

from __future__ import annotations

import asyncio

import httpx

from core.config import Settings, get_settings
from core.events import LLMRequest, LLMResponse
from core.logging import configure_logging, get_logger

log = get_logger(__name__)


async def wait_for_ollama(settings: Settings | None = None, timeout_seconds: int = 30) -> None:
    """Wait for the Ollama service to become available with exponential backoff."""
    settings = settings or get_settings()
    url = f"{settings.ollama_base_url}/api/tags"
    start_time = asyncio.get_event_loop().time()
    delay = 1.0

    async with httpx.AsyncClient(timeout=2.0) as client:
        while True:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    log.info("ollama.ready", url=settings.ollama_base_url)
                    return
            except httpx.RequestError:
                pass

            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout_seconds:
                log.error("ollama.timeout", elapsed=elapsed)
                raise TimeoutError(f"Ollama did not become ready within {timeout_seconds}s")

            log.debug("ollama.waiting", elapsed=round(elapsed, 1), next_retry_in=delay)
            await asyncio.sleep(delay)
            delay = min(delay * 1.5, 5.0)


async def query_model(
    request: LLMRequest,
    *,
    settings: Settings | None = None,
    client: httpx.AsyncClient | None = None,
) -> LLMResponse:
    """Send a typed `LLMRequest` to Ollama and return a typed `LLMResponse`."""
    settings = settings or get_settings()
    payload = {
        "model": request.model,
        "prompt": request.user_prompt,
        "system": request.system_prompt,
        "stream": False,
        "options": {
            "num_predict": request.max_tokens,
            "temperature": request.temperature,
        },
    }

    log.info("ollama.request", model=request.model, prompt_len=len(request.user_prompt))

    own_client = client is None
    client = client or httpx.AsyncClient(timeout=settings.ollama_timeout_seconds)
    try:
        resp = await client.post(f"{settings.ollama_base_url}/api/generate", json=payload)
        resp.raise_for_status()
        data = resp.json()
    finally:
        if own_client:
            await client.aclose()

    response = LLMResponse(
        request_id=request.request_id,
        model=request.model,
        text=data.get("response", ""),
        eval_count=data.get("eval_count", 0),
        eval_duration_ns=data.get("eval_duration", 0),
        total_duration_ns=data.get("total_duration", 0),
    )
    log.info(
        "ollama.response",
        model=request.model,
        tokens=response.eval_count,
        tps=round(response.tokens_per_second, 2),
    )
    return response


async def _main() -> None:
    configure_logging()
    settings = get_settings()
    await wait_for_ollama(settings)
    request = LLMRequest(
        model=settings.ollama_default_model,
        user_prompt="Explain the advantages of running LLMs at the edge on a Raspberry Pi 5.",
    )
    response = await query_model(request, settings=settings)
    print(response.text)


if __name__ == "__main__":
    asyncio.run(_main())
