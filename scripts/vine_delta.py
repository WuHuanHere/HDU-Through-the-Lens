"""Local bounds of the Wenyi revision. Compare numeric NPZs, never scene binaries.

Exterior means outside the chosen modelling window, not a property boundary.
Test shared mesh coordinates, topology, material slots, exterior paving corners,
placement and movement records. Texture graphs are checked in Blender separately.
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

BOX = (-82, 758, 22, 809)
ROAD = "道路 · 中心线扩宽"
STAIR = "宿舍6北 · 楼梯与排架"


def hashed(array):
    assert not array.dtype.hasobject
    h = hashlib.sha256()
    h.update(repr((array.shape, array.dtype.str)).encode())
    h.update(memoryview(np.ascontiguousarray(array)).cast("B"))
    return h.hexdigest()


def outside(x, y):
    a, b, c, d = BOX
    return (x <= a) | (x >= c) | (y <= b) | (y >= d)


def fixed(items, data):
    """Instance attributes may refer to arrays by mutable packing index."""
    result = Counter()
    short = {}
    for group, name, p, scale, rot, tags in items:
        if not outside(*p[:2]):
            continue
        if (
            tags.get("osm") == "w512991394"
            and not tags["southern"]
            and 740 < p[1] < 742
        ):
            assert name.startswith("Rear of Wenyi ")
            k = tags["floor"], tags["bay"]
            assert k not in short
            short[k] = (p, (group, name, scale, rot, tags))
            continue
        if isinstance(tags.get("exposed"), str):
            tags = {**tags, "exposed": hashed(data[tags["exposed"]])}
        key = json.dumps(
            [group, name, p, scale, rot, tags], sort_keys=True, ensure_ascii=False
        )
        result[key] += 1
    return result, short


def stair_edges(items, data):
    """Only the north-facing 18.8 m return has a different stair."""
    (idx,) = [i for i, row in enumerate(items) if row[1] == STAIR]
    v = data["v" + str(idx)]
    # Include the projecting hip edge, up to 0.4 m past the east wall.
    mask = (
        (v[:, 0] < -15.23) | (v[:, 0] > 4.46) | (v[:, 1] < 737.18) | (v[:, 1] > 743.46)
    )
    return (
        hashed(v[mask]),
        int(mask.sum()),
        [float(v[:, 2].min()), float(v[:, 2].max())],
    )


def shapes(items, data):
    """SHA-256 for each complete geometry buffer. Repeated names use occurrence."""
    table = {}
    count = Counter()
    for i, (group, name, _, mats) in enumerate(items):
        n = (group, name)
        key = (*n, count[n])
        count[n] += 1
        table[key] = (tuple(hashed(data[key + str(i)]) for key in "viof"), tuple(mats))
    return table


def road(items, data):
    (idx,) = [i for i, row in enumerate(items) if row[1] == ROAD]
    mats = items[idx][3]
    vertices, indices, offsets, faces = (data[key + str(idx)] for key in "viof")
    p = vertices[indices]
    mask = outside(*p[:, :2].T)
    # Sorting makes these fingerprints invariant to batching and mesh indices.
    materials = np.repeat(faces, np.diff(np.r_[offsets, len(p)]))[mask]
    p = p[mask].copy()
    p[p == 0] = 0
    result = {}
    for j, name in enumerate(mats):
        rows = p[materials == j]
        if len(rows):
            result[name] = (len(rows), hashed(rows[np.lexsort(rows.T)]))
    return result


def snapshot(path):
    with np.load(path, allow_pickle=False) as data:
        m = json.loads(data["manifest"].tobytes())
        meshes = shapes(m["objects"], data)
        corner = road(m["objects"], data)
        placed, short = fixed(m["instances"], data)
        stride = {
            k: hashed(data[k]) for k in data.files if re.fullmatch(r"stride\d+", k)
        }
        return {
            "edition": m["edition"],
            "meshes": meshes,
            "corners": corner,
            "placed": placed,
            "short": short,
            "stair": stair_edges(m["objects"], data),
            "total": len(m["instances"]),
            "walk": m["walk"],
            "motions": m["motions"],
            "stride": stride,
            "street": m["street_life"],
        }


def compare(a, b):
    assert a["edition"] == 72 and b["edition"] == 73
    assert a["walk"] == b["walk"] and a["motions"] == b["motions"]
    assert a["stride"].keys() == b["stride"].keys()
    changed_paths = sorted(k for k in a["stride"] if a["stride"][k] != b["stride"][k])
    assert changed_paths == ["stride38", "stride39", "stride40"], changed_paths
    assert a["street"].keys() == b["street"].keys()
    assert [k for k in a["street"] if a["street"][k] != b["street"][k]] == ["藤廊北"]
    assert a["placed"] == b["placed"], (a["placed"] - b["placed"]).most_common(3)
    assert a["short"].keys() == b["short"].keys() and len(a["short"]) == 23
    for k, (p, attributes) in a["short"].items():
        q, other = b["short"][k]
        assert attributes[:2] == other[:2] and attributes[3:] == other[3:]
        # Subtracting the two different margins in reverse order may move
        # the last bit of a double. Blender stores these scale values as floats.
        assert np.array_equal(np.float32(attributes[2]), np.float32(other[2]))
        assert p[2] == q[2] and q[0] < p[0]
        assert abs(np.linalg.norm(np.subtract(p, q)) - 2.852) < 0.00001
    assert a["stair"] == b["stair"], (a["stair"], b["stair"])
    assert a["corners"] == b["corners"], "paving outside the local window changed"
    left, right = a["meshes"], b["meshes"]
    common = left.keys() & right.keys()
    changed = sorted(key for key in common if left[key] != right[key])
    assert all(
        key[1] in (ROAD, STAIR) or key[1].startswith("Wisteria ") for key in changed
    ), changed
    gone = sorted(left.keys() - right.keys())
    assert [name for _, name, _ in gone] == ["文一苑 · 藤廊"]
    new = sorted(right.keys() - left.keys())
    return {
        "versions": [a["edition"], b["edition"]],
        "bounds_m": BOX,
        "method": "Object counts use generator meshes, not final Blender data blocks. Exterior paving uses coordinates with multiplicity by material, not face identity.",
        "unchanged_meshes": len(common) - len(changed),
        "changed_meshes": changed,
        "added_meshes": new,
        "removed_meshes": gone,
        "instances": [a["total"], b["total"]],
        "identical_outside_instances": a["placed"].total(),
        "north_return": {
            "moved_rooms": len(b["short"]),
            "shift_m": 2.852,
            "other_stair_vertices": a["stair"][1],
            "z_extent": a["stair"][2],
        },
        "identical_outside_road_corners": sum(n for n, _ in a["corners"].values()),
        "road": a["corners"],
        "walk": len(a["walk"]),
        "actors": len(a["motions"]),
        "changed_stride": changed_paths,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "before", nargs="?", type=Path, default=Path("scratch/xiasha72.npz")
    )
    parser.add_argument(
        "after", nargs="?", type=Path, default=Path("scratch/xiasha73.npz")
    )
    args = parser.parse_args()
    if not __debug__:
        sys.exit("Python assertions are required")
    print(
        json.dumps(
            compare(snapshot(args.before), snapshot(args.after)),
            ensure_ascii=False,
            indent=2,
        )
    )
