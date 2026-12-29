"""Offline comparison and optional installation of the verified detail print.

Use the post environment for 'build' and 'verify'. Review the temporary film
and matched statistics before deciding whether to 'keep'. All commands leave
the signed camera masters, original cut and canopy version intact.
"""

import argparse
import fcntl
import json
import subprocess
import tempfile
from pathlib import Path

import axis_shade as shade
import native_pass
import splice_detail
from axis_uhd import doc
from campus_edit import FIRST, FPS, TOTAL
from produce_sky import ROOT, digest, save

VIDEO = shade.VIDEO.with_name("campus-detail.mp4")
REPORT = shade.REPORT.with_name("xiasha76-detail-print.json")
WORK = Path("scratch/xiasha76-detail-print")
METHOD = (
    "Original 76 under-canopy print with selected complete shots replaced "
    "from verified Cycles UHD frames, before any video compression. "
    "Post used the same temporal filter, HD output and canopy shadow curves. "
    "Read both encoded streams as BGR24 and compare within-shot only. "
    "Packets outside those shots and the full AAC stream must be identical. "
    "Original registration/flow and alternate registration are both reported."
)


def signature():
    return {
        key: digest(Path("scripts") / (key + ".py"))
        for key in (
            "axis_shade",
            "conform_sky",
            "splice_detail",
            "detail_print",
            "resolve_shot",
            "rooms_detail",
            "rooms_study",
            "native_pass",
            "native_compare",
            "verify_detail",
            "temporal",
            "compare_light",
            "stabilize_light",
        )
    }


def inputs(shots):
    import resolve_shot as resolve

    clips = {}
    for number, kernel in shots.items():
        directory = resolve.paths(number, kernel)
        folder, item, hashes = resolve.sources(number)
        a, b = item["first"], item["last"]
        quality = doc(directory / "quality.json")
        assert quality["shot"] == item["name"]
        assert quality["range"] == [a, b] and quality["method"] == resolve.METHOD
        assert quality["summary"]["triples"] == b - a - 1
        for filename, sha in quality["checks"].items():
            assert (directory / filename).resolve().is_relative_to(directory.resolve())
            assert digest(directory / filename) == sha
        assert all(signature()[key] == sha for key, sha in quality["code"].items())
        recipe = doc(directory / "resolve.json")
        assert recipe["source"] == str(folder) and recipe["kernel"] == kernel
        assert recipe["inputs"] == {str(k): v for k, v in hashes.items()}
        post = doc(directory / "post" / f"{a}-{b}.json")
        assert post["input"]["shot"] == item["name"] and post["input"]["range"] == [
            a,
            b,
        ]
        assert post["input"]["flow_width"] == 1280 and post["input"]["strength"] == 0.59
        assert post["input"]["source"] == [
            digest(directory / "direct" / f"{i}.png") for i in range(a, b + 1)
        ]
        for i, frame in zip(range(a, b + 1), post["frames"], strict=True):
            path = directory / "post" / f"{i}.png"
            assert (
                frame["frame"] == i
                and not path.is_symlink()
                and digest(path) == frame["sha256"]
            )
        clips[number] = {
            "kernel": kernel,
            "shot": item["name"],
            "frames": [a, b],
            "png": quality,
            "native_source": digest(folder / "source.json"),
            "native_frames": digest(folder / "frames.json"),
            "post": str(directory / "post"),
            "fixed_shadow_gain": shade.GAINS.get(number),
            "sample_comparison_sha256": (
                digest(native_pass.report(number))
                if number != 13
                else None
            ),
        }
    return clips


