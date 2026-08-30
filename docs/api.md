# API Reference

Base URL: `http://localhost:8000/api`

## `POST /upload`
Multipart form:
- `file` (required) — RGB image (jpg/png/tiff)
- `dem` (optional) — GeoTIFF DEM for metric calibration

Response: `{"job_id": "abc123"}`

## `GET /status/{job_id}`
Response:
```json
{"job_id": "abc123", "status": "depth|segmentation|calibration|mesh|done|error", "progress": 0-100, "error": null}
```

## `GET /results/{job_id}`
Only valid once `status == "done"`. Response:
```json
{
  "job_id": "abc123",
  "is_metric": false,
  "notes": "Relative depth estimate only — metric elevation unavailable.",
  "dem_source": "none",
  "buildings": [
    {"id": 1, "height_m": null, "confidence": 0.42, "is_metric": false, "bbox": [x,y,w,h], "area_px": 1234}
  ],
  "image_urls": {"original": "...", "depth": "...", "segmentation": "...", "elevation": "...", "confidence": "..."},
  "export_urls": {"depth_png": "...", "height_geotiff": "...", "confidence_png": "...", "buildings_csv": "...", "segmentation_geojson": "...", "mesh_glb": "..."}
}
```

## `GET /file/{job_id}/{filename}`
Serves any generated artifact (PNG/TIFF/CSV/GeoJSON/GLB) for the given job.

## `GET /health`
Liveness check: `{"status": "ok"}`
