"""Compare the unpacked Xiasha 76 assembly, geometry and navigation.

Run in the original root or an intact private extraction. Use --against for
a fresh independent rehearsal. No .blend file from a separate Blender save
is required to have the same byte hash as the delivery. Each scene-derived
measurement must first match its own file before the field can be removed.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

V = "xiasha76"
NPZ = Path("scratch") / (V + ".npz")
META = Path("data/metadata")
REPORT = META / (V + "-rebuild.json")
SCENES = (V, V + "-explore")
BOUND = {
    f"{scene}-{tag}": scene
    for scene in SCENES
    for tag in ("flight", "vine", "porch", "axis")
}
BOUND[V + "-positions"] = V + "-explore"
PAIRS = (
    *BOUND,
    V + "-calendar",
    V + "-explore-calendar",
    V + "-explore-audit",
    V + "-explore-west-audit",
    V + "-proportions",
)
INDEPENDENT = (
    "buildings-xiasha76.csv",
    "plan-xiasha76.json",
    "skyline-76.json",
    "xiasha76-explore-lighting.json",
    *(f"{name}.json" for s in SCENES for name in (f"geometry-{s}", f"{s}-surfaces")),
)
MIX = (
    "score.json",
    "CREDITS.txt",
    "flight.wav",
    "place.wav",
    "track.wav",
    "master.wav",
)


def sha(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(path)
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def canonical(data):
    return hashlib.sha256(
        json.dumps(
            data, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def arrays(path):
    members = {}
    with ZipFile(path) as files:
        for entry in files.infolist():
            name = entry.filename
            if not name.endswith(".npy") or name in members:
                raise ValueError(f"Unexpected member {name}")
            with files.open(entry) as f:
                members[name] = hashlib.file_digest(f, "sha256").hexdigest()
    if not members:
        raise ValueError("Empty array archive")
    return len(members), canonical(members)


def read_bound(path, expected):
    data = json.loads(path.read_bytes())
    if data.get("issues"):
        raise ValueError(f"Unresolved issues in {path}")
    if expected and data.pop("scene_sha256") != expected:
        raise ValueError(f"Wrong scene used in {path}")
    return canonical(data)


def measure(root):
    scenes = {s: sha(root / "scenes" / f"{s}.blend") for s in SCENES}
    meta = root / META
    fingerprints = [
        json.loads((meta / f"geometry-{s}.json").read_bytes()) for s in SCENES
    ]
    assert fingerprints[0] == fingerprints[1]
    inputs = {name: sha(meta / name) for name in INDEPENDENT}
    results = {
        name: read_bound(meta / f"{name}.json", scenes.get(BOUND.get(name)))
        for name in PAIRS
    }
    mix = {name: sha(root / "audio/through-sky" / name) for name in MIX}
    count, sig = arrays(root / NPZ)
    return scenes, {
        "geometry": fingerprints[0],
        "npz_members": count,
        "npz_member_hashes_sha256": sig,
        "measurements": results,
        "metadata_files": inputs,
        "mix": mix,
    }


def require_equivalent(base, other):
    if other != base:
        keys = [k for k in set(base) | set(other) if other.get(k) != base.get(k)]
        raise ValueError(f"Rehearsal differs from this edition in {sorted(keys)}")


def compare(other, log, save):
    root = Path.cwd().resolve()
    delivery, data = measure(root)
    if other is not None:
        other = other.resolve(strict=True)
        if other == root or not other.is_dir() or (root / NPZ).samefile(other / NPZ):
            raise ValueError("Independent rehearsal directory required")
        for s in SCENES:
            p = Path("scenes") / f"{s}.blend"
            assert not (root / p).samefile(other / p)
        fresh, candidate = measure(other)
        require_equivalent(data, candidate)
    if save:
        if other is None or log is None:
            raise ValueError("Saving requires both the rehearsal and its log")
        text = log.read_text()
        assert f"Rehearsal {other}\n" in text
        assert "NAVIGATION OK" in text and "OFFLINE REBUILD OK" in text
        assert set(re.findall(r"^MATCHED (.+)$", text, re.MULTILINE)) == set(PAIRS)
        source = re.search(r"^REBUILT FROM CLEAN WORKTREE ([a-f0-9]{40})$", text, re.MULTILINE)
        record = {
            "revision": V,
            "source_revision": source[1] if source else None,
            "script_sha256": sha(Path("scripts/rehearse.sh")),
            "log_sha256": sha(log),
            "offline_assets": int(re.search(r"^FROZEN INPUTS (\d+)$", text, re.MULTILINE)[1]),
            "model": re.search(r"^MODEL ([a-f0-9]{64})$", text, re.MULTILINE)[1],
            "delivery_blend_files": delivery,
            "rebuilt_blend_files": fresh,
            "matching": data,
        }
        with REPORT.open("x") as f:
            json.dump(record, f, indent=1, allow_nan=False)
            f.write("\n")
    check = json.loads(REPORT.read_bytes())
    assert check["revision"] == V and check["delivery_blend_files"] == delivery
    assert sha(Path("scripts/rehearse.sh")) == check["script_sha256"]
    require_equivalent(check["matching"], data)
    print(
        "REHEARSAL" if other else "DELIVERY",
        data["npz_members"],
        "arrays",
        len(PAIRS),
        "measurements",
        len(INDEPENDENT),
        "metadata files",
        len(MIX),
        "mix files",
        data["geometry"]["hash"],
    )


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != Path(__file__).resolve().parents[1]:
        raise SystemExit("Use the project root with assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--against", type=Path)
    cli.add_argument("--log", type=Path)
    cli.add_argument("--save", action="store_true")
    args = cli.parse_args()
    compare(args.against, args.log, args.save)
