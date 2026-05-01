# Phase 1 — Local LLM Mastery (The Brain)

**Bounded context:** text-in, text-out reasoning over a local Ollama backend.

## Inputs / outputs (the contract)

This phase consumes `LLMRequest` and produces `LLMResponse` (`core.events`).
It knows nothing about cameras, audio, or the agent — those concerns live in
Phase 3 and are passed in as `context_events` on the request.

## Modules

| File | Purpose |
|------|---------|
| `query_ollama.py` | Async client. `query_model(LLMRequest) -> LLMResponse`. |
| `benchmark_inference.py` | Runs the full prompt × model matrix and writes JSONL results. |

## Target models

- **`llama3:8b`** — primary. ~4.7 GB Q4_0 quantized, fits comfortably with 8 GB headroom on the 16 GB Pi.
- **`phi3:mini`** — fallback for low-latency tasks (~2.3 GB).

## Running

```bash
# One-time on Pi: pull models
ollama pull llama3:8b
ollama pull phi3:mini

# Single query
uv run python -m phase_1_llm_brain.query_ollama

# Full benchmark sweep — appends to benchmarks/results/<date>.jsonl
uv run python -m phase_1_llm_brain.benchmark_inference
```

## Expected Pi 5 numbers (rough)

| Model | Quant | Tokens/sec | RAM | Notes |
|-------|-------|-----------:|----:|-------|
| llama3:8b | Q4_0 | 5–8 | ~5 GB | Acceptable for chat-speed UX. |
| phi3:mini | Q4_K_M | 12–18 | ~2.5 GB | Use for tool selection / classification. |

These are targets — fill in the `benchmarks/results/` JSONL after first real run.
