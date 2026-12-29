"""Audit accepted registration workers without copying host logs or photographs.

The pilot may have rendered directly to registration/. All other pictures
have a matching resume_stills worker outcome, log and accepted digest. Keep
failed and incomplete attempts separate. A proof cannot replace the images.
"""

import argparse
import json
from pathlib import Path

from oidn_budget import MARK, checked
from produce_sky import ROOT, SHUTDOWN, digest, render_errors, save
from resume_stills import state
from study_record import from_logs

META = Path("data/metadata")


def read(path):
    return json.loads(path.read_text())


def validate_worker(path, cameras, seconds, hashes, *, direct=False):
    lines = path.read_text(errors="replace").splitlines()
    assert not render_errors(lines) and "Blender quit" in lines, path
    assert "DENOISE GPU" in lines and "TBB SOFT 4000" in lines
    assert any(line.startswith("DEVICE OPTIX ") for line in lines)
    assert lines.count(MARK) >= 3
    assert lines.count("COMPOSITOR CPU FULL") == len(cameras)
    assert lines.count("TBB CLEAN 0") >= len(cameras)
    draws = [line[7:].rsplit(" ", 1) for line in lines if line.startswith("RENDER ")]
    assert [Path(p).stem for p, _ in draws] == cameras
    for p, elapsed in draws:
        assert seconds[Path(p).stem] == float(elapsed) > 0
        if not direct:
            assert Path(p).parent == path.resolve().parent
    return {
        "log_sha256": digest(path),
        "cameras": {k: hashes[k] for k in cameras},
        "seconds": round(sum(seconds[k] for k in cameras), 2),
        "shutdown_note": SHUTDOWN in lines,
    }


def collect(v, logs):
    folder, sizes, brief = state(v, logs)
    records = from_logs(logs, v)
    seconds = {p.stem: t for p, t in records.items()}
    accepted = brief["files"]
    assert accepted.keys() == seconds.keys()
    assert len(records) == len(sizes) == 86
    batches = []
    seen = set()
    for path in sorted(
        (ROOT / "scratch" / (v + "-reference-checks")).glob("batch-*/accepted.json")
    ):
        outcome = read(path.parent / "outcome.json")
        if outcome["source"] != brief["scene_sha256"]:
            continue
        log = path.parent / "worker.log"
        assert outcome["exit"] == 0 and outcome["log"] == digest(log)
        keys = outcome["batch"]
        assert 1 <= len(keys) <= 8 and not seen.intersection(keys)
        assert read(path) == {k: accepted[k] for k in keys}
        row = validate_worker(log, keys, seconds, accepted)
        row.update({k: outcome[k] for k in ("ram_mib", "swap_mib", "threads")})
        batches.append(row)
        seen.update(keys)
    if seen != set(accepted):
        assert set(accepted) - seen == {"Gateway06"}
        assert from_logs([logs[0]], v) == {
            Path("registration/Gateway06.png"): seconds["Gateway06"]
        }
        row = validate_worker(logs[0], ["Gateway06"], seconds, accepted, direct=True)
        batches.append(row)
    assert folder == Path("renders", v, "registration")
    return {
        "revision": v,
        "scene_sha256": brief["scene_sha256"],
        "settings": {**brief["settings"], "compositor": "CPU FULL"},
        "oidn": checked(),
        "sources": {
            **brief["inputs"],
            "host_composite.py": digest("scripts/host_composite.py"),
        },
        "batches": sorted(batches, key=lambda r: min(r["cameras"])),
        "seconds": round(sum(seconds.values()), 2),
    }


def verify(v, report):
    gallery = read(META / (v + "-gallery.json"))
    scene = f"scenes/{v}-explore.blend"
    assert report["revision"] == gallery["revision"] == v
    assert report["scene_sha256"] == gallery["scenes"][scene] == digest(scene)
    assert report["settings"] == {
        "device": "OPTIX",
        "denoise": "GPU",
        "samples": 24,
        "compositor": "CPU FULL",
    }
    assert report["oidn"]["maxMemoryMB"] == 300
    assert all(digest("scripts/" + k) == h for k, h in report["sources"].items())
    seen = {}
    seconds = 0
    for batch in report["batches"]:
        assert 0 < len(batch["cameras"]) <= 8 and batch["seconds"] > 0
        seconds += batch["seconds"]
        for key, value in batch["cameras"].items():
            p = f"renders/{v}/registration/{key}.png"
            assert p not in seen and digest(p) == gallery["images"][p] == value
            seen[p] = value
    assert abs(report["seconds"] - seconds) < 0.01
    assert len(seen) == gallery["batches"]["registration"]["files"] == 86
    print("REGISTERED", v, len(seen), "cameras", len(report["batches"]), "workers")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision")
    cli.add_argument("logs", type=Path, nargs="*")
    cli.add_argument("--check", action="store_true")
    opts = cli.parse_args()
    assert __debug__ and ROOT == Path.cwd() and bool(opts.logs) != opts.check
    v = opts.revision
    assert v.startswith("xiasha") and v[6:].isdigit() and int(v[6:]) >= 74
    target = META / (v + "-registration-run.json")
    report = read(target) if opts.check else collect(v, opts.logs)
    verify(v, report)
    if not opts.check:
        if target.exists():
            assert read(target) == report
        else:
            save(target, report)
