"""Bind checked study PNGs to the reopened files without copying machine logs.

Run after study.sh and reference_sky.sh with their separate stdout logs.
A log is evidence of which project was open. It does not sign rendered
pixels at source. Keep version directories separate, including on resumption.
"""

import argparse
import json
import re
from pathlib import Path

from PIL import Image
from produce_sky import ROOT, digest, save

# Number of views, frame width (or calibrated sensor framing), Cycles samples,
# and scene suffix. All paths are relative to renders/<revision>.
SCHEDULE = {
    ".": (46, 800, 6, ""),
    "reverse": (16, 896, 7, ""),
    "weather": (8, 960, 8, "-explore"),
    "explore": (5, 960, 8, "-explore"),
    "story": (63, 1152, 14, "-explore"),
    "sky-watch/snow": (5, 1440, 20, ""),
    "sky-watch/rooms": (2, 1440, 26, ""),
    "sky-watch/dusk": (6, 1280, 24, ""),
    "sky-watch/edit": (91, 1104, 15, ""),
    "sky-watch/details": (11, 1392, 19, ""),
    "registration": (86, None, 24, "-explore"),
}
SCRIPTS = [
    "proofs.sh",
    "reverse.sh",
    "study.sh",
    "preview.sh",
    "screen_sky.sh",
    "reference_sky.sh",
    "resume_stills.py",
    "render.py",
    "reverse.py",
]


def from_logs(files, version):
    found = {}
    for file in files:
        current = None
        for line in file.read_text(errors="replace").splitlines():
            project = re.match(r"^PROJECT HDU .*? (xiasha[0-9]+(?:-explore)?) ", line)
            if project:
                current = project.group(1)
                assert current in (version, version + "-explore")
            if not line.startswith("RENDER "):
                continue
            _, name = line.split(" ", 1)
            p, seconds = name.rsplit(" ", 1)
            rel = Path(p).resolve().relative_to(ROOT / "renders" / version)
            assert rel.suffix == ".png" and rel not in found
            folder = rel.parent.as_posix()
            assert current == version + SCHEDULE[folder][3], (file, rel, current)
            assert float(seconds) > 0
            found[rel] = float(seconds)
    return found


def record(v, paths, partial=False):
    assert Path.cwd() == ROOT and re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 73
    base = Path("renders") / v
    groups = {k: t for k, t in SCHEDULE.items() if not partial or k != "registration"}
    seen = {k: 0 for k in groups}
    frames = {}
    for key in sorted(paths):
        p = Path(key)
        folder = p.relative_to(base).parent.as_posix()
        if partial and folder == "registration":
            continue
        _, width, _, _ = groups[folder]
        assert not p.is_symlink() and p.resolve().is_relative_to(ROOT / base)
        with Image.open(p) as im:
            assert im.format == "PNG" and im.mode == "RGB"
            if width:
                assert im.size == (width, width * 9 // 16), (p, im.size)
            im.verify()
        seen[folder] += 1
        frames[str(p)] = digest(p)
    assert all(seen[k] == groups[k][0] for k in seen), seen
    scenes = {}
    for name in (v, v + "-explore"):
        p = Path("scenes", name + ".blend")
        rec = json.loads(Path("data/metadata", name + "-flight.json").read_text())
        assert rec["scene_sha256"] == digest(p) and not rec["issues"]
        scenes[str(p)] = rec["scene_sha256"]
    return {
        "revision": v,
        "scenes": scenes,
        "methods": {k: digest("scripts/" + k) for k in SCRIPTS},
        "batches": {
            k: {"files": n, "width": w, "samples": s, "scene": v + suffix}
            for k, (n, w, s, suffix) in groups.items()
        },
        "images": frames,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--study-only", action="store_true")
    args = parser.parse_args()
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use project root and enable assertions")
    rev = args.version
    base = Path("renders", rev)
    report = record(rev, base.rglob("*.png"), args.study_only)
    runs = from_logs(args.logs, rev)
    assert {str(base / k) for k in runs} == set(report["images"])
    dest = Path("data/metadata", rev + "-gallery.json")
    if not args.study_only:
        if dest.exists():
            assert json.loads(dest.read_text()) == report
        else:
            save(dest, report)
    print("REVIEWED", rev, len(runs), round(sum(runs.values()), 2), "s")
