import numpy as np
from app.pipeline.depth import ClassicalMonoDepthProvider, get_depth_provider


def _fake_rgb(h=64, w=64):
    rng = np.random.default_rng(0)
    return (rng.random((h, w, 3)) * 255).astype(np.uint8)


def test_classical_depth_output_shape_and_range():
    provider = ClassicalMonoDepthProvider()
    result = provider.estimate(_fake_rgb())
    assert result.relative_depth.shape == (64, 64)
    assert result.relative_depth.dtype == np.float32
    assert result.relative_depth.min() >= 0.0
    assert result.relative_depth.max() <= 1.0
    assert result.is_metric is False
    assert "Relative depth" in result.notes


def test_get_depth_provider_falls_back_without_weights():
    provider = get_depth_provider(weights_path=None)
    assert provider.name == "classical-mono-depth-fallback"
