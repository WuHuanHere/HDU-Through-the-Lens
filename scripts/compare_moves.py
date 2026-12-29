"""Build local, caption-free 24 fps review files from the two preserved Cycles sequences.

No Blender operation, cross-version frame reuse, timing changes or editorial finishing.
The camera reports are read as frozen records so a future recut cannot change these cues.
"""

import argparse
import hashlib
import json
import os
import subprocess
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    (65, "feature", 48001, 1536, "through-02", "湖面的一天"),
    (68, "flight", 56001, 2304, "through-rise", "风起下沙"),
)
CREDITS = (
    "HDU Through the Lens · Xiasha · Unofficial local study. "
    "© OpenStreetMap contributors https://www.openstreetmap.org/copyright (ODbL 1.0). "
    "Modified estimates: Che et al., 3D-GloBFP Part X v3 https://doi.org/10.6084/m9.figshare.28906499.v3 "
    "and Wanben Wu, CNBH https://doi.org/10.5281/zenodo.7064268 (CC BY 4.0). "
    "See LICENSES.md and SOURCES.md."
)
# Correspondences identify views or subjects, not identical camera tracks.
PAIRS = (
    ("南门初光", 1, 1),
    ("门塔校徽", 2, 2),
    ("穿过南门", 4, 3),
    ("校名石", 5, 4),
    ("中轴航拍", 3, 5),
    ("信义楼", 7, 6),
    ("浅渠", 8, 7),
    ("问鼎广场", 12, 8),
    ("图书馆", 13, 12),
    ("文一苑", 17, 15),
    ("林荫藤廊", 16, 16),
    ("体育馆", 14, 17),
    ("田径场", 15, 18),
    ("月雅湖", 19, 21),
    ("回望校园", 18, 22),
    ("问天夜色", 20, 23),
    ("南门收尾", 21, 24),
)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_cut(version, name, start, count, folder, title):
    meta = ROOT / "data/metadata"
    report = load(meta / f"xiasha{version}-explore-{name}.json")
    film = load(meta / f"xiasha{version}-conform-1920.json")
    assert film["version"] == f"xiasha{version}" and film["frames"] == count
    src = Path(film["source"])
    assert src.parent == Path("renders") and src.name.startswith(
        f"xiasha{version}-{name}-"
    )
    wav = Path("audio") / folder / "master.wav"
    assert sha(ROOT / wav) == film["score"]
    assert report["fps"] == 24 and not report["issues"]
    shots = []
    pos = 0
    for row in report["shots"]:
        frames = row["last"] - row["first"] + 1
        assert row["first"] == pos + start and frames > 1
        shots.append(
            {
                "id": row["name"].split()[0],
                "title": row["section"],
                "start": pos,
                "length": frames,
                "lens": row["lens"],
                "distance": round(row["distance_m"], 2),
                "speed": round(row["distance_m"] * 24 / (frames - 1), 2),
            }
        )
        pos += frames
    assert pos == count
    return {
        "version": version,
        "start": start,
        "count": count,
        "fps": 24,
        "shots": shots,
        "music": title,
        "source": str(src),
        "wav": str(wav),
        "audio": film["score"],
        "file": f"xiasha{version}-clean.mp4",
    }


def lake(cut):
    shot = next(q for q in cut["shots"] if q["id"] == "F19")
    first = cut["start"] + shot["start"]
    assert (cut["version"], first, shot["length"], shot["lens"]) == (65, 49265, 96, 40)
    return {
        "version": 65,
        "source": cut["source"],
        "file": "xiasha65-F19-49265-4K.mp4",
        "start": first,
        "count": shot["length"],
        "fps": 24,
        "shots": [{**shot, "start": 0}],
    }


