# Phase 2 — Edge Deep Learning & Vision (The Eyes)

**Bounded context:** capture frames from the Pi Camera Module 3, run them
through a YOLOv8 model accelerated by the Waveshare Hailo-8 NPU, and emit
`VisionEvent` to the bus.

## Outputs (the contract)

`VisionEvent` (defined in `core/events.py`) — that's it. Phase 3 is the only
consumer; if you find this module importing from `phase_3_*`, that's a smell.

## Modules

| File | Purpose |
|------|---------|
| `opencv_stream.py` | Camera capture via libcamera GStreamer pipeline (Pi) or mock (Mac). |
| `hailo_inference.py` | Loads `.hef` and runs inference behind the HAL NPU interface. |
| `yolo_pipeline.py` | The long-running coroutine that ties the stages together. |
| `models/compilation/` | Notes & scripts for compiling YOLOv8 → ONNX → HEF. |

## YOLOv8 compilation flow (the gotcha)

YOLOv8 is **not** natively supported by HailoRT. You compile it through the
Hailo Dataflow Compiler (DFC). High level:

1. Train / download YOLOv8 PyTorch weights.
2. Export to ONNX with Ultralytics: `yolo export model=yolov8s.pt format=onnx opset=11`.
3. Run Hailo DFC: `hailo parser onnx yolov8s.onnx → yolov8s.har`.
4. Optimize: `hailo optimize yolov8s.har --calib-set-path <calibration imgs>`.
5. Compile: `hailo compiler yolov8s_optimized.har → yolov8s.hef`.
6. Drop the `.hef` into `models/compiled/yolov8s.hef`.

Hailo Model Zoo ships a pre-compiled YOLOv8s `.hef`, so for first-light you
can skip steps 1–5 and just download from the Model Zoo.

## Running

```bash
# Mac dev — mock camera, mock NPU; smoke test pipeline wiring
uv run python -m phase_2_vision_eyes.yolo_pipeline

# Pi 5 — real libcamera + Hailo
CAMERA_BACKEND=libcamera uv run python -m phase_2_vision_eyes.yolo_pipeline
```
