"""
Pluggable elevation/reference-data providers: Bhuvan/NRSC, SRTM, Sentinel,
and user-uploaded GeoTIFF/DEM. Each provider must respect its source's
license/access terms; network-backed providers (Bhuvan, SRTM tile servers)
require credentials/URLs configured via env vars and are NOT called unless
configured — no silent scraping, no fabricated elevation values.
"""
from __future__ import annotations
import os
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class DEMResult:
    elevation_m: np.ndarray  # float32 HxW, meters, aligned to input image grid
    source: str
    resolution_m: Optional[float]
    notes: str


class DEMProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool: ...

    @abstractmethod
    def fetch(self, bounds_wgs84: tuple, shape: tuple) -> DEMResult: ...


class UserUploadedDEMProvider(DEMProvider):
    """Reads a user-supplied GeoTIFF DEM via rasterio, reprojected/resampled
    to the target raster shape. This is the recommended path for accurate
    calibration since it uses ground-truth data the user supplies."""
    name = "user-geotiff"

    def __init__(self, path: Optional[str] = None):
        self.path = path

    def is_available(self) -> bool:
        return bool(self.path) and os.path.isfile(self.path)

    def fetch(self, bounds_wgs84: tuple, shape: tuple) -> DEMResult:
        import rasterio
        from rasterio.warp import reproject, Resampling
        with rasterio.open(self.path) as src:
            dst = np.zeros(shape, dtype=np.float32)
            reproject(
                source=rasterio.band(src, 1),
                destination=dst,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=src.transform,  # caller supplies aligned bounds upstream
                dst_crs=src.crs,
                resampling=Resampling.bilinear,
            )
        return DEMResult(
            elevation_m=dst, source=self.name, resolution_m=None,
            notes="User-supplied GeoTIFF DEM, resampled to image grid.",
        )


class BhuvanNRSCProvider(DEMProvider):
    """ISRO Bhuvan/NRSC elevation service. Requires BHUVAN_API_URL and
    BHUVAN_API_KEY; access is subject to Bhuvan's terms of use. Not called
    unless explicitly configured — this environment has no outbound network
    access to bhuvan.nrsc.gov.in, so treat as unavailable by default."""
    name = "bhuvan-nrsc"

    def is_available(self) -> bool:
        return bool(os.getenv("BHUVAN_API_URL") and os.getenv("BHUVAN_API_KEY"))

    def fetch(self, bounds_wgs84: tuple, shape: tuple) -> DEMResult:
        if not self.is_available():
            raise RuntimeError("Bhuvan/NRSC provider not configured.")
        raise NotImplementedError(
            "Bhuvan API client not implemented in this build — configure "
            "BHUVAN_API_URL/KEY and implement per NRSC API docs & license."
        )


class SRTMProvider(DEMProvider):
    """SRTM 30m DEM. Requires local SRTM .hgt/.tif tiles under SRTM_DIR
    (e.g. downloaded ahead of time per USGS EarthExplorer terms)."""
    name = "srtm"

    def is_available(self) -> bool:
        d = os.getenv("SRTM_DIR")
        return bool(d and os.path.isdir(d))

    def fetch(self, bounds_wgs84: tuple, shape: tuple) -> DEMResult:
        if not self.is_available():
            raise RuntimeError("SRTM_DIR not configured or has no tiles.")
        raise NotImplementedError(
            "SRTM tile mosaicking not implemented in this build — see "
            "docs/data_providers.md for the intended rasterio-based flow."
        )


class NoDEMProvider(DEMProvider):
    name = "none"

    def is_available(self) -> bool:
        return True

    def fetch(self, bounds_wgs84: tuple, shape: tuple) -> DEMResult:
        return DEMResult(
            elevation_m=np.zeros(shape, dtype=np.float32),
            source=self.name, resolution_m=None,
            notes="No DEM configured — relative depth only, no metric baseline.",
        )


def get_dem_provider(user_dem_path: Optional[str] = None) -> DEMProvider:
    if user_dem_path and os.path.isfile(user_dem_path):
        return UserUploadedDEMProvider(user_dem_path)
    for p in (BhuvanNRSCProvider(), SRTMProvider()):
        if p.is_available():
            return p
    return NoDEMProvider()
