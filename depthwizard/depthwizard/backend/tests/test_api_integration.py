import os
import time
import numpy as np
import cv2
from fastapi.testclient import TestClient

os.environ["DEPTHWIZARD_JOBS_DIR"] = "./test_jobs"

from app.main import app  # noqa: E402

client = TestClient(app)


def _write_test_image(path):
    img = np.full((128, 128, 3), (70, 130, 60), dtype=np.uint8)
    cv2.rectangle(img, (20, 20), (60, 60), (150, 150, 150), -1)
    cv2.imwrite(path, img)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_full_pipeline_via_api(tmp_path):
    img_path = str(tmp_path / "test.png")
    _write_test_image(img_path)

    with open(img_path, "rb") as f:
        r = client.post("/api/upload", files={"file": ("test.png", f, "image/png")})
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    for _ in range(30):
        s = client.get(f"/api/status/{job_id}").json()
        if s["status"] in ("done", "error"):
            break
        time.sleep(0.5)
    assert s["status"] == "done", s

    res = client.get(f"/api/results/{job_id}").json()
    assert res["is_metric"] is False
    assert "Relative depth" in res["notes"]
    for key in ("original", "depth", "segmentation", "elevation", "confidence"):
        file_res = client.get(res["image_urls"][key])
        assert file_res.status_code == 200

    glb = client.get(res["export_urls"]["mesh_glb"])
    assert glb.status_code == 200
    assert len(glb.content) > 1000
