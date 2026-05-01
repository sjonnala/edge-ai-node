#!/usr/bin/env bash
# Initialise the git repo and prepare it to push to GitHub.
# Run this from the edge_ai_node directory on your Mac.
#
# Usage:
#   chmod +x infra/git_bootstrap.sh
#   ./infra/git_bootstrap.sh
#
# After this script completes, create an empty repo at:
#   https://github.com/new
# (suggested name: edge-ai-node, visibility: your choice)
#
# Then push:
#   git push -u origin main
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

# 1. Clean any partial git state -----------------------------------------
if [[ -d .git ]]; then
    echo "[git_bootstrap] Removing existing .git/ for a clean init"
    rm -rf .git
fi

# 2. Initialise -----------------------------------------------------------
git init -b main
git config user.name "Satish Jonnala"
git config user.email "satish.jonnala@gmail.com"

# 3. Stage everything (.gitignore is honoured) ---------------------------
git add .

# 4. Show what's about to be committed ------------------------------------
echo ""
echo "[git_bootstrap] Files staged for initial commit:"
git diff --cached --name-only | wc -l | xargs -I{} echo "  {} files"
echo ""

# 5. Commit ---------------------------------------------------------------
git commit -m "feat: initial scaffold for 4-phase Edge AI Node

A staging-and-deployment workspace for a Pi 5 (16GB) + Hailo-8 NPU +
Pi Camera 3 + Jabra Speak 510 Edge AI Node.

Architecture: four bounded contexts (LLM brain, vision eyes, orchestration,
capstones) connected through a shared core/ domain model -- Pydantic event
schemas, an asyncio event bus, and a hardware abstraction layer that mocks
Pi-only devices on macOS for laptop dev.

Highlights:
- core/: events, bus, HAL (Mock + Jabra), config, logging, audio device discovery
- phase_1_llm_brain: async Ollama client with wait_for_ollama health check, JSONL benchmark
- phase_2_vision_eyes: libcamera GStreamer pipeline, Hailo NPU facade, YOLOv8 pipeline emitting VisionEvent
- phase_3_orchestration: LangGraph agent (perceive->reason->act), Jabra audio I/O via sounddevice, vision trigger filter
- phase_4_capstones: Personal Quant RAG (ChromaDB + nomic-embed-text), PranaScan rPPG (POS + Pi Camera 3 Wide calibration)
- infra/: pi5_bootstrap.sh + ansible playbook + systemd units (edge-vision, edge-agent)
- docs/: ADR-0001 LangGraph-over-CrewAI, C4 mermaid diagrams, PRD template
- tests/: unit coverage for core/events and core/bus
- pyproject.toml: uv-managed, per-phase optional extras (brain, eyes, agent, quant, pranascan, dev)

Python 3.11+. Tooling: uv, ruff, mypy, pytest."

# 6. Add the GitHub remote ------------------------------------------------
REMOTE_URL="git@github.com:sjonnala/edge-ai-node.git"
if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REMOTE_URL"
else
    git remote add origin "$REMOTE_URL"
fi

echo ""
echo "[git_bootstrap] Done."
echo ""
echo "Next steps:"
echo "  1. Create empty repo: https://github.com/new (name: edge-ai-node)"
echo "  2. Push:              git push -u origin main"
echo ""
echo "Current state:"
git log --oneline
git remote -v
