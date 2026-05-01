# YOLOv8 → Hailo HEF compilation

This directory holds notes, calibration data references, and any helper
scripts for compiling YOLOv8 PyTorch weights into a Hailo Executable Format
(`.hef`) that the Pi can run on the Hailo-8 NPU.

## Tools required (Linux x86 host, NOT the Pi)

The Hailo Dataflow Compiler runs on x86 Linux. It does not run on ARM, so
you compile on a workstation and copy the resulting `.hef` to the Pi.

```
hailo_dfc_python_api  >= 3.27
hailo_model_zoo       (optional but useful: ships pre-built recipes)
onnx                  >= 1.13
ultralytics           >= 8.2  (for the export step)
```

## Pipeline

```
yolov8s.pt  --[ultralytics export]-->  yolov8s.onnx
yolov8s.onnx  --[hailo parser]-->       yolov8s.har
yolov8s.har   --[hailo optimize]-->     yolov8s_q.har    (INT8 quantized)
yolov8s_q.har --[hailo compiler]-->     yolov8s.hef      (deployable)
```

## Calibration data

`hailo optimize` needs ~64–256 representative images so the quantizer can
choose good per-tensor scales. Don't reuse training data — use captures from
the Pi Camera in the actual deployment scene if possible. Store a manifest
(`calibration_manifest.txt`) but **not** the raw images (they're in
`.gitignore`).

## Shortcut: Hailo Model Zoo

If you don't need a custom-trained YOLOv8, the Hailo Model Zoo distributes a
pre-compiled `yolov8s.hef`:

```
git clone https://github.com/hailo-ai/hailo_model_zoo
hailomz download --hw-arch hailo8 --model yolov8s
# → yolov8s.hef in your CWD
```

Drop it at `phase_2_vision_eyes/models/compiled/yolov8s.hef` and the
`HAILO_HEF_PATH` env var picks it up.
