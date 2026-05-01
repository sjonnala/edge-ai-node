"""Shared domain model for the Edge AI Node.

The four phases never talk to each other directly. They publish and subscribe
to typed events on the bus defined here. This module is the only dependency
shared across phase boundaries.
"""

from core.config import Settings, get_settings
from core.events import (
    AgentAction,
    AudioEvent,
    LLMRequest,
    LLMResponse,
    SpeakAction,
    VisionEvent,
)

__all__ = [
    "AgentAction",
    "AudioEvent",
    "LLMRequest",
    "LLMResponse",
    "Settings",
    "SpeakAction",
    "VisionEvent",
    "get_settings",
]
