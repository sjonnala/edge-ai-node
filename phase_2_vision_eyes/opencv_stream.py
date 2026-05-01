"""Camera capture wrapper.

On the Pi 5 with Pi Camera Module 3 we *cannot* rely on `cv2.VideoCapture(0)` —
libcamera is the supported stack. We build a GStreamer pipeline string that
OpenCV consumes via the GStreamer backend.

On macOS dev we use `core.hardware.MockCamera` via the HAL factory.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from core.config import Settings, get_settings
from core.hardware import Frame, get_camera
from core.logging import get_logger

log = get_logger(__name__)


def _libcamera_gst_pipeline(settings: Settings) -> str:
    """Build a GStreamer pipeline for libcamerasrc → OpenCV BGR sink."""
    return (
        f"libcamerasrc ! "
        f"video/x-raw,width={settings.camera_width},height={settings.camera_height},"
        f"framerate={settings.camera_fps}/1,format=NV12 ! "
        "videoconvert ! video/x-raw,format=BGR ! appsink drop=true sync=false"
    )


async def stream_frames() -> AsyncIterator[Frame]:
    """Yield frames from whichever backend is configured.

    The HAL factory (`core.hardware.get_camera`) handles macOS-vs-Pi selection;
    this function is the public seam used by the YOLO pipeline below.
    """
    settings = get_settings()
    camera = get_camera(settings)
    log.info("camera.open", backend=settings.camera_backend)
    await camera.open()
    try:
        async for frame in camera.frames():
            yield frame
    finally:
        await camera.close()
        log.info("camera.close")


async def _main() -> None:
    """Smoke test — count frames for 5 seconds, no display."""
    import time

    from core.logging import configure_logging

    configure_logging()
    t0 = time.time()
    n = 0
    async for _ in stream_frames():
        n += 1
        if time.time() - t0 > 5.0:
            break
    print(f"captured {n} frames in 5s ({n / 5:.1f} fps)")


if __name__ == "__main__":
    import asyncio

    asyncio.run(_main())
