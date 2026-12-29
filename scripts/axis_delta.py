"""Compare both full source meshes, instances and exposed branch shapes.

Xiasha 76 adds only weather geometry. Match meshes by layer, prototype and
occurrence, never by a numeric array index that shifts on insertion.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from vine_delta import hashed, shapes


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def snapshot(tag):
    path = Path("scratch") / f"{tag}.npz"
    with np.load(path, allow_pickle=False) as z:
        data = json.loads(z["manifest"].tobytes())
        assert "xiasha" + str(data["edition"]) == tag
        objects = data["objects"]
        meshes = shapes(objects, z)
        instances = Counter()
        snow = {}
        for row in data["instances"]:
            props = row[-1]
            if props.get("weather_effect") == "bough":
                key = props.pop("exposed")
                if key not in snow:
                    snow[key] = hashed(z[key])
                props["exposed_sha256"] = snow[key]
            instances[json.dumps(row, sort_keys=True, ensure_ascii=False)] += 1
    return meshes, instances, data["snow"], digest(path)


def compare():
    left, a, winter, signature = snapshot("xiasha74")
    right, b, update, new = snapshot("xiasha76")
    assert not left.keys() - right.keys()
    extra = sorted(right.keys() - left.keys())
    assert len(extra) == 6 and all(row[1].startswith("中轴 · 飘雪 ") for row in extra)
    changed = [key for key in left if right[key] != left[key]]
    assert not changed, changed[:20]
    assert not (a - b), list((a - b).keys())[:3]
    added = [json.loads(k) for k in (b - a).elements()]
    assert len(added) == 22
    assert all(v[-1].get("weather_effect") == "bough" for v in added)
    assert update["banks"] == winter["banks"]
    assert update["flakes"] == winter["flakes"] + 21240
    assert len(update["crowns"]) == len(winter["crowns"])
    identical = {}
    for stem, fmt in [("plan", "json"), ("buildings", "csv")]:
        l, r = [digest(Path("data/metadata") / f"{stem}-xiasha{n}.{fmt}") for n in (74, 76)]
        assert l == r
        identical[stem] = l
    return {
        "base": "xiasha74",
        "revision": "xiasha76",
        "npz_sha256": {"xiasha74": signature, "xiasha76": new},
        "unchanged_sha256": identical,
        "unchanged_meshes": len(left),
        "unchanged_instances": a.total(),
        "added_snow_fields": [name for layer, name, n in extra],
        "extra_flakes": update["flakes"] - winter["flakes"],
        "added_crown_instances": dict(Counter(o[-1]["within_crown"] for o in added)),
        "scope": "Checks positions, faces, indices, material slot names, instances and thaw targets. Excludes Blender materials and camera keys.",
    }


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, ensure_ascii=False))
