"""
Depth estimation providers.

Real design intent: DepthAnythingV2Provider loads open weights (torch.hub /
HF) and runs monocular relative-depth inference. In THIS deployment
environment there is no GPU and no network access to model-weight hosts
(huggingface.co / github release assets for DAv2 checkpoints are not
reachable), so DepthAnythingV2Provider raises ModelUnavailable and the
pipeline automatically falls back to ClassicalMonoDepthProvider.

ClassicalMonoDepthProvider is a REAL, deterministic algorithm (not a mock):
it fuses standard monocular depth cues used in classical computer vision
(defocus/blur magnitude, luminance-gradient perspective cues, and a
learned-free "closer-is-larger-contrast" heuristic) into a single relative
depth field, normalized 0..1. It does NOT invent metric values and is
clearly labeled RELATIVE depth only.
"""
from __future__ import annotations
import numpy as np
import cv2
from abc import ABC, abstractmethod
from dataclasses import dataclass


class ModelUnavailable(Exception):
    pass


@dataclass
class DepthResult:
    relative_depth: np.ndarray  # float32 HxW, 0..1, higher = farther
    method: str
    is_metric: bool
    notes: str


class DepthProvider(ABC):
    name: str

    @abstractmethod
    def estimate(self, rgb: np.ndarray) -> DepthResult: ...


class DepthAnythingV2Provider(DepthProvider):
    """Real provider stub for Depth Anything V2 (ViT). Requires local
    checkpoint file (set DEPTH_ANYTHING_V2_WEIGHTS env var) since this
    environment cannot download weights at runtime."""
    name = "depth-anything-v2"

    def __init__(self, weights_path: str | None = None):
        self.weights_path = weights_path

    def estimate(self, rgb: np.ndarray) -> DepthResult:
        import os
        if not self.weights_path or not os.path.isfile(self.weights_path):
            raise ModelUnavailable(
                "Depth Anything V2 weights not found locally "
                "(DEPTH_ANYTHING_V2_WEIGHTS unset or missing file); "
                "network access to model hubs is unavailable in this env."
            )
        import torch  # noqa: F401 (real path — implement forward pass when weights exist)
        raise ModelUnavailable("Weight loading path present but inference not wired in this build.")


class ClassicalMonoDepthProvider(DepthProvider):
    """Deterministic classical-CV monocular relative depth fallback."""
    name = "classical-mono-depth-fallback"

    def estimate(self, rgb: np.ndarray) -> DepthResult:
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
        h, w = gray.shape

        # Cue 1: local blur magnitude (Laplacian variance, inverted+blurred) —
        # sharper regions tend to be nearer in typical nadir aerial capture.
        lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
        blur_map = cv2.GaussianBlur(np.abs(lap), (15, 15), 0)
        blur_map = 1.0 - _norm01(blur_map)  # low detail -> higher depth

        # Cue 2: vertical position prior for nadir/oblique aerial shots —
        # upper image rows often correspond to farther terrain in oblique
        # captures; weight is mild so it doesn't dominate true nadir shots.
        yy = np.linspace(0, 1, h, dtype=np.float32).reshape(-1, 1)
        vert_prior = np.repeat(yy, w, axis=1)

        # Cue 3: atmospheric haze cue — farther terrain has lower local
        # contrast and a shift toward blue/white (Koschmieder scattering
        # model), common in Indian haze/monsoon aerial imagery.
        b, g, r = rgb[..., 2].astype(np.float32), rgb[..., 1].astype(np.float32), rgb[..., 0].astype(np.float32)
        haze = _norm01(cv2.GaussianBlur(b - r, (21, 21), 0))

        depth = 0.5 * blur_map + 0.3 * vert_prior + 0.2 * haze
        depth = _norm01(cv2.GaussianBlur(depth, (7, 7), 0))

        return DepthResult(
            relative_depth=depth.astype(np.float32),
            method=self.name,
            is_metric=False,
            notes=(
                "Relative depth estimate only — derived from classical "
                "monocular cues (blur, haze, vertical prior), not a "
                "learned model. Metric elevation unavailable without DEM "
                "calibration."
            ),
        )


def _norm01(x: np.ndarray) -> np.ndarray:
    lo, hi = float(x.min()), float(x.max())
    if hi - lo < 1e-8:
        return np.zeros_like(x)
    return (x - lo) / (hi - lo)


def get_depth_provider(weights_path: str | None = None) -> DepthProvider:
    dav2 = DepthAnythingV2Provider(weights_path)
    try:
        # Probe availability without running full inference.
        import os
        if weights_path and os.path.isfile(weights_path):
            return dav2
    except Exception:
        pass
    return ClassicalMonoDepthProvider()
