# Data Providers

DepthWizard uses pluggable provider interfaces so data sources can be added
or swapped without touching pipeline logic.

## Depth (`backend/app/pipeline/depth.py`)

| Provider | Status | Requires |
|---|---|---|
| `DepthAnythingV2Provider` | Real interface; inference not wired to a checkpoint in this build | Local weights file, path via `DEPTH_ANYTHING_V2_WEIGHTS` |
| `ClassicalMonoDepthProvider` | **Active fallback** | Nothing — pure OpenCV/NumPy |

`get_depth_provider()` picks DAv2 only if a weights file exists on disk at
the configured path; otherwise it returns the classical fallback. No network
call to a model hub happens at runtime.

To wire real DAv2 inference: implement the `torch.hub`/HF forward pass inside
`DepthAnythingV2Provider.estimate()`, guarded by the existing weights-path
check.

## Segmentation (`backend/app/pipeline/segmentation.py`)

Same pattern: `SAM3Provider` (real interface, needs local checkpoint) vs.
`ClassicalSegmentationProvider` (active fallback — watershed + HSV/shape
heuristics for building/tree/road/water).

## Elevation / DEM (`backend/app/geo/providers.py`)

| Provider | Source | Notes |
|---|---|---|
| `UserUploadedDEMProvider` | User-supplied GeoTIFF | **Recommended** — implemented, reprojects via rasterio |
| `BhuvanNRSCProvider` | ISRO Bhuvan/NRSC API | Interface only; requires `BHUVAN_API_URL`/`BHUVAN_API_KEY`; implement per Bhuvan's published API + license terms |
| `SRTMProvider` | Local SRTM tiles | Interface only; requires `SRTM_DIR` of pre-downloaded `.tif`/`.hgt` tiles (per USGS EarthExplorer terms) |
| `NoDEMProvider` | — | Default when nothing else is configured; pipeline stays relative-only |

`get_dem_provider()` tries, in order: user-uploaded file → Bhuvan (if
configured) → SRTM (if configured) → none. **No provider fabricates
elevation data** — unconfigured/unimplemented providers raise or are skipped,
never silently return zeros as if they were real readings (the `NoDEMProvider`
zero-array is explicitly labeled `source="none"` and the pipeline treats that
as "no DEM" rather than "elevation = 0m").

## Earth-observation features (Prithvi-EO-2.0 / Clay)

Not wired in this build (same offline-weights constraint as DAv2/SAM3). The
intended integration point is a new `pipeline/eo_features.py` provider
producing auxiliary per-pixel features (land-cover embeddings, seasonal
context) to feed into `calibration.py`'s confidence scoring — see
`docs/architecture.md`.

## Licensing note

Each provider's docstring states its access/licensing constraint. Do not
enable a network-backed provider without confirming your usage complies with
that source's terms (Bhuvan ToS, Copernicus data policy, USGS EarthExplorer
terms, etc.).
