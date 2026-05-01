"""Filtering layer between Phase 2 and the agent.

Subscribes to all `VisionEvent`s on the bus, applies cheap rules
(confidence threshold, label allowlist, dedupe window), and yields only
"interesting" events. The agent's vision tool consumes this iterator instead
of the raw bus subscription.

Why a separate layer? It keeps the LangGraph agent declarative (it shouldn't
care about confidence thresholds) and lets us tune wake behaviour without
touching prompts or the agent graph.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator

from core.bus import bus
from core.events import VisionEvent
from core.logging import get_logger

log = get_logger(__name__)


# Reasonable defaults — tune after first integration test on the Pi.
DEFAULT_MIN_CONFIDENCE = 0.55
DEFAULT_DEDUPE_SECONDS = 2.0
DEFAULT_INTERESTING_LABELS = frozenset(
    {"person", "cat", "dog", "cell phone", "laptop", "book", "cup"}
)


class TriggerFilter:
    def __init__(
        self,
        min_confidence: float = DEFAULT_MIN_CONFIDENCE,
        dedupe_seconds: float = DEFAULT_DEDUPE_SECONDS,
        interesting_labels: frozenset[str] = DEFAULT_INTERESTING_LABELS,
    ) -> None:
        self.min_confidence = min_confidence
        self.dedupe_seconds = dedupe_seconds
        self.interesting_labels = interesting_labels
        self._last_emitted: dict[str, float] = {}

    def should_emit(self, event: VisionEvent) -> bool:
        relevant = [
            d
            for d in event.detections
            if d.label in self.interesting_labels and d.confidence >= self.min_confidence
        ]
        if not relevant:
            return False
        now = time.time()
        # If any relevant label hasn't fired recently, emit.
        for d in relevant:
            last = self._last_emitted.get(d.label, 0.0)
            if now - last >= self.dedupe_seconds:
                self._last_emitted[d.label] = now
                return True
        return False

    async def stream(self) -> AsyncIterator[VisionEvent]:
        async for event in bus.subscribe(VisionEvent):
            if self.should_emit(event):
                log.info(
                    "vision.trigger",
                    labels=[d.label for d in event.detections],
                )
                yield event
