"""Load only the HDU identification marks needed to depict the buildings in a private study.
No executable Illustrator data, no web images and no typeface files pass to Blender.
Do not distribute the marks or include this module in the public Courtyard kit.
"""

import hashlib
import io
import re
import sys
import zipfile
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from shapely import Polygon
from shapely.affinity import scale, translate

SOURCE = "https://www.hdu.edu.cn/_upload/article/files/13/95/01fab1474bfcaf242fc21318e050/b8453780-5db2-4410-9366-2cbc5af75eb3.zip"
ZIP = "a4a1ce1ca3d04a391f4b6d3640b3e0e1817242b5eba5d646ad5fe57f0fa7eadb"
CONTENT = "bf2bab216089bbd7c1448977b6245d22ab0784cf2102dc663be6f250ab6242aa"
CACHE = Path("assets/cache/local/identification.npz")
SCHOOL = "杭州电子科技大学"
PROPS = dict(
    source="HDU identity standards 34762 · local study", rights="HDU · not part of the CC0/MIT kit"
)


def paths(values):
    """Restricted vector operators in the SHA-256 checked PDF-compatible print layer of this exact file."""
    origin, contours = [], []
    t = np.arange(1.0, 13.0)[:, None] / 12
    for line in values.splitlines():
        *v, op = line.split()
        if op == "cm":
            assert v[:5] == ["q", "1", "0", "0", "1"]
            origin = np.array(v[5:], float)
        elif op in ("m", "l"):
            if op == "m":
                contours.append([])
            contours[-1].append(np.array(v, float) + origin)
        elif op in ("c", "v"):
            a = contours[-1][-1]
            k = np.array(v, float).reshape(-1, 2) + origin
            b, c, d = k if op == "c" else [a, *k]
            contours[-1].extend(
                (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * t * t * (1 - t) * c + t**3 * d
            )
        elif op not in ("h", "f", "f*"):
            raise ValueError(op)
    poly = Polygon()
    for ring in contours:
        if len(ring) > 2:
            poly = poly.symmetric_difference(Polygon(ring).buffer(0))
    return shapely.set_precision(poly, 0.001).buffer(0)


def prepare(raw):
    if hashlib.sha256(raw).hexdigest() != ZIP:
        raise ValueError("School asset has changed. Review the asset before reusing the path selector.")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        payload = archive.read(next(m for m in archive.infolist() if m.filename.endswith(".ai")))
    assert hashlib.sha256(payload).hexdigest() == CONTENT
    page = zlib.decompress(re.findall(rb"(?s)stream\r?\n(.+?)endstream", payload)[1])
    assert (
        hashlib.sha256(page).hexdigest()
        == "40c31160e1ceed77f3558576481cac5bbc6cf98af14ee7bcf3b0721ba2b911ab"
    )
    page = page.decode("ascii")
    records = re.findall(r"(?ms)^q 1 0 0 1 .*? cm\n.*?(?=^Q$)", page)
    assert len(records) == 146
    # Separately formed marks, including detached brushwork and interior knockouts.
    indices = [[28, 29, 30], [26, 27], [31], [32], [33, 34, 35], [40], [36, 37], [38, 39, 41]]
    shapes = {}
    for label, ids in [*zip(SCHOOL, indices), ("emblem", range(43, 95))]:
        glyph = shapely.union_all([paths(records[i - 1]) for i in ids])
        x0, y0, x1, y1 = glyph.bounds
        unit = (x1 - x0) if label == "emblem" else 40.0
        assert 122 < unit < 125 if label == "emblem" else 16 < x1 - x0 < 42
        pts = translate(glyph, -(x1 + x0) * 0.5, -(y1 + y0) * 0.5)
        g = scale(pts, 1 / unit, 1 / unit, origin=(0, 0)).simplify(
            0.00035 if label != "emblem" else 0.000155
        )
        # Keep even the open counters in the small letters legible, including the year.
        assert g.is_valid and not g.is_empty
        shapes[label] = np.frombuffer(shapely.to_wkb(g, byte_order=1), np.uint8)
        print("VECTOR", label, shapely.get_num_coordinates(g), tuple(round(v, 3) for v in g.bounds))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    if CACHE.exists():
        with np.load(CACHE, allow_pickle=False) as old:
            assert all(np.array_equal(old[k], v) for k, v in shapes.items()), "Cache version changed"
    else:
        np.savez_compressed(CACHE, **shapes)


@lru_cache(maxsize=1)
def shapes():
    if not CACHE.exists():
        raise FileNotFoundError(
            "Restore the private study cache or run scripts/identity.py with the official archive"
        )
    with np.load(CACHE, allow_pickle=False) as a:
        return {k: shapely.from_wkb(a[k].tobytes()) for k in a.files}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the local university archive path. See docs/BUILD.md for the source.")
    prepare(Path(sys.argv[1]).read_bytes())
