# ADR 0001 — LangGraph over CrewAI for the Phase 3 agent

- **Date:** 2026-05-01
- **Status:** Accepted
- **Deciders:** Satish Jonnala
- **Context tags:** orchestration, agent, edge

## Context

Phase 3 is the agentic layer that routes vision triggers (Phase 2) and audio
input (Jabra) into the local LLM brain (Phase 1) and dispatches actions back
out. The original brief named "OpenClaw," which could not be verified as a real
framework. We needed a real, locally-runnable agent framework with explicit
control flow.

The candidates evaluated were LangGraph, CrewAI, LlamaIndex Agents, and a
hand-rolled state machine.

## Decision

Use **LangGraph** as the Phase 3 agent framework.

## Rationale

1. **Explicit graph control flow.** The Edge AI Node is event-driven: vision
   triggers, wake-word, vision+voice combos, scheduled actions. A graph with
   typed state and explicit edges is closer to the actual mental model than
   role-playing crews.
2. **Tight LangChain compatibility.** Langchain-ollama gives us first-class
   local model support, and LangChain tools wrap our `core/hardware.py`
   abstractions cleanly.
3. **Edge footprint.** LangGraph runs in-process, no separate orchestrator
   service required — important on a Pi 5 where every service competes for the
   16 GB of shared RAM with Ollama.
4. **State persistence.** LangGraph checkpointers (sqlite/redis) give us free
   conversation memory survivable across systemd restarts.

CrewAI's role-based abstraction is great for collaborative multi-agent flows
but is the wrong model for a reactive, sensor-driven node where the "team" is
really just one agent with several tools.

## Consequences

- Dependency: `langgraph`, `langchain`, `langchain-ollama` added to the `agent`
  optional-dependency group in `pyproject.toml`.
- The `phase_3_orchestration/agent_framework/langgraph_agent.py` module owns
  the graph definition; tools live under `phase_3_orchestration/tools/`.
- We can revisit this if a multi-agent capstone (Phase 4+) needs distinct
  collaborator personas — at which point CrewAI on top of LangGraph is fine.

## Alternatives considered

| Option | Why not |
|--------|---------|
| CrewAI | Role-playing model is overkill for a single reactive agent |
| LlamaIndex Agents | Stronger for retrieval-heavy flows (we have RAG in Phase 4 capstone, but the orchestrator itself isn't retrieval-first) |
| Hand-rolled FSM | Would re-invent state, checkpointing, tool-binding — not worth it at this stage |
