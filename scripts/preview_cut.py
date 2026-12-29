"""Build a separate, lower-cost motion study from the actual .blend camera rig.

The only output location is scratch. No file from this command is accepted by
the film renderer or its conform pass. Requires Linux, Embree 4 development
files, GCC, FFmpeg, Blender and a locked campus_edit-compatible master.
"""

import argparse
import json
import math
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path

from campus_edit import FIRST, FPS, LAST, edit
from PIL import Image
from produce_sky import ROOT, digest, save
from sample_sky import reserve
from sky_credits import credit_text

CODE = (
    "layout_view.cpp",
    "layout_view.py",
    "preview_cut.py",
    "surface_classes.py",
    "seasons.py",
    "phenology.py",
    "campus_edit.py",
    "sky_credits.py",
)


def plan(source, start, end, sheet):
    if (
        source == ""
        or not source.startswith("xiasha")
        or not source[6:].isascii()
        or not source[6:].isdigit()
        or int(source[6:]) < 72
    ):
        raise ValueError("requires xiasha72 or a later compatible file")
    if not FIRST <= start <= end <= LAST or (
        sheet and (len(sheet) > 100 or start != FIRST or end != LAST)
    ):
        raise ValueError("choose a valid edit range or up to 100 independent frames")
    frames = sheet if sheet else list(range(start, end + 1))
    if frames != sorted(set(frames)) or not FIRST <= frames[0] <= frames[-1] <= LAST:
        raise ValueError("use unique, increasing frame numbers in the 96 s edit")
    return frames


def video_check(path, w, count):
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_streams",
                "-count_frames",
                "-i",
                str(path),
            ]
        )
    )
    video, audio = data["streams"]
    if not (
        video["codec_name"] == "h264"
        and video["width"] == w
        and video["height"] == w * 9 // 16
        and int(video["nb_read_frames"]) == count
        and video["avg_frame_rate"] == f"{FPS}/1"
        and abs(float(video["duration"]) - count / FPS) < 0.0005
        and audio["codec_name"] == "aac"
        and int(audio["sample_rate"]) == 48000
        and audio["channels"] == 2
        and abs(float(audio["duration"]) - count / FPS) < 0.002
    ):
        raise ValueError("layout video/audio mismatch")
    timing = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_frames",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                str(path),
            ]
        )
    )["frames"]
    if len(timing) != count or any(
        abs(float(f["best_effort_timestamp_time"]) - i / FPS) > 1e-5
        for i, f in enumerate(timing)
    ):
        raise ValueError("layout timestamp mismatch")
    return {
        "frames": count,
        "sha256": digest(path),
        "sample_rate": int(audio["sample_rate"]),
        "width": w,
    }


