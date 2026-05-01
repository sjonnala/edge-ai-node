"""Phase 3 entry point — boots the bus, vision pipeline, audio loop, and agent.

Architecture:

    +------------------------+        +-----------------+
    |  yolo_pipeline (P2)    |--->bus->| TriggerFilter  |
    +------------------------+        +-----------------+
                                              |
    +------------------------+                v
    |  jabra.listen_loop(P3) |--->bus--->[ Agent (LangGraph) ]---> speak()
    +------------------------+

The orchestrator owns the asyncio task tree and shuts everything down
gracefully on SIGINT.
"""

from __future__ import annotations

import asyncio
import signal
from contextlib import suppress

from core.bus import bus
from core.events import AudioEvent
from core.logging import configure_logging, get_logger
from phase_1_llm_brain.query_ollama import wait_for_ollama
from phase_2_vision_eyes.yolo_pipeline import run_pipeline
from phase_3_orchestration.agent_framework.langgraph_agent import build_agent
from phase_3_orchestration.audio_io.jabra import listen_loop
from phase_3_orchestration.vision_triggers.subscriber import TriggerFilter

log = get_logger(__name__)


async def _audio_to_agent(agent: object) -> None:
    """Forward filtered AudioEvents into the agent."""
    async for event in bus.subscribe(AudioEvent):
        log.info("agent.in.audio", transcript=event.transcript)
        await agent.ainvoke({"last_audio": event})  # type: ignore[attr-defined]


async def _vision_to_agent(agent: object) -> None:
    """Forward filtered VisionEvents into the agent."""
    flt = TriggerFilter()
    async for event in flt.stream():
        log.info("agent.in.vision", labels=[d.label for d in event.detections])
        await agent.ainvoke({"last_vision": event})  # type: ignore[attr-defined]


async def main() -> None:
    configure_logging()
    log.info("orchestrator.boot")

    # Ensure the LLM brain is fully booted before starting the agent
    await wait_for_ollama()

    agent = build_agent()

    tasks = [
        asyncio.create_task(run_pipeline(), name="vision"),
        asyncio.create_task(listen_loop(), name="audio"),
        asyncio.create_task(_audio_to_agent(agent), name="audio_to_agent"),
        asyncio.create_task(_vision_to_agent(agent), name="vision_to_agent"),
    ]

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):  # Windows
            loop.add_signal_handler(sig, stop.set)

    await stop.wait()
    log.info("orchestrator.shutdown")
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    _ = bus  # silence unused-import warnings; bus is wired in the modules above


if __name__ == "__main__":
    asyncio.run(main())
