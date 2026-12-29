"""Compare two distinct, checked renders of D15. No edits to the full feature.

Use vine_take.sh to obtain a bounded native sequence. Both halves of the small
review ride in the same encoded frame so a seek can never show two times.
The full-resolution view comes exclusively from the version 73 master.
"""

import argparse
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import film_tones
import numpy as np
from campus_edit import FIRST, FPS, edit
from check_rehearsal import music
from conform_sky import MASTER, ffprobe
from PIL import Image
from produce_sky import ROOT, digest, load_records, save
from sky_credits import credit_text

BEFORE = "xiasha72"
AFTER = "xiasha73"
VIEW = 14
SHOT = list(edit())[VIEW]
A, B = SHOT["first"], SHOT["last"]
CLIP = range(A, B + 1)
N = len(CLIP)
START = (A - FIRST) // FPS
assert (SHOT["name"], A, B, START, N, FPS) == ("D15 Arbor", 57417, 57512, 59, 96, 24)
RAW = Path(f"scratch/{AFTER}-arbor-3840-s96-host")
POST = Path(f"renders/{AFTER}-arbor-post-3840")
STUDY = Path(f"scratch/{AFTER}-arbor-study")
OUT = Path(f"output/{AFTER}-arbor")
META = Path("data/metadata")
PROOF = META / (AFTER + "-arbor-film.json")
RECEIPT = f"{A}-{B}.json"
SINGLE = f"HDU Through the Lens - {AFTER} - D15 - 3840.mp4"
PAIR = "D15-72-73.mp4"
FILES = [SINGLE, PAIR]
BASE = "HDU Through the Lens · 文一苑 · 藤廊寄梦"
TITLES = {SINGLE: BASE + " · 73", PAIR: BASE + " · 72 / 73"}
SIZE = (3840, 2160)
PROXY = (640, 360)


def credits():
    return (
        credit_text().rstrip()
        + "\n\nD15 · 00:59–01:03, 4 s excerpt of the edited programme. "
        "Same mix and camera timing.\n"
        "新版和双画面对照均截取《逐光》配乐的第 59 至 63 秒。双画面左侧为 72 版，右侧为 73 版。\n"
    )


def read(path):
    return json.loads(path.read_text())


def require_hash(file, expected):
    p = Path(file)
    assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT)
    assert digest(p) == expected, p


def check_track():
    """Use saved audits, including actual interpolation, separately for each master."""
    mix = digest(MASTER)
    records = {}
    ordered = []
    traces = []
    for version in (BEFORE, AFTER):
        master = read(META / f"{version}-flight.json")
        study = read(META / f"{version}-explore-flight.json")
        curves = read(META / f"{version}-positions.json")
        for data, name in ((master, version), (study, version + "-explore")):
            assert (
                data["revision"] == name and not data["issues"] and data["fps"] == FPS
            )
            require_hash(f"scenes/{name}.blend", data["scene_sha256"])
        assert study["scene_sha256"] == curves["scene_sha256"]
        assert study["audio"]["sha256"] == mix and curves["checked"] == 47573
        assert master["shots"] == study["shots"]
        assert master["swatches"] == study["swatches"]
        shot = dict(master["shots"][VIEW])
        assert (shot["name"], shot["first"], shot["last"], shot["weather"]) == (
            SHOT["name"],
            A,
            B,
            "dapple",
        )
        trace = [row for row in curves["flight"] if row[0] in CLIP]
        assert [row[0] for row in trace] == list(CLIP)
        records[version] = {
            "master": master["scene_sha256"],
            "explore": study["scene_sha256"],
            "minimum_actor_xy": shot.pop("minimum_actor_xy"),
        }
        ordered.append(shot)
        traces.append(trace)
    assert ordered[0] == ordered[1] and traces[0] == traces[1]
    assert records[BEFORE]["master"] != records[AFTER]["master"]
    return {
        "scenes": records,
        "camera": ordered[0],
        "identical_poses": len(traces[0]),
        "mix_sha256": mix,
        "offset_s": START,
    }


