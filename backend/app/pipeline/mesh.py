"""Generate a textured 3D terrain mesh (GLB) from a height/relative-depth map."""
from __future__ import annotations
import numpy as np
import trimesh
from PIL import Image


def build_terrain_mesh(
    height_map: np.ndarray,  # HxW float32, 0..1 or meters
    texture_rgb: np.ndarray,  # HxW x3 uint8
    out_path: str,
    xy_scale: float = 1.0,
    z_scale: float = 25.0,
    downsample: int = 2,
) -> str:
    hm = height_map[::downsample, ::downsample]
    tex = texture_rgb[::downsample, ::downsample]
    h, w = hm.shape

    xs = np.arange(w, dtype=np.float32) * xy_scale
    ys = np.arange(h, dtype=np.float32) * xy_scale
    xx, yy = np.meshgrid(xs, ys)
    zz = hm.astype(np.float32) * z_scale

    verts = np.stack([xx, yy, zz], axis=-1).reshape(-1, 3)
    uvs = np.stack([
        xx / max(xs.max(), 1e-6),
        1.0 - yy / max(ys.max(), 1e-6),
    ], axis=-1).reshape(-1, 2)

    faces = []
    for r in range(h - 1):
        row0 = r * w
        row1 = (r + 1) * w
        idx = np.arange(w - 1)
        a = row0 + idx
        b = row0 + idx + 1
        c = row1 + idx
        d = row1 + idx + 1
        faces.append(np.stack([a, b, c], axis=1))
        faces.append(np.stack([b, d, c], axis=1))
    faces = np.concatenate(faces, axis=0)

    image = Image.fromarray(tex)
    material = trimesh.visual.material.PBRMaterial(baseColorTexture=image, metallicFactor=0.0, roughnessFactor=1.0)
    visual = trimesh.visual.TextureVisuals(uv=uvs, material=material)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, visual=visual, process=False)
    mesh.export(out_path)
    return out_path
