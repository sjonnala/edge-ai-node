"""Hardware Abstraction Layer (HAL).

Each hardware capability is an abstract interface with two implementations:
a `Mock*` for local laptop dev (no Pi hardware) and a `Pi*` that wraps the
real driver. The factory functions at the bottom select the right impl based
on `core.config.Settings`.

Design principle: phase modules import only the abstract interface and the
factory. They never import a concrete `Pi*` class — that's how the same code
runs on macOS and on the Pi 5 with no conditionals.
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass

import sounddevice as sd

from core.audio_device import find_jabra_device_index
from core.config import Settings, get_settings
from core.logging import get_logger

log = get_logger(__name__)


# ---------- Camera ----------


@dataclass
class Frame:
    """A single video frame. `data` is bytes for HAL-agnostic transport;
    callers convert to numpy/cv2 image as needed at the edge of the system.
    """

    width: int
    height: int
    data: bytes
    timestamp: float


class Camera(ABC):
    @abstractmethod
    async def open(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def frames(self) -> AsyncIterator[Frame]: ...


class MockCamera(Camera):
    """Emits a synthetic black frame at the configured FPS — used on macOS."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._running = False

    async def open(self) -> None:
        self._running = True

    async def close(self) -> None:
        self._running = False

    async def frames(self) -> AsyncIterator[Frame]:
        w, h = self._settings.camera_width, self._settings.camera_height
        period = 1.0 / max(1, self._settings.camera_fps)
        empty = bytes(w * h * 3)
        while self._running:
            yield Frame(width=w, height=h, data=empty, timestamp=asyncio.get_event_loop().time())
            await asyncio.sleep(period)


# ---------- NPU (Hailo-8) ----------


class NPU(ABC):
    @abstractmethod
    async def load(self, hef_path: str) -> None: ...

    @abstractmethod
    async def infer(self, frame: Frame) -> list[dict]: ...

    @abstractmethod
    async def close(self) -> None: ...


class MockNPU(NPU):
    """Returns an empty detection list — useful for smoke-testing on a laptop."""

    async def load(self, hef_path: str) -> None:
        return None

    async def infer(self, frame: Frame) -> list[dict]:
        return []

    async def close(self) -> None:
        return None


# ---------- Microphone ----------


class Microphone(ABC):
    @abstractmethod
    async def open(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def listen(self) -> AsyncIterator[bytes]:
        """Yield audio chunks (PCM int16) at the configured sample rate."""


class MockMicrophone(Microphone):
    async def open(self) -> None:
        return None

    async def close(self) -> None:
        return None

    async def listen(self) -> AsyncIterator[bytes]:
        # Yield silence forever — keeps the orchestrator loop alive in dev.
        while True:
            await asyncio.sleep(1.0)
            yield b"\x00\x00" * 16000


class JabraMicrophone(Microphone):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.device_idx = find_jabra_device_index(is_input=True)
        self.queue: asyncio.Queue[bytes] = asyncio.Queue()
        self.stream: sd.RawInputStream | None = None
        self.loop = asyncio.get_event_loop()

    def _callback(self, indata: bytes, frames: int, time: object, status: sd.CallbackFlags) -> None:
        if status:
            log.warning("audio.mic.status", status=str(status))
        self.loop.call_soon_threadsafe(self.queue.put_nowait, bytes(indata))

    async def open(self) -> None:
        self.stream = sd.RawInputStream(
            device=self.device_idx,
            samplerate=self.settings.audio_sample_rate,
            channels=1,
            dtype="int16",
            callback=self._callback,
        )
        self.stream.start()

    async def close(self) -> None:
        if self.stream:
            self.stream.stop()
            self.stream.close()

    async def listen(self) -> AsyncIterator[bytes]:
        while True:
            chunk = await self.queue.get()
            yield chunk


# ---------- Speaker ----------


class Speaker(ABC):
    @abstractmethod
    async def speak(self, text: str, voice: str | None = None) -> None: ...


class MockSpeaker(Speaker):
    async def speak(self, text: str, voice: str | None = None) -> None:
        # Print to stdout instead of synthesising audio — visible in dev logs.
        log.info("mock_speaker.speak", voice=voice or "default", text=text)


class JabraSpeaker(Speaker):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.device_idx = find_jabra_device_index(is_input=False)

    async def speak(self, text: str, voice: str | None = None) -> None:
        log.info("jabra_speaker.speak", text=text[:80])
        # TODO: Implement real TTS (e.g. piper-tts) converting text to PCM, 
        # then playing it via sd.RawOutputStream.
        # For now, just logging to show the device is wired.
        pass


# ---------- Factories ----------


def get_camera(settings: Settings | None = None) -> Camera:
    settings = settings or get_settings()
    if settings.camera_backend == "mock":
        return MockCamera(settings)
    # Pi-only branches — imported lazily so the laptop dev env doesn't need
    # picamera2 installed. A real implementation would live in
    # `core/_pi_drivers.py` and be wired in here.
    raise NotImplementedError(
        f"camera_backend={settings.camera_backend!r} requires Pi drivers; "
        "implement in core/_pi_drivers.py before deploying."
    )


def get_npu(settings: Settings | None = None) -> NPU:
    settings = settings or get_settings()
    # On macOS we always return MockNPU. On the Pi we'd check hailortcli.
    return MockNPU()


def get_microphone(settings: Settings | None = None) -> Microphone:
    settings = settings or get_settings()
    if settings.audio_input_backend == "mock":
        return MockMicrophone()
    elif settings.audio_input_backend == "jabra":
        return JabraMicrophone(settings)
    raise NotImplementedError(
        f"audio_input_backend={settings.audio_input_backend!r} requires real driver."
    )


def get_speaker(settings: Settings | None = None) -> Speaker:
    settings = settings or get_settings()
    if settings.audio_output_backend == "mock":
        return MockSpeaker()
    elif settings.audio_output_backend == "jabra":
        return JabraSpeaker(settings)
    raise NotImplementedError(
        f"audio_output_backend={settings.audio_output_backend!r} requires real driver."
    )
