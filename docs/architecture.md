# Architecture

```
RGB Image
   |
   v
Depth Provider (Depth Anything V2 real interface / classical fallback ACTIVE)
   |
   v
Relative Depth  ----+
                     |
Segmentation Provider (SAM 3 real interface / classical fallback ACTIVE)
   |                 |
   v                 v
Object Masks    Hybrid Calibration <---- DEM Provider (user GeoTIFF / Bhuvan / SRTM / none)
                     |
                     v
        Height Map + Confidence Map + Building Heights
                     |
                     v
              3D Mesh (trimesh -> GLB, textured)
                     |
                     v
        Three.js Viewer (orbit / zoom / pan / WASD / flythrough)
```

## Scientific field separation (enforced in code)

`calibration.py` keeps five concepts distinct and never conflates them:

- **relative_depth** — unitless 0..1 output of the depth provider.
- **terrain_elevation_m** — meters, only present if a DEM was supplied.
- **surface_elevation_m** — terrain + depth-derived offset, only if DEM present.
- **object_height_m** (per building) — `surface_elevation_m(object) -
  local_ground_elevation`, `None` when no DEM.
- **confidence** — 0..1, computed from measurable signals (local depth
  variance + edge sharpness, +fixed bonus if DEM-calibrated). Never a
  hand-picked or default number.

If no DEM is available, every metric field is `None`/absent and the API
response's `notes` field is exactly:
`"Relative depth estimate only — metric elevation unavailable."`

## Module layout

```
backend/
  app/
    pipeline/      depth.py, segmentation.py, calibration.py, mesh.py, exports.py, orchestrator.py
    geo/           providers.py (DEM sources)
    models/        schemas.py (Pydantic API models)
    api/           routes.py
    db/            database.py (SQLite job table)
    main.py
  tests/
frontend/
  src/
    components/    Upload.tsx, Processing.tsx, Results.tsx, Viewer3D.tsx
    lib/           api.ts
    App.tsx
```

## Extending with real model weights

1. Place checkpoint files somewhere accessible to the backend container.
2. Set `DEPTH_ANYTHING_V2_WEIGHTS` / `SAM3_WEIGHTS` env vars to those paths.
3. Implement the forward pass inside `DepthAnythingV2Provider.estimate()` /
   `SAM3Provider.segment()` (currently raise `ModelUnavailable` after the
   weights-file check, marking exactly where inference code goes).
4. No other pipeline code needs to change — `orchestrator.py` calls providers
   through the abstract interface only.
