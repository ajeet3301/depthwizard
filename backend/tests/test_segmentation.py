import numpy as np
import cv2
from app.pipeline.segmentation import get_segmentation_provider


def _synthetic_scene():
    h, w = 200, 200
    img = np.full((h, w, 3), (70, 130, 60), dtype=np.uint8)
    cv2.rectangle(img, (30, 30), (80, 80), (150, 150, 150), -1)  # building-like block
    return img


def test_segmentation_detects_objects():
    provider = get_segmentation_provider(weights_path=None)
    result = provider.segment(_synthetic_scene())
    assert result.label_map.shape == (200, 200)
    assert len(result.objects) >= 1
    labels = {o.label for o in result.objects}
    assert labels.issubset({"building", "tree", "road", "water", "other"})


def test_segmentation_fallback_without_weights():
    provider = get_segmentation_provider(weights_path=None)
    assert provider.name == "classical-segmentation-fallback"
