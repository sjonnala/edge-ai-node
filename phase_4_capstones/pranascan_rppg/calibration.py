"""Pi Camera 3 Wide lens calibration for rPPG.

The Pi Camera 3 Wide has noticeable barrel distortion which:
  (a) shifts the face ROI between frames as the head moves, adding noise,
  (b) makes the per-channel mean unreliable at the edge of the frame.

Standard chessboard calibration with `cv2.calibrateCamera` lets us
undistort frames before ROI extraction. Persist the intrinsics to
`data/pranascan/calibration.npz` so we don't re-run on every restart.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class CameraIntrinsics:
    fx: float
    fy: float
    cx: float
    cy: float
    distortion: list[float]  # [k1, k2, p1, p2, k3]


def load_intrinsics(path: Path) -> CameraIntrinsics:
    """Load saved calibration from .npz; raise if missing."""
    raise NotImplementedError


def calibrate_from_chessboard(image_paths: list[Path]) -> CameraIntrinsics:
    """Run cv2.calibrateCamera over chessboard captures."""
    raise NotImplementedError
