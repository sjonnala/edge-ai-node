"""Typed events crossing phase boundaries.

These Pydantic models are the **contract** between the four phases. A phase
that wants to publish or subscribe must use these types — no ad-hoc dicts.

Domain modelling note: each event is an immutable value object. Identity is
not meaningful (no entity IDs); the bus delivers them and consumers interpret.
Adding a new event type is the canonical way to extend the system.
"""

from __future__ import annotations

import time
import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field

# ---------- Vision (Phase 2 → bus) ----------


class BoundingBox(BaseModel):
    """Detected object bounding box in pixel coordinates."""

    x1: int
    y1: int
    x2: int
    y2: int
    label: str
    confidence: float = Field(ge=0.0, le=1.0)


class VisionEvent(BaseModel):
    """Emitted by Phase 2 when the YOLOv8 pipeline produces detections.

    The orchestrator (Phase 3) subscribes and decides whether the detections
    warrant LLM reasoning (e.g. wake on person-detection, ignore low-confidence
    frames, dedupe identical detections within a window).
    """

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    source: Literal["pi_camera", "mock_camera"] = "pi_camera"
    detections: list[BoundingBox]
    frame_uri: str | None = None  # optional: path or s3://-style ref to the frame


# ---------- Audio (Jabra → Phase 3) ----------


class AudioEvent(BaseModel):
    """Audio input from the Jabra (or mock) microphone, post-VAD."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    transcript: str
    confidence: float = Field(ge=0.0, le=1.0)
    duration_seconds: float
    language: str = "en"


# ---------- LLM round-trip (Phase 3 ↔ Phase 1) ----------


class LLMRequest(BaseModel):
    """A reasoning request from the agent to Phase 1."""

    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    model: str
    system_prompt: str | None = None
    user_prompt: str
    context_events: list[VisionEvent | AudioEvent] = Field(default_factory=list)
    max_tokens: int = 512
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class LLMResponse(BaseModel):
    """Reply from Phase 1, including telemetry the benchmark uses."""

    request_id: str
    timestamp: float = Field(default_factory=time.time)
    model: str
    text: str
    eval_count: int = 0
    eval_duration_ns: int = 0
    total_duration_ns: int = 0

    @property
    def tokens_per_second(self) -> float:
        if self.eval_duration_ns <= 0:
            return 0.0
        return self.eval_count / (self.eval_duration_ns / 1e9)


# ---------- Agent actions (Phase 3 → hardware) ----------


class SpeakAction(BaseModel):
    kind: Literal["speak"] = "speak"
    text: str
    voice: str | None = None


class LogAction(BaseModel):
    kind: Literal["log"] = "log"
    level: Literal["info", "warning", "error"] = "info"
    message: str


class NoopAction(BaseModel):
    kind: Literal["noop"] = "noop"
    reason: str = ""


AgentAction = Annotated[SpeakAction | LogAction | NoopAction, Field(discriminator="kind")]
"""Discriminated union — add new action kinds here as the system grows."""
