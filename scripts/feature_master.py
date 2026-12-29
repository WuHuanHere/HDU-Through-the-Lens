"""Resumable Cycles render and postproduction for the 64 s cut.

A lock and a manifest bind every rendered frame to one scene, one
lighting/render script set and one quality choice. Written frame hashes
are checked again, including on resume after a lost process. Originals
are never removed. The two review encodes use the same 4K source frames.
"""

import argparse
import datetime
import fcntl
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from feature import FIRST, FPS, LAST, TOTAL, edit
from PIL import Image


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def dump(p, data):
    tmp = p.with_suffix(".writing")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(p)


def read(p):
    return json.loads(p.read_text())


def output(v, width):
    return Path("output") / f"HDU Through the Lens - {v} - {width}.mp4"


def encode(v, dir, scale):
    output_movie = output(v, scale)
    temp = output_movie.with_suffix(".part.mp4")
    master = Path("audio/through-02/master.wav")
    labels = Path("docs/day.ass")
    if output_movie.exists():
        raise FileExistsError(output_movie)
    output_movie.parent.mkdir(exist_ok=True)
    filters = f"scale={scale}:-2:flags=lanczos,ass={labels},fade=in:0:12,fade=out:{TOTAL - 24}:24,scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p"
    command = [
        "ffmpeg",
        "-v",
        "warning",
        "-stats",
        "-xerror",
        "-y",
        "-framerate",
        str(FPS),
        "-start_number",
        str(FIRST),
        "-i",
        str(dir / "%05d.png"),
        "-i",
        str(master),
        "-filter_threads",
        "4",
        "-vf",
        filters,
        "-c:v",
        "libx264",
        "-threads",
        "8",
        "-preset",
        "slow",
        "-crf",
        "16",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=HDU Through the Lens",
        "-metadata",
        "comment=Xiasha • Unofficial 3D study • © OpenStreetMap contributors • https://www.openstreetmap.org/copyright • Model estimates • Che et al., 3D-GloBFP, CC BY 4.0 • https://doi.org/10.6084/m9.figshare.28906499.v3",
        "-t",
        str(TOTAL / FPS),
        str(temp),
    ]
    subprocess.run(command, check=True)
    video, audio = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", temp]
        )
    )["streams"]
    assert (
        video["width"] == scale
        and video["height"] == scale * 9 // 16
        and video["color_space"] == "bt709"
    )
    assert int(video["nb_read_frames"]) == TOTAL and video["avg_frame_rate"] == "24/1"
    assert (
        audio["sample_rate"] == "48000"
        and audio["channels"] == 2
        and abs(float(audio["duration"]) - TOTAL / FPS) < 0.03
    )
    temp.rename(output_movie)
    info = dict(
        version=v,
        source=str(dir),
        frames=TOTAL,
        command=command,
        sha256=digest(output_movie),
        score=digest(master),
        titles=digest(labels),
    )
    dump(Path("data/metadata") / f"{v}-conform-{scale}.json", info)


