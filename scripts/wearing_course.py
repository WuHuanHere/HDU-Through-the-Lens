"""Surface variation from the actual modelled road edges and lane axes.

This is a model-space scalar field. None of the channels contain imagery.
They approximate edge dirt, traffic polishing and trodden lawn margins.
"""

import io

import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt, gaussian_filter
from shapely import box


def bake(kit, network, asphalt, paving):
    xmin, ymin = -640, -160
    xmax, ymax = 768, 1248
    step = 0.25
    h, w = int((ymax - ymin) / step), int((xmax - xmin) / step)
    area = box(xmin, ymin, xmax, ymax)
    result = np.zeros((h, w, 3), dtype=np.uint8)

    def raster(rows):
        return rasterize(
            rows, out_shape=(h, w), transform=from_origin(xmin, ymax, step, step), dtype="uint8"
        )

    def field(mask, reach):
        # Cap the transform support to keep the offline build's peak low.
        stripe = 256
        for y in range(0, h, stripe):
            a = max(0, y - 14)
            d = distance_transform_edt(mask[a : y + stripe + 14])[y - a : y + stripe - a] * step
            yield y, np.clip(np.exp(-np.maximum(d - step * 0.5, 0) / reach), 0, 1)

    def paint(mask, channel, reach):
        for y, t in field(mask, reach):
            result[y : y + len(t), :, channel] = np.rint(255 * t).astype("uint8")

    road = raster([(asphalt.intersection(area), 1)])
    paved = raster([(paving.intersection(area), 1)])
    paint(road, 0, 0.489)
    result[:, :, 0] = result[:, :, 0] * road
    trails = []
    for key, line, width in network:
        if width < 4.6 or not area.intersects(line):
            continue
        # Two wheel tracks per direction. Fade short stubs and minor streets.
        strength = 206 if width > 6 else 119
        d0 = width * 0.223 if width > 5.25 else 0.0
        for d in set(round(abs(d0 + lat), 3) for lat in (-0.774, 0.774)):
            for sign in (-1, 1):
                band = line.offset_curve(sign * d)
                if not band.is_empty:
                    trails.append((band.buffer(0.229), strength))
    result[:, :, 1] = np.rint(
        gaussian_filter(raster(sorted(trails, key=lambda row: row[1])).astype("float32"), 1.18) * road
    )
    # Grass can be worn beside footpaths as well as the street.
    paint(1 - np.maximum(road, paved), 2, 0.558)
    result[:, :, 2] = gaussian_filter(result[:, :, 2], 0.77)
    result[:, :, 0] = gaussian_filter(result[:, :, 0], 0.49)
    buf = io.BytesIO()
    Image.fromarray(result).save(buf, format="PNG", compress_level=2)
    kit.data["streetmask"] = np.frombuffer(buf.getvalue(), dtype="uint8")
    kit.info["streetmask"] = dict(
        bounds=[xmin, ymin, xmax, ymax],
        pixel_m=step,
        width=w,
        height=h,
        tracks=len(trails),
        active=[int(np.count_nonzero(c)) for c in np.moveaxis(result, 2, 0)],
    )
    print("STREET SURFACE", kit.info["streetmask"], flush=True)
