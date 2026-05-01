"""Smoke tests for `core/events.py`. Validates the bounded-context contract."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from core.events import (
    AudioEvent,
    BoundingBox,
    LLMRequest,
    LLMResponse,
    SpeakAction,
    VisionEvent,
)


def test_bounding_box_confidence_bounds():
    BoundingBox(x1=0, y1=0, x2=10, y2=10, label="person", confidence=0.9)
    with pytest.raises(ValidationError):
        BoundingBox(x1=0, y1=0, x2=10, y2=10, label="person", confidence=1.5)


def test_vision_event_has_uuid_and_timestamp():
    e = VisionEvent(detections=[])
    assert len(e.event_id) == 36
    assert e.timestamp > 0


def test_audio_event_minimum_fields():
    e = AudioEvent(transcript="hello", confidence=0.9, duration_seconds=1.2)
    assert e.transcript == "hello"
    assert e.language == "en"


def test_llm_response_tokens_per_second():
    r = LLMResponse(
        request_id="x",
        model="llama3:8b",
        text="ok",
        eval_count=100,
        eval_duration_ns=2_000_000_000,  # 2 seconds
    )
    assert r.tokens_per_second == 50.0


def test_llm_response_tps_zero_safe():
    r = LLMResponse(request_id="x", model="phi3:mini", text="")
    assert r.tokens_per_second == 0.0


def test_llm_request_temperature_clamps():
    LLMRequest(model="llama3:8b", user_prompt="hi", temperature=0.5)
    with pytest.raises(ValidationError):
        LLMRequest(model="llama3:8b", user_prompt="hi", temperature=3.0)


def test_speak_action_discriminator():
    a = SpeakAction(text="hi")
    assert a.kind == "speak"
