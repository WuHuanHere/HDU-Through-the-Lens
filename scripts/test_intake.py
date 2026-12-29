"""Synthetic local smoke test. No restricted data needed or produced."""

import tempfile
from pathlib import Path
from zipfile import ZipFile

import intake2018 as intake
import shapefile
import shapely
from geo import local
from pyproj import CRS, Transformer


def main():
    with tempfile.TemporaryDirectory(dir="scratch") as tmp:
        d = Path(tmp)
        original = intake.OUT
        try:
            intake.OUT = d / "tmp"
            f, t = intake.buildings()[0]
            for code, far in ((4326, False), (3857, True), (3857, False), (4490, False)):
                key = f"{code}-{far}"
                sub = d / key
                sub.mkdir()
                base = sub / "fixture"
                crs = CRS.from_epsg(code)
                tr = Transformer.from_crs(
                    local, 4326 if code == 4490 else crs, always_xy=True, allow_ballpark=False
                )
                shape = f.g.envelope if far else f.g
                if far:
                    shape = shapely.affinity.translate(shape, xoff=12500)
                g = shapely.transform(shape, tr.transform, interleaved=False)
                with shapefile.Writer(str(base), shapeType=5) as w:
                    w.field("A", "N", 9)
                    w.field("Ht", "N", 14, 3)
                    w.shape(shapely.orient_polygons(g, exterior_cw=True).__geo_interface__)
                    w.record(3, 3100)
                base.with_suffix(".prj").write_text(crs.to_wkt("WKT1_ESRI"))
                a = sub / "city.zip"
                with ZipFile(a, "w") as z:
                    for p in sub.glob("fixture.*"):
                        z.write(p, "目录/临时杭州" + p.suffix)
                b = d / (key + ".zip")
                with ZipFile(b, "w") as z:
                    z.write(a, "样例/杭州.zip")
                if code == 4490:
                    try:
                        intake.run(b)
                    except ValueError as e:
                        assert "datum" in str(e)
                    else:
                        raise AssertionError("unsupported CRS was not refused")
                    continue
                q = intake.run(b, filter_pattern="杭州", height="Ht", factor=0.01)["layers"][0]
                assert q["with_valid_height"] == int(not far)
                if not far:
                    data, rows = intake.inspect(base, "test", [(f, t)], "Ht", 0.01)
                    assert rows[0]["iou"] == 1 and rows[0]["value_m"] == 31
                    assert intake.inspect(base, "test", [(f, t)])[1][0]["value_m"] is None
                    try:
                        intake.inspect(base, "test", [(f, t)], "missing")
                    except ValueError as e:
                        assert "Unknown field" in str(e)
                    else:
                        raise AssertionError("no field validation")
            print("SYNTHETIC INTAKE OK")
        finally:
            intake.OUT = original


if __name__ == "__main__":
    main()
