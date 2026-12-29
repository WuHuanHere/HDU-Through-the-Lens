"""Compare camera-matched pilot images and batch telemetry without reusing failed takes."""

import argparse
import math
from pathlib import Path
from statistics import median

import numpy as np
from daybreak_assets76 import META, PILOT, RAW
from daybreak_sources76 import doc, save_new, sha
from PIL import Image

TRIAL = META / "xiasha76-daybreak-trial.json"
SUMMARY = META / "xiasha76-daybreak-capture.json"


def compare(src, dst):
    def channels(path):
        with Image.open(path) as im:
            assert im.mode == "RGB" and im.size == (960, 540)
            return np.asarray(im, dtype=np.float32)

    x, y = channels(src), channels(dst)
    diff = x - y
    mse = float(np.mean(diff**2, dtype=np.float64))
    return {
        "stage": int(src.stem),
        "mae": round(float(np.mean(np.abs(diff), dtype=np.float64)), 6),
        "max": int(np.max(np.abs(diff))),
        "psnr_db": round(10 * math.log10(255**2 / mse), 3) if mse else None,
        "baseline_sha256": sha(src),
        "pilot_sha256": sha(dst),
    }


def stats(folder):
    spec = doc(folder / "source.json")
    frames = doc(folder / "frames.json")
    assert set(frames) == set(map(str, spec["frames"]))
    batches = {x["batch"]: None for x in frames.values()}
    for name in batches:
        rec = doc(folder / "batches" / name / "status.json")
        assert rec["exit"] == 0 and rec["source_sha256"] == sha(folder / "source.json")
        batches[name] = rec
    groups = {}
    for g in spec["shots"]:
        rows = [v for v in frames.values() if v["camera"] == g["name"]]
        names = {r["batch"] for r in rows}
        assert all(i in batches for i in names)
        warm = [
            frames[str(j)]["seconds"]
            for n in sorted(names)
            for j in batches[n]["indices"][1:]
        ]
        groups[g["name"]] = {
            "frames": len(rows),
            "batches": len(names),
            "elapsed_s": round(sum(batches[n]["elapsed"] for n in names), 3),
            "median_after_first_s": round(median(warm), 3) if warm else None,
        }
    peaks = [r["peaks"] for r in batches.values()]
    return {
        "camera_stats": groups,
        "resolution": [spec["width"], spec["height"]],
        "samples": spec["samples"],
        "frames": len(frames),
        "scene_sha256": spec["sha256"],
        "source_sha256": sha(folder / "source.json"),
        "receipt_sha256": sha(folder / "frames.json"),
        "batch_elapsed_s": round(sum(r["elapsed"] for r in batches.values()), 3),
        "max_sampled_memory_mib": {
            k: round(max((p.get(k, 0) or 0) for p in peaks) / scale, 1)
            for k, scale in (
                ("MemoryPeak", 2**20),
                ("MemorySwapCurrent", 2**20),
                ("vram_mib", 1),
            )
        },
        "batches": len(batches),
    }


def pilot(folder):
    spec = doc(folder / "source.json")
    new = doc(PILOT / "source.json")
    for key in (
        "sha256",
        "frames",
        "seed",
        "shutter",
        "width",
        "height",
        "sampling",
        "denoise_device",
        "samples",
        "compositor",
        "backend",
        "shots",
        "proof",
    ):
        assert new[key] == spec[key]
    (batch,) = (folder / "batches").iterdir()
    rec = doc(batch / "status.json")
    assert rec["exit"] != 0 and rec["log_sha256"] == sha(batch / "blender.log")
    maps = [compare(p, PILOT / p.name) for p in sorted(batch.glob("*.png"))]
    assert [r["stage"] for r in maps] == spec["frames"][:6] and max(
        r["max"] for r in maps
    ) <= 2
    base = stats(PILOT)
    base.update(
        {
            "baseline_status": "Interrupted at a camera change. For diagnosis only. No baseline frame in the edit.",
            "baseline_manifest_sha256": sha(folder / "source.json"),
            "baseline_log_sha256": rec["log_sha256"],
            "comparison": maps,
            "method": "Blender 5.3.1 -b --disable-depsgraph-on-file-load then -f. One camera per worker. Cycles graph sampled at frame centre and both sides of the shutter. GPU OIDN, CPU full-precision composite. Times depend on memory pressure. Process cgroup sampled every 10 s. VRAM is device-wide.",
        }
    )
    save_new(TRIAL, base)
    print(
        "Matched trials",
        len(maps),
        "max error",
        max(r["max"] for r in maps),
        "elapsed",
        base["batch_elapsed_s"],
    )


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    if args.reference:
        pilot(args.reference)
    else:
        report = stats(RAW)
        report["trial_sha256"] = sha(TRIAL)
        save_new(SUMMARY, report)
        print(report)
