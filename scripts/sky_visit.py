"""Check an assembled 72 tour without requiring Blender, its GPU or the full PNGs."""

import base64
import hashlib
import io
import json
import re
from pathlib import Path

from PIL import Image
from sky_walk import PLATES, STATIONS


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect_page(page, images, width):
    """Read one WebP per line, keeping only one compressed plate in memory."""
    total = 0
    context = None
    with page.open("rb") as f:
        for line in f:
            assert b"../references/" not in line and b"/home/" not in line
            assert b' src="http' not in line and b' src="file:' not in line
            if line.startswith(b'<script id="plate'):
                opening = f'<script id="plate{total}" type="application/octet-stream">'
                assert line.startswith(opening.encode()) and line.endswith(
                    b"</script>\n"
                )
                binary = base64.b64decode(line[len(opening) : -10], validate=True)
                row = images[total]
                assert row["size"] == len(binary)
                assert hashlib.sha256(binary).hexdigest() == row["sha256"], row["key"]
                with Image.open(io.BytesIO(binary)) as im:
                    assert im.format == "WEBP" and im.size == (width, width // 2)
                    assert im.mode == "RGB" and not im.is_animated
                    im.verify()
                total += 1
            if line.startswith(b"const data = "):
                assert context is None and line.endswith(b";\n")
                context = json.loads(line[len(b"const data = ") : -2])
    assert total == len(images) and context is not None
    return context


def tour_files(v):
    return Path(f"output/HDU-360-{v}.html"), Path(f"data/metadata/{v}-tour.json")


def check_tour(v, scene_sha):
    page, receipt = tour_files(v)
    assert v == "xiasha72"
    assert all(p.is_file() and not p.is_symlink() for p in (page, receipt))
    report = json.loads(receipt.read_text())
    spec = report["scene"]
    assert spec["revision"] == v and spec["scene"] == f"scenes/{v}.blend"
    assert spec["sha256"] == scene_sha and spec["stations"] == STATIONS
    assert not spec["trial"] and spec["projection"] == "EQUIRECTANGULAR"
    assert (spec["width"], spec["height"], spec["samples"]) == (4096, 2048, 64)
    assert all(
        re.fullmatch("[a-z0-9_]+", key) and digest(f"scripts/{key}.py") == sha
        for key, sha in spec["scripts"].items()
    )
    assert report["html"] == digest(page)
    assert report["template_sha256"] == digest("docs/tour.html")
    assert len(report["reference_comparison"]) == 6
    assert all(
        row["luma_correlation"] > 0.85
        for row in report["reference_comparison"].values()
    )
    assert set(report["plates"]) == PLATES.keys()
    assert [q["key"] for q in report["webp"]] == list(PLATES)
    assert len({q["sha256"] for q in report["webp"]}) == len(PLATES)
    data = inspect_page(page, report["webp"], spec["width"])
    assert not data["preview"] and data["version"] == v
    assert data["samples"] == spec["samples"] and data["width"] == spec["width"]
    assert len(data["plans"]) == 2
    assert data["views"] == report["views"]
    ordered = []
    for view, site in zip(data["views"], STATIONS, strict=True):
        assert all(view[k] == val for k, val in site.items() if k != "variants")
        assert view["side"] in (0, 1)
        x, y, w, h = data["plans"][view["side"]]["bounds"]
        assert x < view["x"] < x + w and y < view["y"] < y + h
        assert view["phase"] == site["variants"][site["default"]]["label"]
        for moment, original in zip(view["variants"], site["variants"], strict=True):
            assert moment == {**original, "image": len(ordered)}
            ordered.append(moment["plate"])
    assert ordered == list(PLATES)
    return report


if __name__ == "__main__":
    result = check_tour("xiasha72", digest("scenes/xiasha72.blend"))
    print(
        "Offline tour verified",
        len(result["views"]),
        len(result["webp"]),
        result["html"],
    )
