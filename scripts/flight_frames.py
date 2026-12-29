"""Optional local-only video inventory, reading image frames and no data or subtitle tracks.
Use on authorised material. No network, automatic export, trajectory or personal information.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

CACHE = Path("references/survey")
D = CACHE / "motion"
# Stable identifiers for clips the owner can freely rename. Use embedded capture timestamps
# rather than the name of a recording. Filenames, content digests and frames stay local.
IDs = {
    "2024-10-27T09:24:10.000000Z": "0025",
    "2024-10-27T09:25:31.000000Z": "0026",
    "2024-10-27T09:27:31.000000Z": "0028",
    "2024-10-27T09:30:27.000000Z": "0029",
    "2024-10-29T08:08:26.000000Z": "0052",
    "2024-10-29T08:10:20.000000Z": "0053",
    "2024-10-29T08:11:19.000000Z": "0054",
    "2024-10-29T08:14:16.000000Z": "0056",
    "2024-10-29T08:16:09.000000Z": "0057",
    "2024-10-29T08:20:35.000000Z": "0059",
    "2024-10-29T08:24:17.000000Z": "0060",
    "2024-10-29T08:32:41.000000Z": "0064",
    "2024-10-29T08:38:49.000000Z": "0066",
    "2024-10-29T08:39:23.000000Z": "0067",
    "2024-10-29T08:40:24.000000Z": "0069",
    "2024-10-29T08:40:43.000000Z": "0070",
    "2024-10-29T08:59:32.000000Z": "0073",
    "2024-10-29T09:00:17.000000Z": "0074",
    "2024-10-29T09:04:35.000000Z": "0077",
    "2024-11-03T07:21:14.000000Z": "0134",
    "2024-11-03T07:43:01.000000Z": "0140",
    "2024-11-17T07:07:32.000000Z": "0197",
    "2024-11-17T07:10:27.000000Z": "0198",
    "2024-11-17T07:18:00.000000Z": "0203",
    "2024-11-17T07:27:27.000000Z": "0207",
    "2024-11-17T07:42:05.000000Z": "0213",
    "2024-11-17T07:46:26.000000Z": "0214",
}
# Intervals in seconds, with tighter spacing on orbits and turns.
PLAN = {
    "0203": 2.42,
    "0197": 2.36,
    "0025": 1.81,
    "0026": 2.1,
    "0028": 2.03,
    "0053": 2.86,
    "0054": 2.78,
    "0059": 2.38,
    "0052": 2.09,
    "0056": 3.02,
    "0057": 2.94,
    "0064": 2.07,
    "0066": 1.96,
    "0067": 2.32,
    "0069": 2.3,
    "0070": 2.24,
    "0207": 2.22,
    "0198": 3.8,
    "0214": 1.81,
    "0074": 4.7,
    "0077": 2.14,
    "0073": 2.1,
    "0060": 2.06,
    "0213": 3.08,
    "0029": 1.19,
    "0134": 2.61,
    "0140": 2.12,
}


def information(f):
    val = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,r_frame_rate,duration,nb_frames:format_tags=creation_time",
                "-of",
                "json",
                f,
            ]
        )
    )
    rec = val["streams"][0]
    date = val["format"].get("tags", {}).get("creation_time")
    return dict(source=f.name, **rec, date=date, size=f.stat().st_size)


def locate(folder, hashes):
    old = CACHE / "index.json"
    data = json.loads(old.read_text()) if old.exists() else {}
    entries = {}
    listing = {}
    for f in sorted(folder.rglob("*")):
        if f.suffix.lower() not in {".mp4", ".mov"} or not f.is_file():
            continue
        try:
            rec = information(f)
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue
        key = IDs.get(rec["date"])
        if not key:
            continue
        if key in entries:
            raise ValueError("Ambiguous capture date")
        prior = data.get(key, {})
        if hashes or "sha256" not in prior:
            with f.open("rb") as g:
                sha = hashlib.file_digest(g, "sha256").hexdigest()
            if "sha256" in prior and prior["sha256"] != sha:
                raise ValueError(f"Source for {key} has changed. Review before using cached frames.")
        else:
            assert prior["size"] == rec["size"]
            sha = prior["sha256"]
        listing[key] = {**rec, "sha256": sha}
        entries[key] = f
    if listing:
        old.write_text(json.dumps(listing, indent=2, ensure_ascii=False) + "\n")
    return entries, listing


def frame(f, t, path, width, kernel="lanczos", rect=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists():
        return
    tmp = path.with_suffix(".new.jpg")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-threads",
            "3",
            "-ss",
            f"{t:.6f}",
            "-i",
            f,
            "-map",
            "0:v:0",
            "-frames:v",
            "1",
            "-filter_threads",
            "2",
            "-q:v",
            "2",
            "-vf",
            f"scale={width}:-2:flags={kernel}"
            if rect is None
            else f"crop={rect[2]}:{rect[3]}:{rect[0]}:{rect[1]}",
            "-map_metadata",
            "-1",
            "-y",
            tmp,
        ],
        check=True,
    )
    assert tmp.stat().st_size > 5000
    tmp.replace(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--verify", action="store_true")
    p.add_argument("--motion", action="store_true")
    p.add_argument("--stills", action="store_true")
    p.add_argument("--study", action="store_true")
    p.add_argument("--take", nargs="+")
    args = p.parse_args()
    CACHE.mkdir(exist_ok=True, parents=True)
    entries, listing = locate(args.folder, args.verify)
    print(
        "Read",
        len(entries),
        "local sources. Missing",
        sorted(set(IDs.values()) - set(entries)),
        flush=True,
    )
    if args.stills:
        for k, f in entries.items():
            if args.take and k not in args.take:
                continue
            for part in (0.035, 0.35, 0.66, 0.966):
                t = round(float(listing[k]["duration"]) * part, 1)
                frame(f, t, CACHE / "frames" / f"{k}-{t:.1f}.jpg", 1600, "bicubic")
    if args.study and "0203" in entries:
        frame(entries["0203"], 3.5, CACHE / "study" / "0203-3.5.jpg", 3840)
        from upper_fit import KEY, RECT
        from wenyi_fit import CROPS

        frame(
            entries["0203"],
            (14 - 0.25) * 1001 / 30000,
            CACHE / "study" / (KEY + "-detail.jpg"),
            RECT[2],
            rect=RECT,
        )
        for key, rect in CROPS.items():
            t = (int(key.split("_")[1]) - 0.25) * 1001 / 30000
            frame(entries["0203"], t, CACHE / "study" / (key + "-detail.jpg"), rect[2], rect=rect)
        extra = {
            "0203_0014-clinic": (2848, 1020, 992, 558),
            "0207_0014-rack": (2760, 912, 960, 540),
            "0203_0159-garage": (0, 1096, 640, 360),
            "0203_0449-hall": (0, 848, 1152, 648),
            "0203_0014-east": (2880, 688, 960, 540),
            "0203_0376-west": (0, 580, 1024, 576),
        }
        for key, rect in extra.items():
            t = (int(key.split("_")[1][:4]) - 0.25) * 1001 / 30000
            if key[:4] in entries:
                frame(entries[key[:4]], t, CACHE / "study" / (key + "-detail.jpg"), rect[2], rect=rect)
    if not args.motion:
        return
    for k, step in PLAN.items():
        if k not in entries or (args.take and k not in args.take):
            continue
        rec = listing[k]
        length = float(rec["duration"])
        assert rec["width"] * 9 == rec["height"] * 16 and rec["r_frame_rate"] == "30000/1001"
        n = round(length / step) + 1
        print("Frames", k, n, flush=True)
        for i in range(n):
            t = 0.48 + (length - 1.1) * i / (n - 1)
            number = int(t * 30000 / 1001)
            target = D / f"{k}_{number:04d}.jpg"
            if not entries[k].exists():
                candidates = [
                    f for f in args.folder.rglob("*") if f.is_file() and f.stat().st_size == rec["size"]
                ]
                if not candidates:
                    print("Skipped missing clip", k, flush=True)
                    break
                with candidates[0].open("rb") as fp:
                    assert hashlib.file_digest(fp, "sha256").hexdigest() == rec["sha256"]
                entries[k] = candidates[0]
                rec["source"] = entries[k].name
            frame(entries[k], (number - 0.25) * 1001 / 30000, target, 1600)
    print("FINISHED", len(list(D.glob("????_????.jpg"))), flush=True)


if __name__ == "__main__":
    main()
