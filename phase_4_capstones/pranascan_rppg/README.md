# PranaScan — remote photoplethysmography (rPPG)

Estimate heart rate from the Pi Camera feed alone — no contact, no
wearable. Camera + face → mean RGB time series → POS algorithm → BPM.

## Pipeline

```
Pi Camera 3 (Wide)
        |
        v
   Calibration ───────►  undistort frames (one-time intrinsics)
        |
        v
  Face & ROI detector  (forehead + both cheeks)
        |
        v
  RGB mean per frame  →  R(t), G(t), B(t)  (typically 30 FPS, 30 s window)
        |
        v
  Detrend + normalize → POS projection → pulse signal s(t)
        |
        v
  Bandpass 0.7–4.0 Hz → FFT → peak → BPM
```

## Why the Wide lens needs special care

Pi Camera 3 Wide has measurable barrel distortion. Without undistortion,
the face ROI shifts between frames as the head moves, adding noise that
swamps the rPPG signal (which is already in the 0.5–2% reflectance range).
Run `calibration.calibrate_from_chessboard` once with ~30 chessboard
captures and persist intrinsics to `data/pranascan/calibration.npz`.

## Modules

| File | Purpose |
|------|---------|
| `calibration.py` | Lens intrinsics + undistortion (one-time setup). |
| `signal_processing.py` | POS projection, bandpass, FFT → BPM. |
| `notebooks/` | Jupyter exploration; cleaned-up code graduates to .py. |

## Running

This capstone is research-grade — start in a notebook, not a script.

```bash
uv sync --extra pranascan --extra eyes
uv run jupyter lab phase_4_capstones/pranascan_rppg/notebooks/
```

## Roadmap

1. Capture 60 s reference video at 30 FPS in steady lighting.
2. Implement and unit-test `pos_projection` against a known clip.
3. Compare against ground-truth pulse oximeter (e.g. fingertip SpO2).
4. Tune ROI detection latency for live mode (<200 ms per frame on Pi 5 CPU).
5. Decide whether the model needs MediaPipe Face Mesh (quality) or just Haar (latency).
