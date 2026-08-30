# Demo Data

`sample_village.png` is a **synthetic** 512×512 aerial-style scene (not a real
location) generated with OpenCV for smoke-testing the pipeline without needing
real satellite imagery: building blocks, a road grid, a tree cluster, and a
water body, over a textured ground base.

## Try it

```bash
curl -F "file=@demo/sample_village.png" http://localhost:8000/api/upload
# -> {"job_id": "..."}
curl http://localhost:8000/api/status/<job_id>
curl http://localhost:8000/api/results/<job_id>
```

Or use the web UI at http://localhost:5173 and drop the file into the
upload zone.

## Using real Indian aerial/satellite imagery

For real results, use:
- Bhuvan (NRSC/ISRO) high-resolution ortho imagery — requires a Bhuvan account
  and is subject to its terms of use.
- Sentinel-2 (ESA Copernicus) — free, 10m resolution, good for regional/rural scenes.
- Your own drone/aerial RGB capture.

Attach a GeoTIFF DEM (SRTM 30m or Bhuvan DEM) via the "Attach DEM" control in
the UI, or the `dem` form field on `/api/upload`, to get metric elevation
instead of relative-depth-only output.
