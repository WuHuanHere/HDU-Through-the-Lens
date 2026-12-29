"""Decode the actual output. Check duration, per-cut motion and luminance, and integrated audio."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from finish import verify
from reel import cuts, total

v = sys.argv[1]
width = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 12
film = Path("output") / f"HDU Through the Lens - {v} - {width}.mp4"
feature = len(sys.argv) > 4 and sys.argv[4] == "feature"
if feature:
    from feature import FIRST, TOTAL, edit
    from feature_master import digest, read

    meta = read(Path("data/metadata") / f"{v}-conform-{width}.json")
    assert meta["sha256"] == digest(film)
    assert meta["score"] == digest(Path("audio/through-02/master.wav")) and meta["titles"] == digest(
        Path("docs/day.ass")
    )
    total = TOTAL
    src = Path(meta["source"])
    if not (src / "frames.json").exists():
        src = Path("output/provenance") / src.name
    origin = read(src / "source.json")
    assert origin["samples"] == samples and origin["width"] >= width
    assert origin[f"scenes/{v}-explore.blend"] == digest(Path(f"scenes/{v}-explore.blend"))
    frames_sha = read(src / "frames.json")
    assert len(frames_sha) == TOTAL and all(str(i) in frames_sha for i in range(FIRST, FIRST + TOTAL))
    plan = [(s["name"], s["weather"], s["first"] - FIRST + 1, s["last"] - FIRST + 1) for s in edit()]
else:
    plan = list(cuts())
    src = Path("renders") / f"{v}-{width}-s{samples}"
    verify(src, width)
    assert (src / "source.sha256").read_text().split()[0] == hashlib.sha256(
        Path(f"scenes/{v}.blend").read_bytes()
    ).hexdigest()


def probe(*args):
    return subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", *args])


streams = json.loads(probe("-show_streams", film))["streams"]
video, audio = streams
assert (video["codec_name"], video["width"], video["height"], video["avg_frame_rate"]) == (
    "h264",
    width,
    round(width * 9 / 16),
    "24/1",
)
assert (audio["codec_name"], audio["channels"], audio["sample_rate"]) == ("aac", 2, "48000")
assert abs(float(audio["duration"]) - total / 24) < 0.05
track = json.loads(probe("-select_streams", "v", "-show_entries", "frame=pts_time", film))["frames"]
stamps = [float(t["pts_time"]) for t in track]
assert len(stamps) == total and np.allclose(stamps, np.arange(total) / 24, atol=1e-5)
raw = subprocess.check_output(
    [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-i",
        film,
        "-an",
        "-vf",
        "scale=240:135:flags=area,format=gray",
        "-f",
        "rawvideo",
        "-",
    ]
)
frames = np.frombuffer(raw, np.uint8).reshape((total, 135, 240)).astype(np.float32)


def summary(a):
    return np.round(np.percentile(a, [0, 50, 100]), 4).tolist()


shots = []
for name, weather, first, last, *_ in plan:
    # Exclude intentional fades from continuity tests.
    start = max(13 if feature else 10, first)
    stop = min(total - (24 if feature else 19), last)
    clip = frames[start - 1 : stop]
    intensity = clip.mean(axis=(1, 2))
    delta = np.abs(np.diff(clip, axis=0)).mean(axis=(1, 2))
    assert min(intensity) > 3 and max(intensity) < 249, name
    shots.append(
        dict(
            name=name,
            scene=weather,
            first=first,
            last=last,
            gray_min_med_max=summary(intensity),
            delta_min_med_max=summary(delta),
            max_delta_frame=int(start + 1 + np.argmax(delta)),
            identical_pairs=int(np.count_nonzero(delta == 0)),
        )
    )
if feature:
    assert len(shots) == 21 and all(not shot["identical_pairs"] for shot in shots)
    assert video["color_space"] == "bt709" and int(video["nb_frames"]) == total
loud = subprocess.run(
    [
        "ffmpeg",
        "-hide_banner",
        "-xerror",
        "-i",
        film,
        "-vn",
        "-af",
        "loudnorm=I=-16:TP=-1.7:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ],
    capture_output=True,
    text=True,
    check=True,
)
metrics = json.loads(loud.stderr[loud.stderr.rindex("{") : loud.stderr.rindex("}") + 1])
assert -18 < float(metrics["input_i"]) < -14 and float(metrics["input_tp"]) < -0.5
out = {
    "video": str(film),
    "sha256": digest(film) if feature else hashlib.sha256(film.read_bytes()).hexdigest(),
    "bytes": film.stat().st_size,
    "decoded": len(stamps),
    "width": width,
    "height": video["height"],
    "fps": video["avg_frame_rate"],
    "duration_s": float(video["duration"]),
    "colorspace": video.get("color_space"),
    "audio": "AAC stereo 48000 Hz",
    "integrated_LUFS": metrics["input_i"],
    "true_peak_dBTP": metrics["input_tp"],
    "points": "decoded luma 240x135, fades excluded; differences between consecutive frames within each shot",
    "cuts": shots,
}
Path(f"data/metadata/film-{v}-{width}.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False) + "\n"
)
print(out["decoded"], out["duration_s"], out["integrated_LUFS"], out["true_peak_dBTP"])
print(
    [(s["name"], s["identical_pairs"], s["max_delta_frame"], s["delta_min_med_max"][2]) for s in shots]
)