class Frames:
    def __init__(self, v, width, spp):
        assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 63 and width % 32 == 0 and spp >= 1
        self.v = v
        self.size = (width, width * 9 // 16)
        self.spp = spp
        self.dir = Path("renders") / f"{v}-feature-{width}-s{spp}"
        self.dir.mkdir(exist_ok=True, parents=True)
        self.lease = (self.dir / ".lock").open("a")
        fcntl.flock(self.lease, fcntl.LOCK_NB | fcntl.LOCK_EX)
        self.paths = self.dir / "frames.json"
        self.scene = Path("scenes") / (v + "-explore.blend")
        names = ["feature", "cinema", "render", "air", "weather", "daylight", "radiance"]
        paths = [
            self.scene,
            Path("audio/through-02/master.wav"),
            *(Path("scripts") / (n + ".py") for n in names),
        ]
        self.manifest = {str(p): digest(p) for p in paths}
        self.manifest.update(
            width=width,
            samples=spp,
            first=FIRST,
            last=LAST,
            blender=subprocess.check_output(["blender", "-v"], text=True).splitlines()[0],
        )
        record = self.dir / "source.json"
        if record.exists():
            assert read(record) == self.manifest, "Source or parameters changed. Select a new version."
        else:
            assert not list(self.dir.glob("*.png")) and not self.paths.exists()
            dump(record, self.manifest)
        self.frames = read(self.paths) if self.paths.exists() else {}
        self.reread()

    def reread(self):
        """Complete unlogged frames survive a restart. Quarantine partial writes."""
        for key in self.frames:
            assert (self.dir / (key + ".png")).is_file(), key
        self.adopt(range(FIRST, LAST + 1), verify_existing=True)

    def adopt(self, indices, verify_existing=False):
        for i in indices:
            key = f"{i:05d}"
            p = self.dir / (key + ".png")
            if not p.exists():
                continue
            if key in self.frames:
                if verify_existing:
                    assert digest(p) == self.frames[key], f"Changed frame {key}"
                continue
            try:
                with Image.open(p) as img:
                    assert img.format == "PNG" and img.size == self.size and img.mode == "RGB"
                    img.verify()
            except (OSError, SyntaxError, ValueError):
                p.rename(p.with_suffix(f".interrupted-{time.time_ns()}"))
                continue
            self.frames[key] = digest(p)
        dump(self.paths, dict(sorted(self.frames.items())))

    def render(self, work, batch):
        pending = [i for i in work if str(i) not in self.frames]
        started = time.monotonic()
        for start in range(0, len(pending), batch):
            block = pending[start : start + batch]
            for _ in range(3):
                current = [i for i in block if str(i) not in self.frames]
                if not current:
                    break
                print(
                    "BATCH",
                    datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    len(self.frames),
                    current[0],
                    current[-1],
                    flush=True,
                )
                # Each process starts from the immutable exploration file.
                for p, h in self.manifest.items():
                    if "/" in p:
                        assert digest(Path(p)) == h, p
                args = [
                    "blender",
                    "-b",
                    "--factory-startup",
                    "-t",
                    "6",
                    str(self.scene),
                    "--python-exit-code",
                    "1",
                    "-P",
                    "scripts/render.py",
                    "--",
                    "--width",
                    str(self.size[0]),
                    "--samples",
                    str(self.spp),
                    "--out",
                    str(self.dir),
                    "--indices",
                    *map(str, current),
                ]
                proc = subprocess.run(args)
                self.adopt(current)
                if proc.returncode:
                    print("CYCLES EXIT", proc.returncode, flush=True)
            if any(str(i) not in self.frames for i in block):
                raise RuntimeError("Missing renders after retries")
            print(
                "PROGRESS",
                self.v,
                len(self.frames),
                TOTAL,
                round(time.monotonic() - started, 1),
                flush=True,
            )


def select(action):
    if action == "film":
        return list(range(FIRST, LAST + 1))
    # Adjacent frames, including walking, stone, thin letterforms, court net, and water at two exposures.
    ids = (1, 2, 4, 5, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21)
    frames = []
    for i, q in enumerate(edit(), 1):
        if i in ids:
            j = (q["first"] + q["last"]) // 2
            frames.extend((j, j + 1))
    return frames


def main():
    p = argparse.ArgumentParser()
    p.add_argument("revision")
    p.add_argument("action", choices=["proof", "film", "conform", "status"])
    p.add_argument("--width", type=int, default=3840)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--batch", type=int, default=64)
    o = p.parse_args()
    assert o.batch > 0
    frames = Frames(o.revision, o.width, o.samples)
    if o.action == "status":
        print("VALID", len(frames.frames), TOTAL, flush=True)
        return
    if o.action in ("film", "proof"):
        frames.render(select(o.action), o.batch)
        return
    assert all(str(i) in frames.frames for i in range(FIRST, LAST + 1))
    for width in sorted({o.width, min(o.width, 1920)}, reverse=True):
        movie = output(o.revision, width)
        if not movie.exists():
            encode(o.revision, frames.dir, width)
        subprocess.run(
            [
                sys.executable,
                "scripts/verify_movie.py",
                o.revision,
                str(width),
                str(o.samples),
                "feature",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
