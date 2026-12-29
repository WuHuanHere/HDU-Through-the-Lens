"""CC0 sky maps. Only the optional --measure audit uses OpenCV."""

import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from urllib.parse import urlsplit

PATH = Path(__file__).resolve().parents[1]
CATALOG = PATH / "data/metadata/skies.json"
ROOT = PATH / "assets/cache/skies"


def catalog():
    return json.loads(CATALOG.read_text())["environments"]


def entries():
    for phase, rec in catalog().items():
        url = urlsplit(rec["url"])
        name = Path(url.path).name
        assert url.scheme == "https" and url.netloc == "dl.polyhaven.org"
        assert name == rec["id"] + "_" + rec["resolution"] + ".hdr"
        yield phase, ROOT / name, rec


def validate(data, record):
    head = f"-Y {record['pixels'][1]} +X {record['pixels'][0]}".encode()
    return (
        data.startswith(b"#?RADIANCE")
        and head in data[:1024]
        and len(data) == record["size"]
        and hashlib.md5(data).hexdigest() == record["md5"]
        and hashlib.sha256(data).hexdigest() == record["sha256"]
    )


def measure(path):
    """Centre of the highest-luminance pixel, and integral of incoming light on a level surface."""
    import cv2
    import numpy as np

    raw = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    h, w, channels = raw.shape
    assert channels == 3 and w == 2 * h and raw.dtype == np.float32
    image = raw[: h // 2, :, ::-1]
    luma = image @ np.array([0.2126, 0.7152, 0.0722])
    y, x = np.unravel_index(luma.argmax(), luma.shape)
    theta = (np.arange(h // 2) + 0.5) * math.pi / h
    weight = np.sin(theta) * np.cos(theta) * math.pi / w * 2 * math.pi / h

    def integrate(data):
        return np.einsum("i,ijk->k", weight, data).round(5).tolist()

    return dict(
        peak_pixel_xy=[int(x), int(y)],
        peak_y_linear=round(float(luma[y, x]), 5),
        altitude_deg=round(90 - 180 * (float(y) + 0.5) / h, 6),
        up_rgb=integrate(image),
        clipped_up_rgb=integrate(image * (6 / np.maximum(6, luma))[:, :, None]),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    for phase, path, record in entries():
        if not path.is_file() and not args.offline:
            import requests
            from finish_maps import AGENT

            r = requests.get(record["url"], headers={"User-Agent": AGENT}, timeout=(16, 120))
            r.raise_for_status()
            if not validate(r.content, record):
                raise ValueError("Changed resource: " + str(path))
            tmp = path.with_suffix(".part")
            tmp.write_bytes(r.content)
            tmp.replace(path)
            time.sleep(1.25)
        if not validate(path.read_bytes(), record):
            raise ValueError("Unexpected file retained: " + str(path))
        if args.measure:
            assert measure(path) == record["measurement"]
        print("SKY", phase, path.name, record["size"], record["sha256"])


if __name__ == "__main__":
    main()
