"""LangGraph agent for the Edge AI Node.

State machine (high level):

    [perceive] --(any event)--> [reason] --(LLM response)--> [act] --> [perceive]

Each node is an async callable. State is a Pydantic-ish dict carrying the
most recent vision/audio events and the LLM's last response.

This is deliberately a *thin* implementation — it shows the wiring and types,
not a fully tuned agent. Production additions: memory checkpointing
(sqlite), retry policies, a wake-word gate, multi-tool routing.
"""

from __future__ import annotations

from typing import Any, TypedDict

from core.config import get_settings
from core.events import (
    AudioEvent,
    LLMRequest,
    SpeakAction,
    VisionEvent,
)
from core.logging import get_logger
from phase_1_llm_brain.query_ollama import query_model
from phase_3_orchestration.audio_io.jabra import speak

log = get_logger(__name__)


class AgentState(TypedDict, total=False):
    last_vision: VisionEvent | None
    last_audio: AudioEvent | None
    last_response_text: str | None


def _format_prompt(state: AgentState) -> str:
    """Render the current state into a prompt for the LLM."""
    parts: list[str] = []
    if v := state.get("last_vision"):
        labels = ", ".join(d.label for d in v.detections) or "no objects"
        parts.append(f"VISION: detected {labels}.")
    if a := state.get("last_audio"):
        parts.append(f"AUDIO: user said: '{a.transcript}'.")
    parts.append("Decide whether to respond, and if so, what to say briefly.")
    return "\n".join(parts)


# ---------- Graph nodes ----------


async def perceive(state: AgentState) -> AgentState:
    """Pass-through node — events are pushed in by the orchestrator loop."""
    return state


async def reason(state: AgentState) -> AgentState:
    settings = get_settings()
    request = LLMRequest(
        model=settings.ollama_default_model,
        system_prompt=(
            "You are an edge AI assistant living on a Raspberry Pi 5. "
            "Be concise. If nothing notable is happening, reply with NOOP."
        ),
        user_prompt=_format_prompt(state),
        max_tokens=128,
    )
    response = await query_model(request)
    return {**state, "last_response_text": response.text}


async def act(state: AgentState) -> AgentState:
    text = (state.get("last_response_text") or "").strip()
    if not text or text.upper().startswith("NOOP"):
        log.info("agent.act.noop")
        return state
    action = SpeakAction(text=text)
    await speak(action.text, voice=action.voice)
    return state


# ---------- Graph assembly ----------


def build_agent() -> Any:
    """Build the LangGraph state graph.

    Imported lazily so importing this module doesn't fail when LangGraph
    isn't yet installed (e.g. in CI before `uv sync --all-extras`).
    """
    from langgraph.graph import END, StateGraph

    graph: StateGraph = StateGraph(AgentState)
    graph.add_node("perceive", perceive)
    graph.add_node("reason", reason)
    graph.add_node("act", act)
    graph.set_entry_point("perceive")
    graph.add_edge("perceive", "reason")
    graph.add_edge("reason", "act")
    graph.add_edge("act", END)
    return graph.compile()
