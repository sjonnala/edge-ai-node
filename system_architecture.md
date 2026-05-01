# Edge AI Node — System Architecture

This is the canonical architecture document. It describes the four phases,
the shared domain model that connects them, and the data flow across the
hardware.

**Target hardware:** Raspberry Pi 5 (16 GB RAM) · 1 TB NVMe SSD ·
Waveshare Hailo-8 NPU (26 TOPS) · Pi Camera Module 3 (Wide) · Jabra Speak 510.

## 1. The shared spine — `core/`

All four phases publish/subscribe to typed events on an in-process asyncio
bus. The contract is enforced by Pydantic models in `core/events.py`. There
is no shared state aside from the bus and a cached settings object.

```mermaid
graph LR
    subgraph core
        E[events.py<br/>VisionEvent · AudioEvent · LLMRequest · LLMResponse · AgentAction]
        B[bus.py<br/>asyncio pub/sub]
        H[hardware.py<br/>HAL: Camera · NPU · Microphone · Speaker]
        C[config.py<br/>pydantic-settings]
    end
    E -. consumed by .-> B
    H -. configured by .-> C
```

Domain modelling principle: each event is an immutable value object;
identity is not meaningful. Adding a new capability is done by adding a
new event type — no phase reaches into another phase's internals.

## 2. End-to-end data flow

```mermaid
graph TD
    subgraph "Phase 2 — The Eyes"
        CAM[Pi Camera 3 Wide] -->|libcamera GStreamer| CV[opencv_stream]
        CV -->|Frame| PRE[preprocess: 640x640 RGB]
        PRE -->|tensor| NPU[Hailo-8 NPU<br/>YOLOv8 HEF]
        NPU -->|raw output| POST[NMS + decode]
        POST -->|VisionEvent| BUS[(core.bus)]
    end

    subgraph "Phase 3 — Orchestrator (LangGraph)"
        BUS -->|VisionEvent| FLT[TriggerFilter<br/>label allowlist + dedupe]
        FLT -->|filtered| AG[Agent: perceive→reason→act]
        MIC[Jabra mic] -->|PCM| STT[faster-whisper]
        STT -->|AudioEvent| BUS
        BUS -->|AudioEvent| AG
        AG -->|SpeakAction| TTS[piper TTS]
        TTS --> SPK[Jabra speaker]
    end

    subgraph "Phase 1 — The Brain"
        AG -->|LLMRequest| OL[Ollama backend]
        OL -->|llama3:8b / phi3:mini| AG
    end

    subgraph "Phase 4 — Capstones"
        OL -.->|RAG retrieval| CHRM[ChromaDB sector index]
        CAM -.->|raw frames| RPPG[PranaScan rPPG<br/>POS algorithm]
    end

    style BUS fill:#e8f0fe,stroke:#1a73e8,color:#000
```

Solid arrows are the always-on path; dotted arrows are capstone integrations
that activate on demand.

## 3. The four phases

### Phase 1 — Local LLM Mastery (The Brain)
- **Role:** text reasoning over local models.
- **Hardware:** Pi 5 ARM CPU + 16 GB shared RAM.
- **Software:** Ollama, Llama 3 8B (Q4), Phi-3 Mini.
- **Contract:** `LLMRequest → LLMResponse`.
- **Folder:** `phase_1_llm_brain/`.

### Phase 2 — Edge Vision (The Eyes)
- **Role:** real-time perception.
- **Hardware:** Pi Camera 3 Wide + Hailo-8 NPU (26 TOPS).
- **Software:** libcamera + GStreamer + OpenCV + HailoRT + YOLOv8 (compiled to HEF).
- **Contract:** emits `VisionEvent`.
- **Folder:** `phase_2_vision_eyes/`.
- **Gotcha:** YOLOv8 weights must be compiled to `.hef` via Hailo Dataflow Compiler on an x86 host (see `phase_2_vision_eyes/models/compilation/README.md`).

### Phase 3 — Agentic Orchestration
- **Role:** the brain stem. Decides when to wake the LLM, dispatches actions.
- **Hardware:** Jabra Speak 510 (USB Audio Class).
- **Software:** LangGraph + LangChain + faster-whisper (STT) + piper-tts (TTS).
- **Contract:** consumes `VisionEvent`/`AudioEvent`, emits `AgentAction`.
- **Folder:** `phase_3_orchestration/`.
- **Why LangGraph (not "OpenClaw" or CrewAI):** see `docs/adr/2026-05-01-0001-langgraph-over-crewai.md`.

### Phase 4 — Advanced Capstones
- **Personal Quant:** RAG over sector ETF / EDGAR / FRED data using ChromaDB + nomic-embed-text. Reuses Phase 1's Ollama backend.
- **PranaScan:** rPPG (heart-rate from camera) using the POS algorithm. Reuses Phase 2's camera with extra calibration for the Wide lens.
- **Folder:** `phase_4_capstones/`.

## 4. Resource budget on the Pi 5 (16 GB RAM)

| Component | RAM | CPU% | Notes |
|-----------|----:|-----:|------|
| Llama 3 8B (Q4_0) | ~5 GB | ~70% (during gen) | One-shot per LLMRequest |
| Phi-3 Mini (Q4_K_M) | ~2.5 GB | ~40% | Fast tool/intent classification |
| nomic-embed-text | ~280 MB | low | Loaded only during RAG |
| YOLOv8s on Hailo | ~50 MB host | <5% | NPU does the heavy lifting |
| faster-whisper (base.en) | ~150 MB | ~30% on speech | CTranslate2 INT8 |
| piper-tts | ~80 MB | low | ARM-optimised |
| LangGraph + Python | ~250 MB | low | |
| **Headroom** | ~7 GB | | Comfortable. Don't load both LLMs simultaneously. |

## 5. Failure modes and graceful degradation

- **Hailo NPU absent:** `MockNPU` returns empty detections; agent still runs but vision triggers never fire.
- **Ollama down:** agent's `reason` node raises; orchestrator logs and skips. UX: silence.
- **Camera disconnected:** `libcamera` will fail; vision pipeline exits cleanly.
- **Jabra disconnected:** `audio_input_backend=mock` keeps the loop alive without input.

The HAL design lets the same Python code run on macOS (with mocks) and on
the Pi 5 (with real drivers). No conditionals in phase code.
