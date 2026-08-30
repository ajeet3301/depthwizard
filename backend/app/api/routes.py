from __future__ import annotations
import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse

from ..db.database import SessionLocal, Job
from ..pipeline.orchestrator import run_pipeline, JOBS_DIR, _job_dir
from ..models.schemas import UploadResponse, JobStatus, ResultsOut, BuildingOut

router = APIRouter()

WEIGHTS_CFG = {
    "depth_anything_v2": os.getenv("DEPTH_ANYTHING_V2_WEIGHTS"),
    "sam3": os.getenv("SAM3_WEIGHTS"),
}


@router.post("/upload", response_model=UploadResponse)
async def upload(background_tasks: BackgroundTasks, file: UploadFile = File(...), dem: UploadFile | None = None):
    job_id = uuid.uuid4().hex[:12]
    jd = _job_dir(job_id)
    img_path = os.path.join(jd, "input" + os.path.splitext(file.filename or "input.png")[1])
    with open(img_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    dem_path = None
    if dem is not None and dem.filename:
        dem_path = os.path.join(jd, "dem" + os.path.splitext(dem.filename)[1])
        with open(dem_path, "wb") as f:
            shutil.copyfileobj(dem.file, f)

    db = SessionLocal()
    db.add(Job(id=job_id, status="queued", progress=0))
    db.commit()
    db.close()

    background_tasks.add_task(run_pipeline, job_id, img_path, dem_path, WEIGHTS_CFG)
    return UploadResponse(job_id=job_id)


@router.get("/status/{job_id}", response_model=JobStatus)
async def status(job_id: str):
    db = SessionLocal()
    job = db.get(Job, job_id)
    db.close()
    if not job:
        raise HTTPException(404, "job not found")
    return JobStatus(job_id=job.id, status=job.status, progress=job.progress, error=job.error)


@router.get("/results/{job_id}", response_model=ResultsOut)
async def results(job_id: str):
    db = SessionLocal()
    job = db.get(Job, job_id)
    db.close()
    if not job:
        raise HTTPException(404, "job not found")
    if job.status != "done":
        raise HTTPException(409, f"job not finished (status={job.status})")

    base = f"/api/file/{job_id}"
    return ResultsOut(
        job_id=job_id, is_metric=bool(job.is_metric), notes=job.notes or "",
        dem_source=job.dem_source or "none",
        depth_method="", segmentation_method="",
        buildings=[BuildingOut(**b) for b in (job.buildings_json or [])],
        image_urls={
            "original": f"{base}/original.png", "depth": f"{base}/depth.png",
            "segmentation": f"{base}/segmentation.png", "elevation": f"{base}/elevation.png",
            "confidence": f"{base}/confidence.png",
        },
        export_urls={
            "depth_png": f"{base}/depth.png", "height_geotiff": f"{base}/height.tif",
            "confidence_png": f"{base}/confidence.png", "buildings_csv": f"{base}/buildings.csv",
            "segmentation_geojson": f"{base}/segmentation.geojson", "mesh_glb": f"{base}/terrain.glb",
        },
    )


@router.get("/file/{job_id}/{filename}")
async def get_file(job_id: str, filename: str):
    path = os.path.join(JOBS_DIR, job_id, filename)
    if not os.path.isfile(path):
        raise HTTPException(404, "file not found")
    return FileResponse(path)
