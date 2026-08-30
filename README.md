# DepthWizard

Upload one aerial/satellite RGB image (India-optimized) and get:
**Image → Depth → Height → 3D Terrain → Flythrough**

A real, working end-to-end prototype — not a mockup. Every number shown
(depth, height, confidence) is computed from the actual uploaded image; no
values are invented. See [Honesty & Limitations](#honesty--limitations).

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api (docs: `docs/api.md`)

Try it immediately with the bundled synthetic demo image: `demo/sample_village.png`.

## Quick start (manual, no Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt --break-system-packages   # or use a venv
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev   # http://localhost:5173, proxies /api to :8000
```

## Pipeline

```
RGB Image → Depth Anything V2 (or classical fallback) → Relative Depth
          → SAM 3 (or classical fallback) → Object Masks
          → DEM/GCP (Bhuvan/SRTM/user GeoTIFF, optional) → Hybrid Calibration
          → Height Map + Confidence Map → 3D Mesh (GLB) → Three.js Flythrough
```

Full details: `docs/architecture.md`, `docs/data_providers.md`.

## Honesty & Limitations

This build runs in an offline sandbox with **no GPU and no network access to
model-weight hosts** (Hugging Face, PyTorch Hub) or **Bhuvan/NRSC's API**.
Rather than fake it:

- **Depth Anything V2** and **SAM 3** are implemented as real, swappable
  provider interfaces (`backend/app/pipeline/depth.py`,
  `segmentation.py`). With no local checkpoint configured they raise
  `ModelUnavailable`, and the pipeline automatically uses a **documented
  classical computer-vision fallback** (blur/haze/perspective cues for depth;
  watershed + color/shape heuristics for segmentation) — real algorithms,
  clearly labeled as fallbacks, not neural-network output.
- **Metric height/elevation is only ever produced when a real DEM is
  supplied** (upload a GeoTIFF). Without one, every building card shows
  "Relative depth only — height unavailable" and the API's `is_metric` flag
  is `false`. No confidence value is hard-coded — it's derived per-object
  from measurable depth homogeneity and edge sharpness.
- To use the real models: drop checkpoint files somewhere the backend can
  read, point `DEPTH_ANYTHING_V2_WEIGHTS` / `SAM3_WEIGHTS` at them, and
  implement the forward pass in the two provider classes (the exact
  integration point is marked with a `raise ModelUnavailable(...)` you
  replace). No other code changes needed.
- This is a **prototype for exploration and visualization**, not a
  survey-grade measurement tool. It never claims single-image estimation is
  survey-grade.

## Project layout

```
backend/    FastAPI + PyTorch-ready pipeline (Rasterio/GDAL for GIS, trimesh for meshes)
frontend/   React + TypeScript + Vite + Three.js
demo/       Synthetic sample image + usage notes
docs/       architecture.md, data_providers.md, api.md
```

## Tests

```bash
cd backend
pytest tests/ -q
```
Covers: depth provider output bounds, segmentation labels, calibration's
no-DEM/with-DEM honesty rules, and a full upload→poll→results→file-download
integration test against a running FastAPI app.

## Exports

Depth PNG · Height GeoTIFF · Confidence map PNG · Building-height CSV ·
Segmentation GeoJSON · 3D mesh (GLB) — all downloadable from the Analysis tab.

## License

Prototype code for demonstration purposes. Respect the license/ToS of any
third-party imagery or elevation data you connect (Bhuvan, Sentinel, SRTM,
etc.) — see `docs/data_providers.md`.
