"""Produce standalone, text-free chapter excerpts without touching the feature.

Both versions use their own post frames, the corresponding native scene and
one identical interval of the score. The 74 clip is explicitly for comparison.
The credit sheet and in-file attribution travel with each excerpt.
"""

import argparse
import json
import tempfile
from pathlib import Path

import axis_edit
import campus_edit
import conform_sky as film
from produce_sky import digest, save
from sky_credits import credit_text

OUT = Path("output/xiasha76-axis")
META = Path("data/metadata")
CASES = {
    "reference": ("xiasha74", (13,), "xiasha74-street.mp4"),
    "seasons": ("xiasha76", (13,), "four-seasons.mp4"),
    "context": ("xiasha76", (12, 13, 14), "library-to-residence.mp4"),
}


def receipt(key):
    return META / f"xiasha76-clip-{key}.json"


def inspect(path, key):
    """Lightweight integrity check for publication, with no raw-cache dependency."""
    data = json.loads(receipt(key).read_text())
    name, excerpt, basename = CASES[key]
    plan = list((axis_edit if name == "xiasha76" else campus_edit).edit())
    start = plan[excerpt[0] - 1]["first"]
    stop = plan[excerpt[-1] - 1]["last"]
    assert data["revision"] == name and data["range"] == [start, stop]
    assert data["video"] == str(OUT / basename) and path.name == basename
    assert (
        data["no_graphics"]
        and data["decoded"] == data["pts_checked"] == stop - start + 1
    )
    assert data["audio"]["pcm_samples"] == data["decoded"] * 2000
    assert data["score_sha256"] == digest(film.MASTER)
    assert not path.is_symlink() and digest(path) == data["sha256"]
    assert (path.parent / "CREDITS.txt").read_text() == credit_text()
    return data


def build(key, verify):
    name, excerpt, basename = CASES[key]
    path = OUT / basename
    raw = Path(f"renders/{name}-sky-1920")
    frames = Path(f"renders/{name}-post-1920")
    plan = list((axis_edit if name == "xiasha76" else campus_edit).edit())
    start = plan[excerpt[0] - 1]["first"]
    stop = plan[excerpt[-1] - 1]["last"]
    spec, proof = film.inspect_sources(raw, frames, excerpt=excerpt)
    assert spec["revision"] == name and spec["width"] == 1920 and spec["height"] == 1080
    assert len(proof) == len(excerpt)
    assert all(
        plan[i - 1]["name"] == p["name"] for i, p in zip(excerpt, proof, strict=True)
    )
    if name == "xiasha76":
        check = json.loads((META / "xiasha76-axis.json").read_text())
        assert spec["sha256"] == check["scene_sha256"]
        assert "axis_edit" in spec["scripts"] and spec["shots"][12]["samples"] == 72
    else:
        previous = json.loads((META / "film-xiasha74-1920.json").read_text())
        assert spec["sha256"] == previous["scene_sha256"]
        assert digest(raw / "source.json") == previous["spec_sha256"]
        assert previous["post"][12] == proof[0]
        assert previous["score_sha256"] == digest(film.MASTER)
    assert not OUT.is_symlink()
    if verify:
        original = inspect(path, key)
    else:
        OUT.mkdir(exist_ok=True)
        if path.exists() or receipt(key).exists():
            raise FileExistsError(path)
        credits = OUT / "CREDITS.txt"
        if not credits.exists():
            with credits.open("x") as fp:
                fp.write(credit_text())
        assert credits.read_text() == credit_text()
    with tempfile.TemporaryDirectory(dir=OUT, prefix=".cut-") as directory:
        temp = path if verify else Path(directory) / basename
        if not verify:
            film.encode(
                frames,
                temp,
                1920,
                first=start,
                length=stop + 1 - start,
                crf="13",
                preset="slow",
                excerpt=True,
            )
        details = film.check_video(temp, 1920, frames, excerpt=excerpt)
        details.update(
            revision=name,
            video=str(path),
            sha256=digest(temp),
            bytes=temp.stat().st_size,
            range=[start, stop],
            score_sha256=digest(film.MASTER),
            scene_sha256=spec["sha256"],
            source_sha256=digest(raw / "source.json"),
            post=proof,
            no_graphics=True,
            sections=[plan[i - 1]["section"] for i in excerpt],
            fades_in_out_samples=[1440, 4800],
        )
        if verify:
            assert original == details
        else:
            path.hardlink_to(temp)
            save(receipt(key), details)
    print("VERIFIED", path, details["decoded"], details["audio"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Frame and source checks require Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", choices=CASES)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    build(args.clip, args.verify)
