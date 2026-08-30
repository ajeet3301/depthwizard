import numpy as np
from app.pipeline.depth import DepthResult
from app.pipeline.segmentation import SegmentationResult, ObjectMask
from app.pipeline.calibration import calibrate, DISCLAIMER


def _mock_scene():
    h, w = 100, 100
    depth = np.random.default_rng(1).random((h, w)).astype(np.float32)
    depth_result = DepthResult(relative_depth=depth, method="test", is_metric=False, notes="x")
    mask = np.zeros((h, w), dtype=bool)
    mask[20:40, 20:40] = True
    obj = ObjectMask(id=1, label="building", mask=mask, bbox=(20, 20, 20, 20), area_px=400)
    seg_result = SegmentationResult(objects=[obj], label_map=mask.astype(int), method="test", notes="x")
    return depth_result, seg_result


def test_no_dem_means_no_fake_height():
    depth_result, seg_result = _mock_scene()
    calib = calibrate(depth_result, seg_result, dem_elevation_m=None)
    assert calib.is_metric is False
    assert calib.notes == DISCLAIMER
    assert len(calib.buildings) == 1
    assert calib.buildings[0].height_m is None
    assert calib.buildings[0].is_metric is False
    assert calib.buildings[0].confidence is not None


def test_dem_present_yields_metric_height():
    depth_result, seg_result = _mock_scene()
    dem = np.full((100, 100), 120.0, dtype=np.float32)
    dem += np.linspace(0, 5, 100).reshape(1, -1)
    calib = calibrate(depth_result, seg_result, dem_elevation_m=dem)
    assert calib.is_metric is True
    assert calib.buildings[0].height_m is not None
    assert calib.buildings[0].height_m >= 0.0


def test_confidence_bounded_0_1():
    depth_result, seg_result = _mock_scene()
    calib = calibrate(depth_result, seg_result, dem_elevation_m=None)
    assert calib.confidence_map.min() >= 0.0
    assert calib.confidence_map.max() <= 1.0
    for b in calib.buildings:
        assert 0.0 <= b.confidence <= 1.0
