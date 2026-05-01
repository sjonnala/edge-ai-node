"""Hailo-8 NPU inference wrapper.

The real implementation uses `hailo_platform` (HailoRT Python bindings) which
ships with the Hailo SW suite installed via `hailort_*.deb` on the Pi. On
macOS the HAL gives us a `MockNPU` that returns empty detections.

Loading order:
    1. `VDevice.create()` — opens the Hailo PCIe device.
    2. `HEF(path)` — loads the compiled `.hef` binary.
    3. `vdevice.configure(hef, …)` — configures input/output streams.
    4. Push pre-processed tensors to input streams; pull from output streams.

We hide all of that behind the `core.hardware.NPU` interface so phase code
stays portable.
"""

from __future__ import annotations

from core.config import get_settings
from core.hardware import Frame, get_npu
from core.logging import get_logger

log = get_logger(__name__)


class HailoEngine:
    """Thin facade around the HAL NPU. Holds the loaded HEF for the session."""

    def __init__(self) -> None:
        self._npu = get_npu()
        self._loaded = False

    async def load(self, hef_path: str | None = None) -> None:
        settings = get_settings()
        path = hef_path or str(settings.hailo_hef_path)
        log.info("hailo.load", hef=path)
        await self._npu.load(path)
        self._loaded = True

    async def infer(self, frame: Frame) -> list[dict]:
        if not self._loaded:
            raise RuntimeError("HailoEngine.infer() called before load()")
        return await self._npu.infer(frame)

    async def close(self) -> None:
        await self._npu.close()
        self._loaded = False


async def _main() -> None:
    from core.logging import configure_logging

    configure_logging()
    engine = HailoEngine()
    await engine.load()
    log.info("hailo.ready", note="Mock NPU on macOS; real HEF on Pi.")
    await engine.close()


if __name__ == "__main__":
    import asyncio

    asyncio.run(_main())
