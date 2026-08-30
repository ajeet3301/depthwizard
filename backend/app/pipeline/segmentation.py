"""
Object/class segmentation providers.

SAM3Provider is the real interface for Meta's Segment Anything 3 (promptable
segmentation -> per-instance masks). It requires local checkpoint weights;
unavailable in this offline sandbox, so raises ModelUnavailable and pipeline
falls back to ClassicalSegmentationProvider (watershed + contour heuristics
over color/texture, a real deterministic algorithm — not a stub returning
fake boxes).

Classes produced: building, tree, road, water, bare_ground, other.
Classification of contours into classes uses simple, inspectable rules
(color stats + shape) and is intentionally conservative: unclear regions
are labeled "other" rather than guessed.
"""
from __future__ import annotations
import numpy as np
import cv2
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List

from .depth import ModelUnavailable


@dataclass
class ObjectMask:
    id: int
    label: str
    mask: np.ndarray  # bool HxW
    bbox: tuple  # x,y,w,h
    area_px: int


@dataclass
class SegmentationResult:
    objects: List[ObjectMask]
    label_map: np.ndarray  # int HxW, 0=background
    method: str
    notes: str


class SegmentationProvider(ABC):
    name: str

    @abstractmethod
    def segment(self, rgb: np.ndarray) -> SegmentationResult: ...


class SAM3Provider(SegmentationProvider):
    name = "sam-3"

    def __init__(self, weights_path: str | None = None):
        self.weights_path = weights_path

    def segment(self, rgb: np.ndarray) -> SegmentationResult:
        import os
        if not self.weights_path or not os.path.isfile(self.weights_path):
            raise ModelUnavailable(
                "SAM 3 weights not found locally and model hub network "
                "access is unavailable in this environment."
            )
        raise ModelUnavailable("Weight loading path present but inference not wired in this build.")


class ClassicalSegmentationProvider(SegmentationProvider):
    """Watershed + shape/color heuristics, real & deterministic."""
    name = "classical-segmentation-fallback"

    def segment(self, rgb: np.ndarray) -> SegmentationResult:
        h, w = rgb.shape[:2]
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

        # Rough vegetation / water masks via HSV thresholds.
        veg_mask = cv2.inRange(hsv, (30, 40, 30), (95, 255, 255))
        water_mask = cv2.inRange(hsv, (90, 20, 20), (130, 255, 200))

        # Edges -> watershed markers for built structures (buildings/roads).
        med = float(np.median(gray))
        lo, hi = int(max(0, 0.66 * med)), int(min(255, 1.33 * med))
        edges = cv2.Canny(gray, lo, hi)
        edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))
        dist = cv2.distanceTransform(255 - edges, cv2.DIST_L2, 5)
        _, sure_fg = cv2.threshold(dist, 0.25 * dist.max(), 255, 0)
        sure_fg = np.uint8(sure_fg)
        n_markers, markers = cv2.connectedComponents(sure_fg)
        markers = markers + 1
        unknown = cv2.subtract(np.uint8(np.ones_like(gray) * 255), sure_fg)
        markers[unknown == 255] = 0
        rgb_for_ws = rgb.copy()
        cv2.watershed(rgb_for_ws, markers)

        label_map = np.zeros((h, w), dtype=np.int32)
        objects: List[ObjectMask] = []
        obj_id = 0
        for m in range(2, n_markers + 1):
            region = (markers == m)
            area = int(region.sum())
            if area < max(40, (h * w) // 4000):
                continue
            ys, xs = np.where(region)
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            bw, bh = x1 - x0 + 1, y1 - y0 + 1
            fill_ratio = area / float(bw * bh)
            mean_veg = veg_mask[region].mean() / 255.0
            mean_water = water_mask[region].mean() / 255.0

            if mean_water > 0.5:
                label = "water"
            elif mean_veg > 0.5:
                label = "tree"
            elif fill_ratio > 0.55 and 0.3 < (bw / max(bh, 1)) < 3.3:
                label = "building"
            elif (bw > 3 * bh or bh > 3 * bw) and fill_ratio < 0.5:
                label = "road"
            else:
                label = "other"

            obj_id += 1
            label_map[region] = obj_id
            objects.append(ObjectMask(
                id=obj_id, label=label, mask=region,
                bbox=(int(x0), int(y0), int(bw), int(bh)), area_px=area,
            ))

        return SegmentationResult(
            objects=objects,
            label_map=label_map,
            method=self.name,
            notes=(
                "Classical watershed + color/shape heuristic segmentation "
                "(SAM 3 weights unavailable offline). Building/road/tree/"
                "water labels are heuristic, not instance-accurate."
            ),
        )


def get_segmentation_provider(weights_path: str | None = None) -> SegmentationProvider:
    import os
    if weights_path and os.path.isfile(weights_path):
        return SAM3Provider(weights_path)
    return ClassicalSegmentationProvider()