def frames(movie, a, b):
    import numpy as np

    width, height = 1920, 1080
    assert (a - FIRST) % FPS == 0
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "1",
        "-ss",
        str((a - FIRST) // FPS),
        "-i",
        str(movie),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=in_color_matrix=bt709:in_range=tv:out_range=full",
        "-frames:v",
        str(b - a + 1),
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "bgr24",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            for i in range(a, b + 1):
                raw = proc.stdout.read(width * height * 3)
                if len(raw) != width * height * 3:
                    raise ValueError(("short decode", movie, i))
                yield np.frombuffer(raw, "u1").reshape(height, width, 3)
            assert not proc.stdout.read(1) and proc.wait() == 0
        finally:
            if proc.poll() is None:
                proc.terminate()


def proof(movie, shots):
    import cv2 as cv
    import numpy as np
    import resolve_shot as resolve

    cv.setNumThreads(3)
    base = shade.inspect()
    report = splice_detail.readback(
        movie, {n: Path(r["post"]) for n, r in shots.items()}
    )
    for number, row in shots.items():
        a, b = row["frames"]
        stream = zip(frames(shade.VIDEO, a, b), frames(movie, a, b), strict=True)
        sample = resolve.measurements(stream, a, b)
        row["encoded"] = resolve.summary(*sample)
        print("ENCODED", number, json.dumps(row["encoded"]), flush=True)
    return {
        **report,
        "revision": "xiasha76",
        "video": str(VIDEO),
        "sha256": digest(movie),
        "bytes": movie.stat().st_size,
        "parent_sha256": base["sha256"],
        "scene_sha256": base["scene_sha256"],
        "score_sha256": base["score_sha256"],
        "credits_sha256": base["credits_sha256"],
        "no_graphics": True,
        "method": METHOD,
        "scripts": signature(),
        "opencv": cv.__version__,
        "numpy": np.__version__,
        "shots": {str(n): row for n, row in shots.items()},
    }


def inspect(movie=VIDEO, path=REPORT):
    """Portable readback without OpenCV, source frames or cache paths."""
    base = shade.inspect()
    assert not path.is_symlink() and not movie.is_symlink()
    report = doc(path)
    assert report["parent_sha256"] == base["sha256"] and report["method"] == METHOD
    assert report["video"] == str(VIDEO) and report["sha256"] == digest(movie)
    assert report["bytes"] == movie.stat().st_size
    assert report["scripts"] == signature() and report["no_graphics"]
    for key in (
        "revision",
        "scene_sha256",
        "score_sha256",
        "credits_sha256",
        "fps",
        "width",
        "height",
        "duration_s",
        "decoded",
        "pts_checked",
        "keyed_cuts",
        "audio",
    ):
        assert report[key] == base[key], key
    assert len(report["cuts"]) == len(base["cuts"]) == 21
    selected = {int(k) for k in report["shots"]}
    parts = splice_detail.cuts(selected)
    replaced = sum(n for _, n, i in parts if i is not None)
    assert report["packets"] == {
        "changed": replaced,
        "unchanged_video": TOTAL - replaced,
        "unchanged_audio": base["packets"]["unchanged_audio"],
    }
    for index, (old, new) in enumerate(
        zip(base["cuts"], report["cuts"], strict=True), 1
    ):
        if index not in selected:
            assert old == new
            continue
        row = report["shots"][str(index)]
        assert row["fixed_shadow_gain"] == shade.GAINS.get(index)
        if index != 13:
            assert row["sample_comparison_sha256"] == digest(native_pass.report(index))
            pilot = doc(native_pass.report(index))
            assert row["native_source"] == pilot["recipe_sha256"]
            assert all(report["scripts"][k] == h for k, h in pilot["scripts"].items())
        assert all(report["scripts"][k] == h for k, h in row["png"]["code"].items())
        shot = shade.SHOTS[index - 1]
        assert row["shot"] == new["name"] == old["name"] == shot["name"]
        assert row["frames"] == [shot["first"], shot["last"]] == row["png"]["range"]
        assert (
            row["encoded"]["triples"]
            == row["png"]["summary"]["triples"]
            == shot["last"] - shot["first"] - 1
        )
    return report


def run(action, shots):
    if action == "check":
        print("VERIFIED", VIDEO, inspect()["sha256"])
        return
    splice_detail.cuts(shots)
    name = "-".join(f"d{n}-{shots[n]}" for n in sorted(shots))
    folder = WORK / name
    if folder.resolve() != ROOT / folder:
        raise ValueError("Unexpected local directory")
    folder.mkdir(exist_ok=True, parents=True)
    movie, report = folder / VIDEO.name, folder / REPORT.name
    with (WORK / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "build":
            if movie.exists() or report.exists():
                raise FileExistsError(folder)
            sources = inputs(shots)
            with tempfile.TemporaryDirectory(dir=folder) as directory:
                temp = Path(directory)
                target = temp / VIDEO.name
                splice_detail.assemble(
                    temp, target, {n: Path(r["post"]) for n, r in sources.items()}
                )
                review = proof(target, sources)
                save(temp / REPORT.name, review)
                assert inspect(target, temp / REPORT.name) == review
                target.rename(movie)
                (temp / REPORT.name).rename(report)
        data = inspect(movie, report)
        assert shots == {int(k): v["kernel"] for k, v in data["shots"].items()}
        if action == "verify":
            assert data == proof(movie, inputs(shots))
            save(
                folder / "verified.json",
                {"report": digest(report), "video": digest(movie)},
            )
        elif action == "keep":
            import shutil

            assert doc(folder / "verified.json") == {
                "report": digest(report),
                "video": digest(movie),
            }
            if VIDEO.exists() or REPORT.exists():
                raise FileExistsError(VIDEO)
            # Preserve an independent reviewed source copy. Publish without overwriting.
            with tempfile.TemporaryDirectory(dir=VIDEO.parent) as directory:
                temp = Path(directory) / VIDEO.name
                shutil.copyfile(movie, temp)
                assert digest(temp) == data["sha256"]
                VIDEO.hardlink_to(temp)
            with REPORT.open("xb") as out:
                out.write(report.read_bytes())
            assert data == inspect()
        print(action, folder, data["packets"], flush=True)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python from the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("build", "verify", "keep", "check"))
    for i in splice_detail.AVAILABLE:
        cli.add_argument("--d" + str(i), choices=("area", "quarter", "tent", "lanczos"))
    args = cli.parse_args()
    selected = {i: k for i in splice_detail.AVAILABLE if (k := getattr(args, f"d{i}"))}
    run(args.action, selected)
