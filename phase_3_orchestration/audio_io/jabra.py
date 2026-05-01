"""Jabra Speak 510 wrapper.

The Jabra Speak 510 enumerates as a USB Audio Class device — no proprietary
SDK is needed. We use:

- `sounddevice` for capture (PCM 16k mono works fine for STT)
- `faster-whisper` for STT (CTranslate2; runs on CPU on the Pi)
- `piper-tts` for TTS (lightweight, ARM-friendly)

On macOS dev we use `MockMicrophone` / `MockSpeaker` from `core.hardware` so
the orchestrator's full graph can be exercised without audio hardware.

This module is intentionally thin — it just wires HAL devices into Phase 3
events. Heavy logic (VAD, partial transcripts) belongs in a follow-up.
"""

from __future__ import annotations

import asyncio

from core.bus import bus
from core.events import AudioEvent
from core.hardware import get_microphone, get_speaker
from core.logging import get_logger

log = get_logger(__name__)


async def listen_loop() -> None:
    """Capture from the Jabra mic, run STT, publish `AudioEvent`s."""
    mic = get_microphone()
    await mic.open()
    log.info("audio.listen.start")
    try:
        async for chunk in mic.listen():
            transcript = await _transcribe(chunk)
            if transcript.strip():
                event = AudioEvent(
                    transcript=transcript,
                    confidence=0.95,
                    duration_seconds=len(chunk) / 32000,  # 16k * int16 = 32 kB/s
                )
                await bus.publish(event)
    except asyncio.CancelledError:
        log.info("audio.listen.cancelled")
        raise
    finally:
        await mic.close()


async def speak(text: str, voice: str | None = None) -> None:
    """Synthesise `text` and play through the Jabra speaker (or mock)."""
    speaker = get_speaker()
    log.info("audio.speak", text=text[:80])
    await speaker.speak(text, voice=voice)


async def _transcribe(audio_chunk: bytes) -> str:
    """Stub STT — real implementation calls faster-whisper here.

    Returning empty for the mock chunks so the bus doesn't get spammed.
    """
    return ""
