"""YOLOv8 pipeline: Camera → preprocess → Hailo → postprocess → VisionEvent.

This is the long-running coroutine that powers Phase 2. It pushes
`VisionEvent` objects onto `core.bus.bus`; the orchestrator (Phase 3)
subscribes and reacts.

Pipeline stages (each a small, testable function):
    1. `stream_frames()` from `opencv_stream` — async iterator of `Frame`
    2. `preprocess(frame)` — resize + normalize for YOLOv8 (640×640, 0–1 float)
    3. `HailoEngine.infer(frame)` — returns raw output tensors
    4. `postprocess(raw)` — NMS → list[BoundingBox]
    5. `bus.publish(VisionEvent(...))`

Heavy work (preprocess/postprocess) runs in a thread pool so we don't block
the event loop on numpy operations.
"""

from __future__ import annotations

import asyncio

from core.bus import bus
from core.events import BoundingBox, VisionEvent
from core.hardware import Frame
from core.logging import configure_logging, get_logger
from phase_2_vision_eyes.hailo_inference import HailoEngine
from phase_2_vision_eyes.opencv_stream import stream_frames

log = get_logger(__name__)


def preprocess(frame: Frame) -> Frame:
    """Resize + normalize for YOLOv8 (640×640 RGB float32 0..1).

    TODO on Pi: implement with numpy/cv2; on mock pass-through is fine.
    """
    return frame


def postprocess(raw: list[dict], frame: Frame) -> list[BoundingBox]:
    """Convert Hailo raw output → list[BoundingBox] with NMS.

    TODO on Pi: real NMS; on mock the engine returns []
    so we just convert the dict list to typed boxes.
    """
    return [
        BoundingBox(
            x1=int(d["x1"]),
            y1=int(d["y1"]),
            x2=int(d["x2"]),
            y2=int(d["y2"]),
            label=d["label"],
            confidence=float(d["confidence"]),
        )
        for d in raw
    ]


async def run_pipeline() -> None:
    """Long-running pipeline. Cancel the task to stop it."""
    configure_logging()
    engine = HailoEngine()
    await engine.load()
    log.info("yolo.pipeline.start")
    try:
        async for frame in stream_frames():
            prepped = preprocess(frame)
            raw = await engine.infer(prepped)
            detections = postprocess(raw, frame)
            event = VisionEvent(
                source="mock_camera",
                detections=detections,
            )
            await bus.publish(event)
    except asyncio.CancelledError:
        log.info("yolo.pipeline.cancelled")
        raise
    finally:
        await engine.close()
        log.info("yolo.pipeline.stop")


if __name__ == "__main__":
    asyncio.run(run_pipeline())
