"""rPPG signal processing — turn camera frames into a heart rate estimate.

Pipeline (POS / CHROM family):
    1. Detect face → extract ROI (forehead + cheeks)
    2. For each frame, mean RGB inside ROI → time series R(t), G(t), B(t)
    3. Detrend, normalize, window (10–30 s sliding window)
    4. Apply POS (Plane-Orthogonal-to-Skin) projection → pulse signal s(t)
    5. Bandpass filter 0.7–4.0 Hz (42–240 BPM)
    6. FFT → peak frequency → BPM

Reference: Wang et al. 2017 "Algorithmic Principles of Remote PPG".
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RppgSample:
    timestamp: float
    r_mean: float
    g_mean: float
    b_mean: float


@dataclass
class HeartRateEstimate:
    bpm: float
    snr_db: float
    window_seconds: float


def pos_projection(samples: list[RppgSample]) -> list[float]:
    """POS pulse signal extraction. Stub for now."""
    raise NotImplementedError


def estimate_bpm(samples: list[RppgSample], fs: float = 30.0) -> HeartRateEstimate:
    """End-to-end: samples → BPM."""
    raise NotImplementedError