def verify(file, cut):
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                file,
            ]
        )
    )
    v, *audio = probe["streams"]
    width = 1920 if "wav" in cut else 3840
    assert (
        v["codec_name"],
        v["width"],
        v["height"],
        v["pix_fmt"],
        v["color_space"],
    ) == ("h264", width, width * 9 // 16, "yuv420p", "bt709")
    assert int(v["nb_read_frames"]) == cut["count"] and v["avg_frame_rate"] == "24/1"
    assert len(audio) == int("wav" in cut)
    for a in audio:
        assert (
            a["codec_name"] == "aac"
            and a["channels"] == 2
            and a["sample_rate"] == "48000"
        )
    for stream in probe["streams"]:
        assert (
            float(stream["start_time"]) == 0
            and abs(float(stream["duration"]) - cut["count"] / 24) < 0.002
        )
    pts = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "csv=p=0",
            file,
        ],
        text=True,
    )
    times = sorted(map(float, pts.splitlines()))
    assert len(times) == cut["count"] and all(
        abs(t - i / 24) < 0.00001 for i, t in enumerate(times)
    )


def encode(cut, out):
    source = ROOT / cut["source"]
    start, count = cut["start"], cut["count"]
    ordered = [source / f"{i:05}.png" for i in range(start, start + count)]
    assert all(p.is_file() for p in ordered)
    film = "wav" in cut
    f = out / cut["file"]
    side = f.with_suffix(".json")
    if f.exists() or side.exists():
        saved = load(side)
        assert saved["cut"] == cut and saved["sha256"] == sha(f), (
            "Choose an empty review folder."
        )
        verify(f, cut)
        return
    print("Checking PNGs", cut["version"], len(ordered), flush=True)
    hashes = {p.stem: sha(p) for p in ordered}
    if cut["version"] == 65:
        original = load(source / "frames.json")
        assert all(original[k] == h for k, h in hashes.items())
    size = "1920:1080" if film else "iw:ih"
    # Match the colour primaries and transfer curve of the Blender PNGs. No titles or fades.
    with TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp) / f.name
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-stats_period",
            "10",
            "-stats",
            "-xerror",
            "-threads",
            "3",
            "-framerate",
            "24",
            "-start_number",
            str(start),
            "-i",
            cut["source"] + "/%05d.png",
            *(["-i", cut["wav"]] if film else []),
            "-map",
            "0:v:0",
            *(["-map", "1:a:0"] if film else ["-an"]),
            "-filter_threads",
            "3",
            "-vf",
            f"scale={size}:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "5",
            "-preset",
            "fast",
            "-crf",
            "16" if film else "12",
            "-g",
            "24",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-colorspace",
            "bt709",
            *(["-c:a", "aac", "-b:a", "256k", "-ar", "48000"] if film else []),
            "-movflags",
            "+faststart",
            "-metadata",
            f"title=HDU Through the Lens · {cut['version']} · 无字幕运镜对照",
            "-metadata",
            f"comment={CREDITS}",
            "-t",
            str(count / 24),
        ]
        subprocess.run([*cmd, stage], check=True, cwd=ROOT)
        verify(stage, cut)
        data = {"cut": cut, "frames": hashes, "sha256": sha(stage), "command": cmd}
        stage.rename(f)
        side.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print("Verified", f, data["sha256"], flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "output/compare-65-68")
    ap.add_argument("--encode-only", action="store_true")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    cuts = [read_cut(*s) for s in SOURCES]
    ref = lake(cuts[0])
    for cut in [ref, *cuts]:
        encode(cut, out)
    if args.encode_only:
        return
    payload = json.dumps({"cuts": cuts, "pairs": PAIRS}, ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    html = (ROOT / "docs/compare_moves.html").read_text(encoding="utf-8")
    original = ROOT / ref["source"] / f"{ref['start']}.png"
    assert html.count("__HDU_DATA__") == html.count("__HDU_STILL__") == 1
    html = html.replace("__HDU_STILL__", escape(quote(os.path.relpath(original, out))))
    (out / "index.html").write_text(
        html.replace("__HDU_DATA__", payload), encoding="utf-8"
    )
    (out / "CREDITS.txt").write_text(
        CREDITS + "\n" + (ROOT / "LICENSES.md").read_text(encoding="utf-8")
    )
    print(out / "index.html")


if __name__ == "__main__":
    main()
