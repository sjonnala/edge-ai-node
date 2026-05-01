# Edge AI Node

A 4-phase staging workspace for a physical Edge AI Node built on a Raspberry Pi 5 (16GB RAM, 1TB NVMe), Hailo-8 NPU (26 TOPS), Pi Camera Module 3 (Wide), and Jabra Speak 510.

The macOS workspace stages and tests everything that will eventually run on the Pi. Where the hardware is unavailable locally (Hailo NPU, Pi Camera, Jabra), `core/hardware.py` provides mock implementations so the full pipeline can be exercised on a laptop.

## Phase map

| Phase | Folder | Role | Key tech |
|------|--------|------|----------|
| 1 | `phase_1_llm_brain/` | Reasoning engine | Ollama, Llama 3 8B, Phi-3 |
| 2 | `phase_2_vision_eyes/` | Real-time perception | HailoRT, OpenCV, YOLOv8 |
| 3 | `phase_3_orchestration/` | Agentic routing | LangGraph, Jabra audio I/O |
| 4 | `phase_4_capstones/` | Applied projects | RAG (Personal Quant), rPPG (PranaScan) |

The shared spine is `core/` — Pydantic event schemas, hardware abstraction interfaces, and an asyncio message bus that the four phases publish/subscribe to.

## Quickstart (macOS dev)

```bash
# Install uv (one time)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync the dev environment (all phase deps + tooling)
uv sync --all-extras

# Copy and edit local config
cp .env.example .env

# Run the orchestrator with mock hardware
uv run python -m phase_3_orchestration.main_orchestrator
```

## Quickstart (Pi 5 target)

See `deployment_roadmap.md` for the full path from this laptop to the NVMe-booted Pi.
Once the Pi is provisioned, hardware mocks are replaced by real Hailo / libcamera / ALSA bindings via `core/hardware.py` driver discovery — no application code changes.

## Layout

```
edge_ai_node/
├── core/                       # shared domain model (events, HAL, bus)
├── phase_1_llm_brain/          # Ollama clients + benchmarks
├── phase_2_vision_eyes/        # Hailo + OpenCV + YOLOv8
├── phase_3_orchestration/      # LangGraph agent, audio I/O, vision triggers
├── phase_4_capstones/
│   ├── personal_quant_rag/     # RAG pipeline over market data
│   └── pranascan_rppg/         # remote photoplethysmography
├── docs/
│   ├── adr/                    # Architecture Decision Records
│   └── product_management/     # PRD templates, system diagrams
├── infra/                      # Pi5 bootstrap, ansible, systemd
├── tests/                      # unit + integration
├── pyproject.toml              # uv-managed deps
├── system_architecture.md      # global view + Mermaid data-flow
└── deployment_roadmap.md       # laptop → Pi5 NVMe transition
```

## Domain model TL;DR

Each phase is a **bounded context** that talks to its peers only through events defined in `core/events.py`. Phase 2 emits `VisionEvent`; the agent in Phase 3 consumes it, optionally enriches it with audio context, and emits an `LLMRequest` to Phase 1; Phase 1 emits `LLMResponse`; the agent dispatches an `AgentAction` (e.g. `SpeakAction` to Jabra). This keeps phases swappable — you could replace Ollama with vLLM or YOLOv8 with RT-DETR without touching the agent code.
