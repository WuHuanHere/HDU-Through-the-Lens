"""Compare the 94 construction footprints to the tagged meshes in both saves.

Python prepares an interior grid. Blender probes only the meshes assigned
to that record, so an adjacent tree or a higher building cannot mask a gap.
The grid is a check against construction inputs, not new survey evidence.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import building_index76 as index

EDITIONS = ("xiasha76", "xiasha76-explore")
REPORT = Path("data/metadata/xiasha76-building-grid.json")
PITCH = 0.5
CLEAR = 1.8
NO_HIT = -100.0


def digest(file):
    with Path(file).open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def grid_signature(path):
    """Hash numeric samples independently of ZIP member dates or compression."""
    stream = hashlib.sha256()
    with np.load(path, allow_pickle=False) as points:
        assert points.files == list(index.records())
        for key in points.files:
            xy = points[key]
            assert xy.ndim == 2 and xy.shape[1] == 2 and 0 < len(xy) < 100_000
            assert xy.dtype.kind == "f" and np.isfinite(xy).all()
            stream.update(f"{key} {len(xy)}\n".encode())
            stream.update(xy.astype("<f8").tobytes())
    return stream.hexdigest()


def save(path, value):
    with path.open("x", encoding="utf8") as fp:
        json.dump(value, fp, ensure_ascii=False, indent=1, allow_nan=False)
        fp.write("\n")


def interior(geom):
    from shapely import contains_xy

    x0, y0, x1, y1 = geom.bounds

    # All parcels share one grid, including separate wings of the same block.
    def axis(lo, hi):
        return (np.arange(np.floor(lo / PITCH), np.ceil(hi / PITCH)) + 0.5) * PITCH

    x, y = np.meshgrid(axis(x0, x1), axis(y0, y1))
    mask = contains_xy(geom, x, y)
    return np.column_stack((x[mask], y[mask]))


def prepare(folder, rows):
    from revisions import apply
    from site_data import fitted, read

    actual = fitted(list(read()))
    apply(actual, 76)
    planes = {f.uid: f.g for f, t in actual if f.uid in rows}
    assert planes.keys() == rows.keys()
    sample = {}
    for uid, row in rows.items():
        plane = planes[uid]
        assert (
            plane.is_valid and abs(float(row["model_input_m2"]) - plane.area) < 0.0051
        )
        data = interior(plane)
        assert 0 < len(data) < 100_000
        sample[uid] = data
    with (folder / "grid.npz").open("xb") as fp:
        np.savez_compressed(fp, **sample)
    print("PREPARED", len(sample), sum(map(len, sample.values())), flush=True)


def mesh_probes(pts, parts, graph):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    height = np.full(len(pts), NO_HIT, dtype="f8")
    seen = {}
    ground = {}
    counts = {}
    for kind, objects in parts.items():
        counts[kind] = len(objects)
        for obj in objects:
            ob = obj.evaluated_get(graph)
            world = ob.matrix_world
            bb = np.asarray([tuple(world @ Vector(v)) for v in ob.bound_box])
            low, high = bb.min(axis=0), bb.max(axis=0)
            ground[kind] = min(ground.get(kind, float("inf")), float(low[2]))
            if high[2] < CLEAR:
                continue
            within = np.flatnonzero(
                (height < high[2] + 0.001)
                & (pts[:, 0] >= low[0] - 0.001)
                & (pts[:, 0] <= high[0] + 0.001)
                & (pts[:, 1] >= low[1] - 0.001)
                & (pts[:, 1] <= high[1] + 0.001)
            )
            if not len(within):
                continue
            assert high[2] < 200
            # Reuse the local-space tree of unmodified, instanced balconies.
            ident = ob.data.as_pointer()
            tree = seen.get(ident)
            if tree is None:
                tree = BVHTree.FromObject(obj, graph)
                if not obj.modifiers and obj.data.users > 1:
                    seen[ident] = tree
            inv = world.inverted()
            direction = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
            for i in within:
                x, y = pts[i]
                origin = inv @ Vector((x, y, 200.0))
                pos = tree.ray_cast(origin, direction)[0]
                if pos is not None:
                    z = float((world @ pos).z)
                    if z >= CLEAR and z > height[i]:
                        height[i] = z
    hit = height[height >= CLEAR]
    heights_mm = np.rint(1000 * height).astype("<i4")
    return heights_mm, {
        "objects": counts,
        "main_bbox_low_m": round(ground["main"], 3),
        "all_bbox_low_m": round(min(ground.values()), 3),
        "grid": len(pts),
        "hits": len(hit),
        "max_hit_z_m": round(float(hit.max()), 3) if len(hit) else None,
        "heights_mm_sha256": hashlib.sha256(heights_mm.tobytes()).hexdigest(),
    }


def probe(folder, rows):
    import bpy
    from building_select76 import membership

    ctx = bpy.context
    name = ctx.scene["revision"]
    assert bpy.app.background and name in EDITIONS
    assert Path(bpy.data.filepath).resolve() == ROOT / "scenes" / (name + ".blend")
    grouped = membership(ctx.scene)
    graph = ctx.evaluated_depsgraph_get()
    observed, elevations = {}, {}
    with np.load(folder / "grid.npz", allow_pickle=False) as data:
        assert data.files == list(rows)
        for number, uid in enumerate(rows, 1):
            pts = data[uid]
            assert pts.ndim == 2 and pts.shape[1] == 2 and 0 < len(pts) < 100_000
            assert np.isfinite(pts).all()
            assert len(grouped[uid]["main"]) == 1
            elevations[uid], observed[uid] = mesh_probes(pts, grouped[uid], graph)
            if number % 10 == 0:
                print("PROBED", number, flush=True)
    with (folder / (name + ".npz")).open("xb") as fp:
        np.savez_compressed(fp, **elevations)
    save(
        folder / (name + ".json"),
        {
            "revision": name,
            "scene_sha256": digest(bpy.data.filepath),
            "frame": ctx.scene.frame_current,
            "buildings": observed,
            "grid_sha256": grid_signature(folder / "grid.npz"),
            "code_sha256": digest(__file__),
            "index_sha256": digest(index.__file__),
            "panel_sha256": digest(ROOT / "scripts/building_select76.py"),
        },
    )
    print("PROBED", name, len(observed), flush=True)


def summary(data):
    points = sum(r["grid"] for r in data.values())
    hits = sum(r["hits"] for r in data.values())
    assert len(data) == 94 and all(0 < o["hits"] <= o["grid"] for o in data.values())
    assert all(o["objects"]["main"] == 1 for o in data.values())
    return {
        "footprints": len(data),
        "grid_points": points,
        "grid_hits": hits,
        "main_above_20cm": [k for k, r in data.items() if r["main_bbox_low_m"] > 0.2],
    }


def record(folder, rows, compare=False):
    a, b = [json.loads((folder / (key + ".json")).read_bytes()) for key in EDITIONS]
    assert a["grid_sha256"] == b["grid_sha256"] == grid_signature(folder / "grid.npz")
    assert a["code_sha256"] == b["code_sha256"] == digest(__file__)
    assert a["index_sha256"] == b["index_sha256"] == digest(index.__file__)
    assert a["buildings"] == b["buildings"] and a["buildings"].keys() == rows.keys()
    with np.load(folder / "grid.npz", allow_pickle=False) as coords:
        for scene in EDITIONS:
            with np.load(folder / (scene + ".npz"), allow_pickle=False) as z:
                assert coords.files == z.files == list(rows)
                for key in rows:
                    raw = z[key]
                    expected = a["buildings"][key]
                    assert raw.shape == (len(coords[key]),) == (expected["grid"],)
                    assert raw.dtype == np.dtype("<i4")
                    assert (
                        hashlib.sha256(raw.tobytes()).hexdigest()
                        == expected["heights_mm_sha256"]
                    )
                    assert (raw >= CLEAR * 1000).sum() == expected["hits"]
    result = {
        "method": "Vertical samples through fitted building inputs. One grid shared by both scenes. Highest tagged mesh hit at or above the cutoff. No survey validation, terrain test, structural support or floor area inference.",
        "pitch_m": PITCH,
        "min_z_m": CLEAR,
        "ledger_sha256": digest(index.LEDGER),
        "sources": [
            {k: v for k, v in doc.items() if k != "buildings"} for doc in (a, b)
        ],
        "summary": summary(a["buildings"]),
        "buildings": a["buildings"],
    }
    verify(result, rows)
    if compare:
        assert result == json.loads(REPORT.read_bytes())
        print("SAME BUILDINGS IN BOTH SAVES")
    else:
        save(REPORT, result)


def verify(result, rows):
    assert result["ledger_sha256"] == digest(index.LEDGER)
    assert result["buildings"].keys() == rows.keys()
    assert result["pitch_m"] == PITCH and result["min_z_m"] == CLEAR
    assert result["summary"] == summary(result["buildings"])
    assert len({x["grid_sha256"] for x in result["sources"]}) == 1
    for tag, source in zip(EDITIONS, result["sources"], strict=True):
        assert source["revision"] == tag
        assert source["scene_sha256"] == digest("scenes/" + tag + ".blend")
        assert source["code_sha256"] == digest(__file__)
        assert source["index_sha256"] == digest(index.__file__)
        assert source["panel_sha256"] == digest(ROOT / "scripts/building_select76.py")
    print("VERIFIED GRID", result["summary"])


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run from the project root with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step", choices=("prepare", "probe", "record", "check", "compare")
    )
    parser.add_argument("folder", nargs="?", type=Path)
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    ledger = index.records()
    if args.step == "check":
        verify(json.loads(REPORT.read_bytes()), ledger)
    else:
        if not args.folder or not args.folder.resolve().is_relative_to(
            ROOT / "scratch"
        ):
            parser.error("Use a separate path under scratch")
        if args.step == "prepare":
            args.folder.mkdir(exist_ok=False)
            prepare(args.folder, ledger)
        elif args.step == "probe":
            probe(args.folder, ledger)
        else:
            record(args.folder, ledger, args.step == "compare")
