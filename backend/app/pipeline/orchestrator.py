from __future__ import annotations
import os
import json
import numpy as np
import cv2
from dataclasses import asdict

from .depth import get_depth_provider
from .segmentation import get_segmentation_provider
from .calibration import calibrate
from .mesh import build_terrain_mesh
from . import exports
from ..geo.providers import get_dem_provider
from ..db.database import SessionLocal, Job

JOBS_DIR = os.getenv("DEPTHWIZARD_JOBS_DIR", "./jobs")


def _job_dir(job_id: str) -> str:
    d = os.path.join(JOBS_DIR, job_id)
    os.makedirs(d, exist_ok=True)
    return d


def _set_status(job_id: str, status: str, progress: int, **fields):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        job.status = status
        job.progress = progress
        for k, v in fields.items():
            setattr(job, k, v)
        db.commit()
    finally:
        db.close()


def run_pipeline(job_id: str, image_path: str, dem_path: str | None, weights_cfg: dict):
    jd = _job_dir(job_id)
    try:
        _set_status(job_id, "depth", 5)
        rgb = cv2.cvtColor(cv2.imread(image_path), cv2.COLOR_BGR2RGB)

        depth_provider = get_depth_provider(weights_cfg.get("depth_anything_v2"))
        depth_result = depth_provider.estimate(rgb)
        exports.save_gray_png(depth_result.relative_depth, os.path.join(jd, "depth.png"), colormap="turbo")
        _set_status(job_id, "segmentation", 30)

        seg_provider = get_segmentation_provider(weights_cfg.get("sam3"))
        seg_result = seg_provider.segment(rgb)
        seg_vis = _label_map_to_rgb(seg_result.label_map, seg_result.objects)
        cv2.imwrite(os.path.join(jd, "segmentation.png"), cv2.cvtColor(seg_vis, cv2.COLOR_RGB2BGR))
        _set_status(job_id, "calibration", 55)

        dem_provider = get_dem_provider(dem_path)
        dem_result = None
        try:
            if dem_provider.is_available() and dem_provider.name != "none":
                dem_result = dem_provider.fetch(bounds_wgs84=(0, 0, 0, 0), shape=rgb.shape[:2])
        except Exception:
            dem_result = None
        dem_arr = dem_result.elevation_m if dem_result else None

        calib = calibrate(depth_result, seg_result, dem_arr)
        exports.save_gray_png(calib.confidence_map, os.path.join(jd, "confidence.png"), colormap="turbo")
        if calib.is_metric and calib.surface_elevation_m is not None:
            norm_elev = _norm01(calib.surface_elevation_m)
            exports.save_gray_png(norm_elev, os.path.join(jd, "elevation.png"), colormap="turbo")
            exports.save_height_geotiff(calib.surface_elevation_m, os.path.join(jd, "height.tif"))
        else:
            exports.save_gray_png(1.0 - calib.height_map_relative, os.path.join(jd, "elevation.png"), colormap="turbo")

        exports.save_building_csv(calib.buildings, os.path.join(jd, "buildings.csv"))
        exports.save_segmentation_geojson(seg_result.objects, os.path.join(jd, "segmentation.geojson"))

        _set_status(job_id, "mesh", 80)
        height_for_mesh = (calib.surface_elevation_m if calib.is_metric and calib.surface_elevation_m is not None
                            else (1.0 - calib.height_map_relative))
        build_terrain_mesh(
            height_map=_norm01(height_for_mesh) if not calib.is_metric else height_for_mesh,
            texture_rgb=rgb, out_path=os.path.join(jd, "terrain.glb"),
            z_scale=25.0 if not calib.is_metric else 1.0,
        )

        meta = {
            "is_metric": calib.is_metric,
            "notes": calib.notes,
            "dem_source": dem_result.source if dem_result else "none",
            "depth_method": depth_result.method,
            "segmentation_method": seg_result.method,
            "buildings": [
                {"id": b.id, "height_m": b.height_m, "confidence": b.confidence,
                 "is_metric": b.is_metric, "bbox": list(b.bbox), "area_px": b.area_px}
                for b in calib.buildings
            ],
        }
        with open(os.path.join(jd, "meta.json"), "w") as f:
            json.dump(meta, f)
        cv2.imwrite(os.path.join(jd, "original.png"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))

        _set_status(job_id, "done", 100, is_metric=int(calib.is_metric), notes=calib.notes,
                    buildings_json=meta["buildings"], dem_source=meta["dem_source"])
    except Exception as e:
        _set_status(job_id, "error", 0, error=str(e))
        raise


def _norm01(x: np.ndarray) -> np.ndarray:
    lo, hi = float(np.min(x)), float(np.max(x))
    if hi - lo < 1e-8:
        return np.zeros_like(x, dtype=np.float32)
    return ((x - lo) / (hi - lo)).astype(np.float32)


def _label_map_to_rgb(label_map: np.ndarray, objects) -> np.ndarray:
    colors = {"building": (230, 80, 80), "tree": (60, 160, 70), "road": (120, 120, 120),
              "water": (60, 110, 220), "other": (200, 180, 60)}
    h, w = label_map.shape
    out = np.zeros((h, w, 3), dtype=np.uint8)
    by_id = {o.id: o.label for o in objects}
    for oid, label in by_id.items():
        out[label_map == oid] = colors.get(label, (150, 150, 150))
    return out
