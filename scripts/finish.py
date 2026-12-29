"""Conform Cycles frames to a Rec.709 deliverable. No generated imagery or optical in-betweening."""

import argparse
import json
import struct
import subprocess
import sys
from pathlib import Path

from reel import total

root = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([str(c) for c in args], check=True, cwd=root)


def master(sound):
    name = sound / "master.wav"
    if not name.is_file():
        run(
            "ffmpeg",
            "-loglevel",
            "error",
            "-n",
            "-i",
            sound / "premix.wav",
            "-af",
            "volume=5.28dB",
            "-ar",
            48000,
            "-c:a",
            "pcm_s24le",
            name,
        )
    return name


def verify(folder, size):
    dimensions = (size, round(size * 9 / 16))
    for i in range(1, total + 1):
        file = folder / f"{i:05}.png"
        with file.open("rb") as fp:
            head = fp.read(24)
            fp.seek(-8, 2)
            if (
                head[:8] != b"\x89PNG\r\n\x1a\n"
                or struct.unpack(">II", head[16:]) != dimensions
                or fp.read() != b"IEND\xaeB`\x82"
            ):
                sys.exit(f"Incomplete or wrong resolution: {file}")


def encode(folder, sound, out, width):
    verify(folder, width)
    temp = out.with_suffix(".stage.mp4")
    if out.exists():
        raise FileExistsError(out)
    run(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-xerror",
        "-y",
        "-framerate",
        24,
        "-start_number",
        1,
        "-i",
        folder / "%05d.png",
        "-i",
        master(sound),
        "-vf",
        "ass=docs/title.ass,fade=in:0:9,fade=out:749:19,scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        16,
        "-threads",
        8,
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        48000,
        "-movflags",
        "+faststart",
        "-metadata",
        "title=HDU Through the Lens",
        "-metadata",
        "comment=Xiasha campus reconstruction study · © OpenStreetMap contributors · https://www.openstreetmap.org/copyright",
        "-t",
        total / 24,
        temp,
    )
    result = json.loads(
        subprocess.check_output(
            ["ffprobe", "-loglevel", "error", "-count_frames", "-show_streams", "-of", "json", temp]
        )
    )
    video, sound = result["streams"]
    assert (
        video["width"] == width
        and int(video["nb_read_frames"]) == total
        and video["avg_frame_rate"] == "24/1"
    )
    assert sound["channels"] == 2 and abs(float(sound["duration"]) - total / 24) < 0.03
    temp.rename(out)
    print(
        out,
        video["codec_name"],
        video["width"],
        video["height"],
        total,
        sound["sample_rate"],
        video["duration"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("revision")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--score", type=Path, default=root / "audio/through-01")
    a = p.parse_args()
    folder = root / f"renders/{a.revision}-{a.width}-s{a.samples}"
    (root / "output").mkdir(exist_ok=True)
    encode(
        folder, a.score, root / f"output/HDU Through the Lens - {a.revision} - {a.width}.mp4", a.width
    )
