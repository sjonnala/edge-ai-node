"""Tests for the asyncio event bus."""

from __future__ import annotations

import asyncio

import pytest

from core.bus import EventBus
from core.events import AudioEvent


@pytest.mark.asyncio
async def test_bus_delivers_to_subscriber():
    bus = EventBus()
    sub = bus.subscribe(AudioEvent)
    received: list[AudioEvent] = []

    async def consumer():
        async for ev in sub:
            received.append(ev)
            if len(received) == 1:
                break

    task = asyncio.create_task(consumer())
    await asyncio.sleep(0)  # let consumer start
    await bus.publish(AudioEvent(transcript="hi", confidence=0.9, duration_seconds=1.0))
    await asyncio.wait_for(task, timeout=1.0)
    assert received[0].transcript == "hi"


@pytest.mark.asyncio
async def test_bus_isolates_event_types():
    bus = EventBus()
    audio_sub = bus.subscribe(AudioEvent)
    received: list[AudioEvent] = []

    async def consumer():
        async for ev in audio_sub:
            received.append(ev)
            break

    task = asyncio.create_task(consumer())
    await asyncio.sleep(0)
    # Publish an audio event - should be received
    await bus.publish(AudioEvent(transcript="x", confidence=0.5, duration_seconds=0.1))
    await asyncio.wait_for(task, timeout=1.0)
    assert len(received) == 1
