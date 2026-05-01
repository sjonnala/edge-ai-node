# Phase 3 — Agentic Orchestration (LangGraph)

**Bounded context:** the brain stem of the node. Subscribes to vision and
audio events, decides when to wake the LLM, dispatches actions back to
hardware. This is the only module that imports from all four other phases.

## Modules

| File | Purpose |
|------|---------|
| `main_orchestrator.py` | Entry point. Boots the bus, the vision pipeline, the audio loop, and the agent. Owns the asyncio task tree. |
| `agent_framework/langgraph_agent.py` | The LangGraph state machine: perceive → reason → act. |
| `audio_io/jabra.py` | Listen + speak via Jabra (or mock). |
| `vision_triggers/subscriber.py` | Filters Phase 2 events to the ones worth waking the agent for. |

## Why LangGraph and not "OpenClaw"

See `docs/adr/2026-05-01-0001-langgraph-over-crewai.md`.

## Running locally (Mac dev)

```bash
uv sync --extra agent --extra brain --extra eyes
ollama serve  # in another terminal
ollama pull llama3:8b
uv run python -m phase_3_orchestration.main_orchestrator
```

You'll see the orchestrator boot, the vision pipeline produce mock events,
the trigger filter swallow them (mock NPU returns no detections), and the
audio loop emit silence. To exercise the agent path end-to-end, manually
publish a synthetic event in a Python REPL:

```python
import asyncio
from core.bus import bus
from core.events import AudioEvent

asyncio.run(bus.publish(AudioEvent(
    transcript="What's on the desk?",
    confidence=0.99,
    duration_seconds=2.0,
)))
```
