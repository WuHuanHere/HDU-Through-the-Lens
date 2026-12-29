"""Check the colour impact of moving Blender's compositor to host memory.

Requires the original 96-sample 1080p study and two independently reopened
host renders. This measures the complete render paths, including any small
differences in GPU evaluation, not a bit-exact test of a single node.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image
from produce_sky import ROOT, digest, load_records, save

BASE = Path("scratch/xiasha73-arbor-study")
REPORT = Path("data/metadata/xiasha73-compositing.json")
KEYS = ("57417", "57449")


def read_spec(folder, host):
    p = BASE / folder
    spec = json.loads((p / "source.json").read_text())
    assert spec["revision"] == "xiasha73" and spec["sha256"] == digest(spec["scene"])
    assert (
        spec["backend"] == "OPTIX"
        and spec["denoise_device"] == "GPU"
        and spec["oidn_budget"]["maxMemoryMB"] == 300
    )
    assert (spec["width"], spec["height"], spec["shots"][14]["samples"]) == (
        1920,
        1080,
        96,
    )
    assert all(
        digest(f"scripts/{name}.py") == sha for name, sha in spec["scripts"].items()
    )
    locked = load_records(p, spec, True)
    if host:
        assert set(locked) == set(KEYS)
        assert spec.pop("compositor") == "CPU FULL"
        for name in ["host_composite", "produce_sky"]:
            del spec["scripts"][name]
    else:
        assert "compositor" not in spec
    rows = {}
    for k in KEYS:
        rec = locked[k]
        assert rec["samples"] == 96
        batch = p / "batches" / rec["batch"]
        meta = json.loads((batch / "status.json").read_text())
        assert meta["exit"] == 0 and meta["first"] <= int(k) <= meta["last"]
        if host:
            log = (batch / "blender.log").read_text().splitlines()
            assert (
                "ORIGINAL COMPOSITOR GPU AUTO" in log
                and log.count("COMPOSITOR CPU FULL") == 1
            )
        rows[k] = {
            "sha256": rec["sha256"],
            "batch_start": meta["start"],
            "batch_end": meta["end"],
            "batch_frames": meta["last"] - meta["first"] + 1,
            "observed_peaks": meta["peaks"],
        }
    spec.pop("ranges")
    return spec, {"source": digest(p / "source.json"), "frames": rows}


def compare(a, b):
    with Image.open(a) as im:
        x = np.array(im, dtype=np.int16)
    with Image.open(b) as im:
        y = np.array(im, dtype=np.int16)
    assert x.shape == y.shape == (1080, 1920, 3)
    diff = y - x
    absolute = np.abs(diff)
    dark = x.max(axis=2) < 64
    light = x.min(axis=2) > 184
    pixel = absolute.max(axis=2)
    return {
        "pixels": pixel.size,
        "absolute_rgb_mean": round(float(absolute.mean()), 7),
        "rgb_bias": [round(float(v), 7) for v in diff.mean(axis=(0, 1))],
        "p99_pixel_max": float(np.quantile(pixel, 0.99)),
        "maximum": int(pixel.max()),
        "over_one_pixel_count": int((pixel > 1).sum()),
        "dark_count": int(dark.sum()),
        "dark_rgb_mean_absolute": round(float(absolute[dark].mean()), 7)
        if dark.any()
        else None,
        "light_count": int(light.sum()),
        "light_rgb_mean_absolute": round(float(absolute[light].mean()), 7)
        if light.any()
        else None,
    }


def main():
    s, ref = read_spec("s96", False)
    comp, host = read_spec("host", True)
    assert comp == s
    pairs = {
        k: compare(BASE / "s96" / (k + ".png"), BASE / "host" / (k + ".png"))
        for k in KEYS
    }
    print(json.dumps(pairs, indent=1))
    doc = {
        "method": "GPU AUTO and CPU FULL complete runs of the same locked D15 shot, 1920 x 1080 at 96 spp. Independent worker launches. RGB code differences in 8-bit PNG. Dark = all source channels below 64, light = all above 184. Observed peaks sampled every 12 seconds per batch, not isolated per frame. Different thread counts and batch lengths. No inference on 4K performance or all shots.",
        "revision": s["revision"],
        "scene_sha256": s["sha256"],
        "blender": s["blender"],
        "gpu": ref,
        "cpu": host,
        "pairs": pairs,
        "script_sha256": digest(__file__),
    }
    if REPORT.exists():
        assert doc == json.loads(REPORT.read_text())
    else:
        save(REPORT, doc)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    main()