def post_inputs(folder, receipt, raw=None):
    """Check every picture, including the two unchanged endpoints."""
    spec = receipt["input"]
    assert (spec["range"], spec["shot"]) == ([A, B], SHOT["name"])
    assert spec["code"] == [
        digest(f"scripts/{k}.py") for k in ("stabilize_light", "temporal")
    ]
    assert spec["strength"] == 0.59 and spec["flow_width"] == 1280
    photos = set()
    for j, before, row in zip(CLIP, spec["source"], receipt["frames"], strict=True):
        assert j == row["frame"]
        if raw is not None:
            assert raw[str(j)]["sha256"] == before and raw[str(j)]["samples"] == 96
        if j in (A, B):
            assert before == row["sha256"]
        else:
            assert row["max_change"] <= 7
        require_hash(folder / f"{j}.png", row["sha256"])
        photos.add(row["sha256"])
    assert len(photos) == N
    return photos


def sources(track):
    older = read(META / f"film-{BEFORE}-3840.json")
    assert older["scene_sha256"] == track["scenes"][BEFORE]["master"]
    assert older["score_sha256"] == track["mix_sha256"]
    prior = Path(older["post_source"])
    require_hash(prior / RECEIPT, older["post"][VIEW]["receipt_sha256"])
    spec = read(RAW / "source.json")
    assert (
        spec["revision"] == AFTER and spec["sha256"] == track["scenes"][AFTER]["master"]
    )
    assert spec["ranges"] == [[A, B]] and spec["shots"][VIEW]["samples"] == 96
    assert (spec["width"], spec["height"], spec["fps"], spec["shutter"]) == (
        3840,
        2160,
        FPS,
        0.44,
    )
    assert spec["seed"] == 70070 and spec["sampling"] == "BLUE_NOISE"
    assert spec["compositor"] == "CPU FULL" and spec["backend"] == "OPTIX"
    assert spec["denoise_device"] == "GPU" and spec["oidn_budget"]["maxMemoryMB"] == 300
    for name, sha in spec["scripts"].items():
        require_hash(f"scripts/{name}.py", sha)
    frames = load_records(RAW, spec, True)
    assert set(frames) == {str(j) for j in CLIP}
    old = post_inputs(prior, read(prior / RECEIPT))
    new = post_inputs(POST, read(POST / RECEIPT), frames)
    assert not old.intersection(new)
    evidence = {
        "source.json": RAW / "source.json",
        "frames.json": RAW / "frames.json",
        "72-post.json": prior / RECEIPT,
        "73-post.json": POST / RECEIPT,
    }
    summary = {}
    for method, script in (("matched", "compare_light"), ("detail", "verify_detail")):
        path = STUDY / method / RECEIPT
        row = read(path)
        key = row["inputs"]
        assert key["receipt_sha256"] == digest(POST / RECEIPT)
        assert key["script_sha256"] == digest(f"scripts/{script}.py")
        assert [r["frame"] for r in row["rows"]] == list(CLIP)[1:-1]
        summary[method] = row["summary"]
        evidence[method + ".json"] = path
    return prior, summary, evidence


