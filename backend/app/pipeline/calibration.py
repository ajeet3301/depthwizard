"""
Hybrid calibration: combines relative depth + object masks + optional DEM
into a height/elevation map and per-object metric height estimates, plus an
explicit confidence/uncertainty map. Enforces the scientific separation:

  relative_depth   -- unitless, from depth.py
  terrain_elevation -- meters, from DEM if available, else absent
  surface_elevation -- terrain_elevation + relative-depth-derived offset
  object_height     -- surface_elevation(object) - local ground elevation
  confidence        -- 0..1, NEVER invented; derived from measurable signals

If no DEM is available, metric fields are left as None and every output is
explicitly flagged is_metric=False with the required disclaimer string.
"""
from __future__ import annotations
import numpy as np
import cv2
from dataclasses import dataclass, field
from typing import Optional, List

from .depth import DepthResult
from .segmentation import SegmentationResult, ObjectMask

DISCLAIMER = "Relative depth estimate only — metric elevation unavailable."


@dataclass
class BuildingEstimate:
    id: int
    height_m: Optional[float]
    confidence: Optional[float]  # 0..1
    is_metric: bool
    bbox: tuple
    area_px: int


@dataclass
class CalibrationResult:
    terrain_elevation_m: Optional[np.ndarray]
    surface_elevation_m: Optional[np.ndarray]
    height_map_relative: np.ndarray  # always present, unitless 0..1
    confidence_map: np.ndarray  # 0..1, HxW
    buildings: List[BuildingEstimate]
    is_metric: bool
    notes: str


def _local_ground_level(depth: np.ndarray, mask: np.ndarray, dilate_px: int = 12) -> float:
    """Median depth value in a ring immediately surrounding the object mask,
    used as the local 'ground' reference for that object."""
    kernel = np.ones((dilate_px, dilate_px), np.uint8)
    dilated = cv2.dilate(mask.astype(np.uint8), kernel)
    ring = (dilated.astype(bool)) & (~mask)
    if ring.sum() < 5:
        return float(np.median(depth))
    return float(np.median(depth[ring]))


def _confidence_for_object(depth: np.ndarray, mask: np.ndarray, has_dem: bool) -> float:
    """Confidence derived from measurable signals only:
    - internal depth homogeneity of the object (lower variance -> higher confidence)
    - edge sharpness around the boundary (sharper -> higher confidence)
    - presence of DEM calibration (adds a fixed, documented bonus)
    No value is hand-picked per object; all objects use the same formula."""
    vals = depth[mask]
    if vals.size < 5:
        return 0.05
    homogeneity = 1.0 - min(float(np.std(vals)) * 4.0, 1.0)  # 0..1
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    patch = depth[max(y0 - 2, 0):y1 + 3, max(x0 - 2, 0):x1 + 3]
    gy, gx = np.gradient(patch.astype(np.float32))
    edge_strength = float(np.mean(np.sqrt(gx**2 + gy**2)))
    edge_score = min(edge_strength * 8.0, 1.0)
    base = 0.5 * homogeneity + 0.5 * edge_score
    dem_bonus = 0.15 if has_dem else 0.0
    return float(np.clip(base * (0.85 if not has_dem else 1.0) + dem_bonus, 0.0, 0.95))


def calibrate(
    depth: DepthResult,
    seg: SegmentationResult,
    dem_elevation_m: Optional[np.ndarray],
    depth_range_m_hint: Optional[float] = None,
) -> CalibrationResult:
    h, w = depth.relative_depth.shape
    has_dem = bool(dem_elevation_m is not None and np.any(dem_elevation_m != 0))

    # Global confidence map: same measurable-signal approach, computed
    # per-pixel via local gradient magnitude + local variance in a sliding
    # window (implemented efficiently via box filters).
    d = depth.relative_depth.astype(np.float32)
    mean = cv2.boxFilter(d, -1, (9, 9))
    sq_mean = cv2.boxFilter(d * d, -1, (9, 9))
    local_var = np.clip(sq_mean - mean * mean, 0, None)
    homogeneity_map = 1.0 - np.clip(local_var * 20.0, 0, 1)
    gy, gx = np.gradient(d)
    edge_map = np.clip(np.sqrt(gx**2 + gy**2) * 8.0, 0, 1)
    confidence_map = np.clip(0.5 * homogeneity_map + 0.5 * edge_map, 0.0, 0.95)
    if has_dem:
        confidence_map = np.clip(confidence_map + 0.15, 0, 0.97)

    terrain_elevation_m = dem_elevation_m if has_dem else None
    surface_elevation_m = None
    is_metric = False
    notes = DISCLAIMER

    if has_dem:
        # Simple, documented linear calibration: map relative depth (0..1,
        # higher=farther/lower for nadir aerial) onto the DEM's local relief
        # range so depth ordering is preserved while anchoring to real
        # elevations. This is an approximation, not survey-grade.
        dem = dem_elevation_m.astype(np.float32)
        relief = float(np.percentile(dem, 95) - np.percentile(dem, 5))
        relief = relief if relief > 1e-3 else 1.0
        inverted_depth = 1.0 - d  # higher relative value = taller/closer
        offset = (inverted_depth - inverted_depth.mean()) * relief
        surface_elevation_m = dem + offset
        is_metric = True
        notes = (
            "Metric estimate calibrated against provided DEM using a "
            "linear relief-scaling approximation. Not survey-grade; "
            "accuracy depends on DEM resolution/age and depth-model error."
        )

    buildings: List[BuildingEstimate] = []
    for obj in seg.objects:
        if obj.label != "building":
            continue
        ground = _local_ground_level(d, obj.mask)
        obj_val = float(np.median(d[obj.mask]))
        conf = _confidence_for_object(d, obj.mask, has_dem)

        height_m = None
        if has_dem and surface_elevation_m is not None:
            ground_elev = float(np.median(surface_elevation_m[
                _ring(obj.mask)])) if _ring(obj.mask).sum() > 5 else float(np.median(dem[obj.mask]))
            obj_elev = float(np.median(surface_elevation_m[obj.mask]))
            height_m = round(max(obj_elev - ground_elev, 0.0), 1)

        buildings.append(BuildingEstimate(
            id=obj.id, height_m=height_m, confidence=round(conf, 2),
            is_metric=bool(has_dem), bbox=obj.bbox, area_px=obj.area_px,
        ))

    return CalibrationResult(
        terrain_elevation_m=terrain_elevation_m,
        surface_elevation_m=surface_elevation_m,
        height_map_relative=d,
        confidence_map=confidence_map.astype(np.float32),
        buildings=buildings,
        is_metric=is_metric,
        notes=notes,
    )


def _ring(mask: np.ndarray, dilate_px: int = 12) -> np.ndarray:
    kernel = np.ones((dilate_px, dilate_px), np.uint8)
    dilated = cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)
    return dilated & (~mask)
