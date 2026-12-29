"""Verify the two reopened Video Sequencer projects against post PNGs.

Each render at a cut head, middle or tail must match the intended post frame
more closely than either neighbour. Use low-pass samples for the alignment test
so quantisation, chroma subsampling and different resize kernels are tolerated.
The image sequence is also required to match every decoded RGB byte at native
resolution. The independent strip and embedded WAV checks run in cutting_room.py.
"""

import argparse
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from campus_edit import FIRST, LAST, TOTAL, edit, samples
from PIL import Image, ImageChops
from produce_sky import digest, save

META = Path("data/metadata")


def read(p):
    return json.loads(p.read_text())


@lru_cache(maxsize=5)
def sample(p, expected):
    assert digest(p) == expected, p
    with Image.open(p) as im:
        assert im.width * 9 == im.height * 16 and im.mode == "RGB", (
            p,
            im.size,
            im.mode,
        )
        scaled = im.resize((480, 270), Image.Resampling.BOX)
        return np.asarray(scaled, dtype="f")


def difference(im, ref):
    return round(float(np.abs(im - ref).mean(dtype="f8")), 6)


def native(path, wh, exact=None):
    with Image.open(path) as im:
        if im.mode != "RGB" or im.size != wh:
            raise ValueError(("non-native readback", path, im.size, im.mode, wh))
        if exact is not None:
            with Image.open(exact) as ref:
                if im.mode != ref.mode or im.size != ref.size:
                    raise ValueError(("wrong source", exact))
                box = ImageChops.difference(im, ref).getbbox()
                if box:
                    raise ValueError(("sequence pixels differ", path, box))


def verify(v, width, movie, frames):
    info = read(META / f"film-{v}-{width}.json")
    assert info["width"] == info["original_width"] == width
    assert info["revision"] == v and info["decoded"] == TOTAL
    assert digest(info["video"]) == info["sha256"]
    assert digest("audio/through-sky/master.wav") == info["score_sha256"]
    src = Path(info["post_source"])
    stamps = {}
    receipts = hashlib.sha256()
    for s, item in zip(edit(), info["post"], strict=True):
        receipt = src / f"{s['first']}-{s['last']}.json"
        assert digest(receipt) == item["receipt_sha256"]
        receipts.update(bytes.fromhex(item["receipt_sha256"]))
        for entry in read(receipt)["frames"]:
            stamps[entry["frame"]] = entry["sha256"]
    assert sorted(stamps) == list(range(FIRST, LAST + 1))
    result = {
        "revision": v,
        "width": width,
        "note": "Movie links the AVC master. Frames links all post PNGs. For each of the 63 matching samples, choose between intended frame and available +/-1 neighbours on a 480x270 RGB grid. The movie errors include decoding, compression and resampling differences. Frames additionally checks all native RGB bytes of the 63 samples. Its source is the SHA256 of the 21 ordered, concatenated binary receipt digests.",
    }
    for mode, folder, suffix, expected in (
        ("movie", movie, "", info["sha256"]),
        ("frames", frames, "-frames", receipts.hexdigest()),
    ):
        doc = read(folder / "readback.json")
        assert doc["revision"] == v and doc["method"] == mode
        path = Path(f"scenes/{v}-cut{suffix}.blend")
        assert doc["blend_sha256"] == digest(path)
        assert doc["source_sha256"] == expected
        assert doc["scene_sha256"] == info["scene_sha256"]
        assert doc["score_sha256"] == info["score_sha256"]
        assert doc["frames"] == TOTAL and doc["strips"] == 22 and doc["markers"] == 22
        images = doc.pop("gallery")
        assert set(map(int, images)) == set(samples()) and len(images) == 63
        wh = (width, info["height"])
        assert tuple(doc["readback_size"]) == wh
        rows = []
        for i in sorted(samples()):
            native(
                folder / f"{i}.png", wh, src / f"{i}.png" if mode == "frames" else None
            )
            current = sample(folder / f"{i}.png", images[str(i)])
            values = {
                j - i: difference(current, sample(src / f"{j}.png", stamps[j]))
                for j in range(max(FIRST, i - 1), min(LAST, i + 1) + 1)
            }
            score = values.pop(0)
            rows.append(
                {"frame": i, "mae": score, "neighbour_mae": list(values.values())}
            )
            if score >= min(values.values()) or score > (5 if mode == "movie" else 2):
                raise ValueError((mode, i, score, values))
        doc["samples"] = rows
        if mode == "frames":
            doc["native_exact_rgb_frames"] = len(rows)
        doc["mae_max"] = max(r["mae"] for r in rows)
        doc["mae_mean"] = round(float(np.mean([r["mae"] for r in rows])), 6)
        doc["readback_sha256"] = digest(folder / "readback.json")
        result[mode] = doc
        print(
            "REOPENED",
            mode,
            len(rows),
            "nearest frames correct, mean",
            doc["mae_mean"],
            "max",
            doc["mae_max"],
        )
    path = META / f"{v}-editor.json"
    assert not path.exists() or read(path) == result
    save(path, result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("movie_gallery", type=Path)
    p.add_argument("frames_gallery", type=Path)
    p.add_argument("--width", type=int, default=3840)
    args = p.parse_args()
    assert re.fullmatch(r"xiasha[0-9]+", args.revision)
    verify(args.revision, args.width, args.movie_gallery, args.frames_gallery)