def encode(folders, target):
    """Read two lossless sources for the split view. Do only one RGB conversion."""
    pair = len(folders) == 2
    assert len(folders) in (1, 2) and target.name == FILES[int(pair)]
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-n",
        "-v",
        "error",
        "-xerror",
        "-filter_complex_threads",
        "3",
    ]
    filters = []
    for i, folder in enumerate(folders):
        cmd += [
            "-threads",
            "2",
            "-framerate",
            str(FPS),
            "-start_number",
            str(A),
            "-i",
            str(folder / "%05d.png"),
        ]
        ratio = 2 if pair else 1
        size = ":".join(str(dim // ratio) for dim in SIZE)
        filters.append(
            f"[{i}:v]scale={size}:flags=lanczos+accurate_rnd+full_chroma_int:"
            f"in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p[im{i}]"
        )
    compose = "[im0][im1]hstack=inputs=2:shortest=1," if pair else "[im0]"
    filters.append(
        compose
        + "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[movie]"
    )
    cmd += [
        "-ss",
        str(START),
        "-i",
        str(MASTER),
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[movie]",
        "-map",
        f"{len(folders)}:a",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-fps_mode",
        "passthrough",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "13",
        "-threads",
        "6",
        "-g",
        "24",
        "-color_range",
        "tv",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        "-metadata",
        f"title={TITLES[target.name]}",
        "-metadata",
        "artist=HDU Through the Lens",
        "-metadata",
        "comment=" + credits().strip(),
        "-movflags",
        "+faststart",
        "-video_track_timescale",
        "24000",
        "-t",
        f"{N / FPS:.9f}",
        str(target),
    ]
    subprocess.run(cmd, check=True)


def video_info(file):
    facts = ffprobe(file, "-show_streams", "-show_format")
    v, a = facts["streams"]
    pair = file.name == PAIR
    tags = facts["format"]["tags"]
    assert (
        tags["comment"].strip() == credits().strip()
        and tags["title"] == TITLES[file.name]
    )
    assert (v["codec_name"], v["pix_fmt"], v["width"], v["height"]) == (
        "h264",
        "yuv420p",
        SIZE[0],
        SIZE[1] // 2 if pair else SIZE[1],
    )
    assert all(
        v[k] == "bt709" for k in ("color_space", "color_primaries", "color_transfer")
    )
    assert (
        v["color_range"] == "tv"
        and Fraction(v["avg_frame_rate"]) == Fraction(v["r_frame_rate"]) == FPS
    )
    assert (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2)
    for stream in (v, a):
        assert int(stream["start_pts"]) == 0
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) == Fraction(
            N, FPS
        )
    packets = ffprobe(
        file,
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "packet=pts,duration,flags",
    )["packets"]
    assert len(packets) == N
    unit = Fraction(v["time_base"])
    for i, pkt in enumerate(sorted(packets, key=lambda x: int(x["pts"]))):
        assert (
            int(pkt["pts"]) * unit * FPS == i and int(pkt["duration"]) * unit * FPS == 1
        )
        if not i:
            assert "K" in pkt["flags"]
    audio = music(file, A, B)
    assert audio["sample_count"] == 192000 and audio["min_zero_lag"] > 0.99
    return {
        "width": v["width"],
        "height": v["height"],
        "pts_checked": len(packets),
        "audio": audio,
    }


def readback(file, folders):
    """Independent decode and reduced-size comparison on each of the 96 frames."""
    record = video_info(file)
    w, h = PROXY
    n = len(folders)
    assert (n == 2) == (file.name == PAIR)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "4",
        "-i",
        str(file),
        "-map",
        "0:v:0",
        "-filter_threads",
        "2",
        "-vf",
        f"scale={w * n}:{h}:flags=area:in_color_matrix=bt709:in_range=limited:out_range=full,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-c:v",
        "rawvideo",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    diffs, scores, mismatched = [], [], []
    prev = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for j in CLIP:
            data = proc.stdout.read(h * w * 3 * n)
            assert len(data) == h * w * 3 * n
            image = np.frombuffer(data, dtype="u1").reshape(h, w * n, 3).astype("i2")
            if prev is not None:
                assert not np.array_equal(image, prev)
                diffs.append(float(np.abs(image - prev).mean()))
            prev = image
            comparisons = []
            for k, folder in enumerate(folders):
                path = folder / f"{j}.png"
                with Image.open(path) as png:
                    assert png.size == SIZE and png.mode == "RGB"
                    ref = np.asarray(
                        png.resize((w, h), Image.Resampling.BOX), dtype="i2"
                    )
                mae = float(np.abs(image[:, w * k : w * (k + 1)] - ref).mean())
                match = mae < 3.5
                if n == 2:
                    other = 1 - k
                    match = match and (
                        mae < np.abs(image[:, w * other : w * (other + 1)] - ref).mean()
                    )
                if not match:
                    mismatched.append((j, k, mae))
                comparisons.append(mae)
            scores.append(comparisons)
        assert not proc.stdout.read(1)
        assert proc.wait() == 0
    # Drain the decoder before reporting mismatches, including for the
    # regression test that deliberately exchanges the two source folders.
    assert not mismatched, (file, mismatched[:5])
    return {
        **record,
        "decoded": len(scores),
        "decoded_width_per_view": w,
        "mean_error": np.round(np.mean(scores, axis=0), 6).tolist(),
        "worst_error": np.round(np.max(scores, axis=0), 6).tolist(),
        "min_frame_change": round(min(diffs), 6),
        "sha256": digest(file),
    }


def check_published():
    """Validate a delivery that has no source PNGs. Never use a local cache here."""
    report = read(PROOF)
    assert report["track"] == check_track()
    assert report["no_graphics"] and report["fps"] == FPS and report["length"] == N
    assert set(report["files"]) == set(FILES)
    assert (OUT / "CREDITS.txt").read_text() == credits()
    for name, sha in report["evidence"].items():
        assert Path(name).name == name
        require_hash(OUT / "provenance" / name, sha)
    for name, desc in report["files"].items():
        file = OUT / name
        require_hash(file, desc["sha256"])
        assert desc["decoded"] == N
        current = video_info(file)
        assert all(value == desc[k] for k, value in current.items())
    signal = report["summary"]["signal"]
    assert signal == film_tones.summary(signal["sequence"], [SHOT])
    saved = read(META / f"{BEFORE}-signal.json")
    assert report["summary"]["prior"] == saved["levels"]["shots"][VIEW]
    return report


def publish(verify):
    track = check_track()
    prior, summary, evidence = sources(track)
    report = {
        "track": track,
        "length": N,
        "fps": FPS,
        "no_graphics": True,
        "summary": summary,
        "evidence": {k: digest(v) for k, v in evidence.items()},
        "files": {},
    }
    if verify:
        assert OUT.is_dir() and PROOF.is_file()
    else:
        assert not OUT.exists() and not PROOF.exists()
    with tempfile.TemporaryDirectory(dir="output", prefix="vine-") as tmp:
        dest = OUT if verify else Path(tmp) / OUT.name
        if not verify:
            path = dest / "provenance"
            path.mkdir(parents=True)
            for key, src in evidence.items():
                (path / key).write_bytes(src.read_bytes())
            (dest / "CREDITS.txt").write_text(credits())
        for name, inputs in ((SINGLE, [POST]), (PAIR, [prior, POST])):
            print("CHECK" if verify else "ENCODE", name, flush=True)
            if not verify:
                encode(inputs, dest / name)
            row = readback(dest / name, inputs)
            print(name, row, flush=True)
            report["files"][name] = row
        saved = read(META / f"{BEFORE}-signal.json")
        report["summary"]["prior"] = saved["levels"]["shots"][VIEW]
        report["summary"]["signal"] = film_tones.summary(
            [
                film_tones.inspect(y, SIZE, j)
                for j, y in film_tones.planes(dest / SINGLE, SIZE, A, N)
            ],
            [SHOT],
        )
        if verify:
            assert report == read(PROOF)
        else:
            dest.rename(OUT)
            save(PROOF, report)
    assert check_published() == report
    print("CHECKED D15", digest(PROOF), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-track", action="store_true")
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--published", action="store_true")
    opts = parser.parse_args()
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run from the project root with assertions enabled")
    if opts.check_track:
        print("D15 CHECKED", check_track()["identical_poses"])
    elif opts.published:
        print("PUBLISHED", check_published()["length"])
    else:
        publish(opts.verify)


if __name__ == "__main__":
    main()