def verify(work, revision, frames, width, sheet):
    info = json.loads((work / "view.json").read_text())
    if info["revision"] != revision or [row[0] for row in info["frames"]] != frames:
        raise ValueError("different frame list")
    shots = list(edit())
    if [info["width"], info["height"], info["fps"]] != [width, width * 9 // 16, FPS]:
        raise ValueError("different size or timing")
    for f, name, camera, sha in info["frames"]:
        s = next(x for x in shots if x["first"] <= f <= x["last"])
        if (
            name != s["name"]
            or not all(math.isfinite(x) for x in camera)
            or len(sha) != 64
        ):
            raise ValueError(f)
    if sheet:
        out = {}
        for n in frames:
            ppm = work / f"{n}.ppm"
            path = work / f"{n}.png"
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-n",
                    "-threads",
                    "1",
                    "-i",
                    str(ppm),
                    "-frames:v",
                    "1",
                    "-update",
                    "1",
                    "-threads",
                    "1",
                    str(path),
                ],
                check=True,
            )
            with Image.open(path) as image, Image.open(ppm) as orig:
                if (
                    image.size != (width, width * 9 // 16)
                    or image.mode != "RGB"
                    or image.tobytes() != orig.tobytes()
                ):
                    raise ValueError(f"image mismatch {n}")
            ppm.unlink()
            out[str(n)] = digest(path)
    else:
        out = video_check(work / "layout.mp4", width, len(frames))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("--width", type=int, default=768)
    p.add_argument(
        "--samples",
        type=int,
        choices=[1, 2, 4],
        default=2,
        help="time and pixel samples per screen pixel",
    )
    p.add_argument("--threads", type=int, default=6)
    p.add_argument("--first", type=int, default=FIRST)
    p.add_argument("--last", type=int, default=LAST)
    p.add_argument(
        "--sheet", type=int, nargs="+", help="export only these proof frames"
    )
    p.add_argument("--compact", action="store_true", help="installed oneTBB proxy only")
    args = p.parse_args()
    if ROOT != Path.cwd() or platform.system() != "Linux":
        p.error("run from the project root on Linux")
    if args.width % 32 or not 256 <= args.width <= 1920 or not 1 <= args.threads <= 64:
        p.error("width multiple of 32, threads 1–64")
    try:
        frames = plan(args.revision, args.first, args.last, args.sheet)
    except ValueError as exc:
        p.error(str(exc))
    scene = Path("scenes", args.revision + ".blend")
    audio = Path("audio/through-sky/master.wav")
    if not scene.is_file() or not audio.is_file():
        p.error("missing scene or mix")
    scratch = ROOT / "scratch"
    scratch.mkdir(exist_ok=True)
    if scratch.is_symlink():
        p.error("a local scratch directory is required")
    with reserve(scratch / "stone69/job.lock"):
        start = time.perf_counter()
        work = Path(tempfile.mkdtemp(prefix=args.revision + "-rehearsal-", dir=scratch))
        print("PRIVATE LAYOUT", work, flush=True)
        meta = {
            "blend": str(scene),
            "scene_sha256": digest(scene),
            "mix_sha256": digest(audio),
            "method": "Timing preview only. No Cycles materials or indirect light.",
            "code": {name: digest(Path("scripts", name)) for name in CODE},
        }
        save(work / "source.json", meta)
        binary = work / "view.so"
        # Build this one helper from the checked-out source; never use cached binary objects.
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-fPIC",
                "-fopenmp",
                "-shared",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-o",
                str(binary),
                "scripts/layout_view.cpp",
                "-lembree4",
            ],
            check=True,
        )
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            str(args.threads),
            "--python-exit-code",
            "1",
        ]
        if args.compact:
            cmd.extend(["-P", "scripts/worker_memory.py"])
        cmd.extend(
            [
                str(scene),
                "-P",
                "scripts/layout_view.py",
                "--",
                args.revision,
                str(work),
                "--width",
                str(args.width),
                "--threads",
                str(args.threads),
                "--samples",
                str(args.samples),
                "--first",
                str(args.first),
                "--last",
                str(args.last),
            ]
        )
        if args.sheet:
            cmd.extend(["--sheet", *map(str, args.sheet)])
        try:
            subprocess.run(
                cmd,
                check=True,
                env=dict(
                    os.environ,
                    OPENBLAS_NUM_THREADS="1",
                    OMP_NUM_THREADS=str(args.threads),
                ),
            )
        finally:
            binary.unlink(missing_ok=True)
        if (
            digest(scene) != meta["scene_sha256"]
            or digest(audio) != meta["mix_sha256"]
            or any(
                digest(Path("scripts", key)) != sha for key, sha in meta["code"].items()
            )
        ):
            raise ValueError("inputs changed during preview")
        result = verify(work, args.revision, frames, args.width, args.sheet)
        (work / "CREDITS.txt").write_text(credit_text())
        record = {
            "seconds": round(time.perf_counter() - start, 3),
            "source": digest(work / "source.json"),
            "timing": digest(work / "view.json"),
            "output": result,
        }
        save(work / "receipt.json", record)
        print(
            "VERIFIED REHEARSAL",
            work if args.sheet else work / "layout.mp4",
            len(frames),
            record["seconds"],
            "seconds",
        )


if __name__ == "__main__":
    main()
