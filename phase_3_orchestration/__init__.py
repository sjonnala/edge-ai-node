"""Phase 3 — Agentic Orchestration.

Bounded context: subscribes to `VisionEvent` and `AudioEvent`, decides when to
ask the brain (Phase 1), and dispatches `AgentAction` outputs (e.g. speech).
This is the only module that touches LangGraph, audio drivers, and the LLM
client all together.
"""
