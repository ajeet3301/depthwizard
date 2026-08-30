from __future__ import annotations
from pydantic import BaseModel
from typing import Optional, List


class UploadResponse(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: int
    error: Optional[str] = None


class BuildingOut(BaseModel):
    id: int
    height_m: Optional[float]
    confidence: Optional[float]
    is_metric: bool
    bbox: List[int]
    area_px: int


class ResultsOut(BaseModel):
    job_id: str
    is_metric: bool
    notes: str
    dem_source: str
    depth_method: str
    segmentation_method: str
    buildings: List[BuildingOut]
    image_urls: dict
    export_urls: dict
