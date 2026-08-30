from __future__ import annotations
import csv
import json
import numpy as np
from PIL import Image


def save_gray_png(arr01: np.ndarray, path: str, colormap: str | None = None) -> str:
    a = np.clip(arr01, 0, 1)
    if colormap == "turbo":
        import cv2
        img = cv2.applyColorMap((a * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        Image.fromarray(img[..., ::-1]).save(path)
    else:
        Image.fromarray((a * 255).astype(np.uint8)).save(path)
    return path


def save_height_geotiff(elevation_m: np.ndarray, path: str, transform=None, crs=None) -> str:
    import rasterio
    from rasterio.transform import from_origin
    h, w = elevation_m.shape
    transform = transform or from_origin(0, h, 1, 1)
    with rasterio.open(
        path, "w", driver="GTiff", height=h, width=w, count=1,
        dtype="float32", crs=crs, transform=transform,
    ) as dst:
        dst.write(elevation_m.astype(np.float32), 1)
    return path


def save_building_csv(buildings, path: str) -> str:
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["building_id", "height_m", "confidence", "is_metric", "bbox_x", "bbox_y", "bbox_w", "bbox_h", "area_px"])
        for b in buildings:
            writer.writerow([b.id, b.height_m if b.height_m is not None else "",
                              b.confidence if b.confidence is not None else "",
                              b.is_metric, *b.bbox, b.area_px])
    return path


def save_segmentation_geojson(objects, path: str, pixel_to_geo=None) -> str:
    import cv2
    features = []
    for obj in objects:
        mask_u8 = obj.mask.astype(np.uint8) * 255
        contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        contour = max(contours, key=cv2.contourArea)
        coords = [[int(pt[0][0]), int(pt[0][1])] for pt in contour]
        if pixel_to_geo:
            coords = [pixel_to_geo(x, y) for x, y in coords]
        if coords and coords[0] != coords[-1]:
            coords.append(coords[0])
        features.append({
            "type": "Feature",
            "properties": {"id": obj.id, "label": obj.label, "area_px": obj.area_px},
            "geometry": {"type": "Polygon", "coordinates": [coords]},
        })
    fc = {"type": "FeatureCollection", "features": features,
          "properties": {"note": "Pixel coordinates unless a georeference was supplied."}}
    with open(path, "w") as f:
        json.dump(fc, f)
    return path
