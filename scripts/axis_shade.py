"""Optional second print of the 76 cut. Only D08 and D15 change.

Grade from verified PNGs, never a decode of the release. Keep the other 19
closed-GOP shots, AAC packets, labels and time base. Refuse incompatible
codec parameters. The player can switch between prints at the same frame.
"""

import argparse
import itertools
import json
import subprocess
import tempfile
from pathlib import Path

import axis_edit
import conform_sky as film
import film_tones
import numpy as np
from produce_sky import digest, save
from sky_credits import credit_text

D = Path("data/metadata")
FEATURE = D / "film-xiasha76-1920.json"
ORIGINAL = Path("output/xiasha76-sky/HDU Through the Lens - xiasha76 - 1920.mp4")
VIDEO = Path("output/xiasha76-axis/under-canopy.mp4")
REPORT = D / "xiasha76-shade.json"
FRAMES = Path("renders/xiasha76-post-1920")
FIRST = film.FIRST
SHOTS = list(axis_edit.edit())
GAINS = {8: 1.18, 15: 0.51}
FF = ["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-n", "-xerror"]
# Match the feature RGB-to-video transform and carry the matrix and range tags.
CONVERT = (
    "scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:"
    "in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p"
)
MARK = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"


def plan():
    cuts = [FIRST]
    for n in GAINS:
        shot = SHOTS[n - 1]
        cuts.extend([shot["first"], shot["last"] + 1])
    cuts.append(film.LAST + 1)
    assert cuts == [56001, 56721, 56817, 57417, 57513, 58305]
    return [(a, b - a) for a, b in itertools.pairwise(cuts)]


def table(n):
    """Nearest integer. The cubic taper and its derivative vanish at Y=55."""
    v = np.arange(256, dtype="f8")
    t = np.clip((v - 16) / 39, 0, 1)
    return np.floor(v + GAINS[n] * 39 * t * (1 - t) ** 3 + 0.5).astype("u1")


def lut(n):
    return (
        "lutyuv=y='if(between(val,17,54),val+"
        f"{GAINS[n]}*(val-16)*pow((55-val)/39,3)+0.5,val)':u=val:v=val"
    )


def feature():
    r = json.loads(FEATURE.read_bytes())
    assert r["video"] == str(ORIGINAL) and r["revision"] == "xiasha76"
    assert r["sha256"] == digest(ORIGINAL) and not ORIGINAL.is_symlink()
    assert r["decoded"] == r["pts_checked"] == film.TOTAL and r["no_graphics"]
    assert r["width"] == 1920 and r["post_source"] == str(FRAMES)
    assert r["score_sha256"] == digest(film.MASTER)
    assert (VIDEO.parent / "CREDITS.txt").read_text() == credit_text()
    return r


def inputs(r):
    for n in GAINS:
        shot = SHOTS[n - 1]
        a, b = shot["first"], shot["last"]
        p = FRAMES / f"{a}-{b}.json"
        proof = r["post"][n - 1]
        assert digest(p) == proof["receipt_sha256"] and proof["name"] == shot["name"]
        for i, row in zip(
            range(a, b + 1), json.loads(p.read_bytes())["frames"], strict=True
        ):
            f = FRAMES / f"{i}.png"
            assert (
                row["frame"] == i and not f.is_symlink() and digest(f) == row["sha256"]
            )


def avcc(path, count):
    s = film.ffprobe(
        path,
        "-select_streams",
        "v:0",
        "-show_data_hash",
        "sha256",
        "-show_entries",
        "stream=extradata_hash,start_pts,time_base,nb_frames,duration_ts",
    )["streams"][0]
    assert s["start_pts"] == 0 and s["time_base"] == "1/24000"
    assert int(s["nb_frames"]) == count and int(s["duration_ts"]) == count * 1000
    return s["extradata_hash"]


def assemble(tmp, target, movie=ORIGINAL, frames=FRAMES):
    cuts = plan()
    header = avcc(movie, film.TOTAL)
    times = ",".join(str((start - FIRST) // film.FPS) for start, _ in cuts[1:])
    subprocess.run(
        FF
        + [
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-an",
            "-c:v",
            "copy",
            "-f",
            "segment",
            "-segment_times",
            times,
            "-reset_timestamps",
            "1",
            "-segment_format_options",
            "video_track_timescale=24000",
            "-avoid_negative_ts",
            "disabled",
            str(tmp / "seg%d.mp4"),
        ],
        check=True,
    )
    parts = [tmp / f"seg{i}.mp4" for i in range(len(cuts))]
    assert set(tmp.glob("seg*.mp4")) == set(parts)
    for path, (_, count) in zip(parts, cuts, strict=True):
        assert avcc(path, count) == header
    for part, n in zip((1, 3), GAINS, strict=True):
        start, size = cuts[part]
        replacement = tmp / f"lift{n}.mp4"
        subprocess.run(
            FF
            + [
                "-threads",
                "1",
                "-filter_threads",
                "1",
                "-framerate",
                "24",
                "-start_number",
                str(start),
                "-i",
                str(frames / "%05d.png"),
                "-map",
                "0:v:0",
                "-an",
                "-vf",
                ",".join((CONVERT, lut(n), MARK)),
                "-fps_mode",
                "passthrough",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "14",
                "-threads",
                "2",
                "-g",
                "48",
                "-force_key_frames",
                "0",
                "-color_range",
                "tv",
                "-color_primaries",
                "bt709",
                "-colorspace",
                "bt709",
                "-color_trc",
                "bt709",
                "-video_track_timescale",
                "24000",
                "-frames:v",
                str(size),
                str(replacement),
            ],
            check=True,
        )
        if avcc(replacement, size) != header:
            raise ValueError(
                "AVC headers differ. Use the original FFmpeg and x264 build."
            )
        parts[part] = replacement
    playlist = tmp / "edits.ffconcat"
    playlist.write_text(
        "ffconcat version 1.0\n" + "".join(f"file {p.name}\n" for p in parts)
    )
    subprocess.run(
        FF
        + [
            "-f",
            "concat",
            "-auto_convert",
            "0",
            "-i",
            str(playlist),
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "1",
            "-map_chapters",
            "-1",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "24000",
            str(target),
        ],
        check=True,
    )


def packets(path, kind):
    payload = film.ffprobe(
        path,
        "-select_streams",
        kind,
        "-show_packets",
        "-show_data_hash",
        "sha256",
        "-show_entries",
        "packet=pts,dts,duration,data_hash,flags",
    )
    return sorted(payload["packets"], key=lambda p: int(p["pts"]))


def equality(old, new):
    assert len(old) == len(new) == film.TOTAL
    changed = set()
    for idx, (a, b) in enumerate(zip(old, new, strict=True)):
        assert a["pts"] == b["pts"] == idx * 1000
        assert a["duration"] == b["duration"] == 1000
        if a["data_hash"] != b["data_hash"]:
            changed.add(idx + FIRST)
        else:
            assert a == b
    wanted = {f for start, count in plan()[1::2] for f in range(start, start + count)}
    if changed != wanted:
        raise ValueError(
            ("Unexpected replacement frames", sorted(wanted ^ changed)[:10])
        )
    return len(changed)


def compare_packets(movie, target):
    assert avcc(movie, film.TOTAL) == avcc(target, film.TOTAL)
    sound = packets(movie, "a")
    assert sound and sound == packets(target, "a")
    # Priming matters even when all raw AAC data hashes are the same.
    assert sound[0]["pts"] == -1024 and any(
        s.get("skip_samples") == 1024 for s in sound[0].get("side_data_list", [])
    )
    count = equality(packets(movie, "v"), packets(target, "v"))
    return {
        "unchanged_audio": len(sound),
        "unchanged_video": film.TOTAL - count,
        "graded": count,
    }


def compare_light(movie, target):
    """Check the decoded image across every cut, including state after each edit."""
    shape = (1920, 1080)
    base = film_tones.planes(movie, shape, FIRST, film.TOTAL)
    alt = film_tones.planes(target, shape, FIRST, film.TOTAL)
    intervals = {
        f: n
        for n in GAINS
        for f in range(SHOTS[n - 1]["first"], SHOTS[n - 1]["last"] + 1)
    }
    samples = {n: [] for n in GAINS}
    for (f, left), (g, right) in zip(base, alt, strict=True):
        assert f == g
        if f not in intervals:
            if left != right:
                raise ValueError(("Unexpected luma change", f))
            continue
        n = intervals[f]
        a = np.frombuffer(left, "u1")
        b = np.frombuffer(right, "u1")
        diff = b.astype("i2") - a
        low = (a >= 18) & (a <= 29)
        day = a >= 65
        assert day.any()
        samples[n].append(
            (
                f,
                100 * (a < 22).mean(),
                100 * (b < 22).mean(),
                abs(diff[day]).mean(),
                diff[day].mean(),
                int(low.sum()),
                int(diff[low].sum()),
                diff.mean(),
            )
        )
    result = {}
    for n, data in samples.items():
        t = np.array(data)
        assert len(t) == 96 and t[:, 5].sum() > 0
        worst = t[t[:, 1].argmax()]
        # Difference of the two exposure traces isolates the component
        # added by grading and compression even during a fast occlusion.
        excursions = np.abs(np.diff(t[:, 7], n=2)) * 0.5
        maximum = int(excursions.argmax())
        stats = {
            "gain": GAINS[n],
            "peak_codes": int((table(n).astype("i2") - np.arange(256)).max()),
            "old_darkest": int(worst[0]),
            "old_darkest_below6_pct": worst[1:3].round(5).tolist(),
            "median_below6_pct": np.median(t[:, 1:3], axis=0).round(5).tolist(),
            "deep_mean_gain": round(float(t[:, 6].sum() / t[:, 5].sum()), 5),
            "bright_mae": round(float(t[:, 3].mean()), 5),
            "bright_max_frame_bias": round(float(abs(t[:, 4]).max()), 5),
            "max_added_pulse": round(float(excursions[maximum]), 5),
            "max_added_pulse_frame": int(t[maximum + 1, 0]),
            "mean_frame_gain": round(float(t[:, 7].mean()), 5),
        }
        print(n, stats, flush=True)
        assert stats["deep_mean_gain"] > 0 and stats["bright_max_frame_bias"] < 1
        assert worst[2] < worst[1]
        result[str(n)] = stats
    return result


def inspect():
    base = feature()
    d = json.loads(REPORT.read_bytes())
    assert not VIDEO.is_symlink() and digest(VIDEO) == d["sha256"]
    assert d["video"] == str(VIDEO) and d["original_sha256"] == base["sha256"]
    assert d["scene_sha256"] == base["scene_sha256"] and d["recipe"] == digest(__file__)
    assert d["no_graphics"] and d["audio"] == base["audio"]
    for k in (
        "width",
        "height",
        "fps",
        "duration_s",
        "revision",
        "score_sha256",
        "credits_sha256",
    ):
        assert d[k] == base[k]
    assert d["decoded"] == d["pts_checked"] == film.TOTAL and d["keyed_cuts"] == 21
    assert d["packets"]["unchanged_video"] == 2112 and d["packets"]["graded"] == 192
    assert d["packets"]["unchanged_audio"] == 4501
    for n, (old, graded) in enumerate(zip(base["cuts"], d["cuts"], strict=True), 1):
        assert old["name"] == graded["name"] and old["frames"] == graded["frames"]
        if n not in GAINS:
            assert old == graded
    assert d["audio"]["pcm_samples"] == 4608000
    assert all(d["levels"][str(n)]["gain"] == gain for n, gain in GAINS.items())
    return d


def run(mode):
    if mode == "check":
        print("VERIFIED", VIDEO, inspect()["sha256"])
        return
    base = feature()
    inputs(base)
    if mode == "write" and (VIDEO.exists() or REPORT.exists()):
        raise FileExistsError(VIDEO)
    with tempfile.TemporaryDirectory(prefix=".shade-", dir=VIDEO.parent) as job:
        tmp = Path(job)
        target = VIDEO if mode == "verify" else tmp / VIDEO.name
        if mode == "write":
            assemble(tmp, target)
        different = compare_packets(ORIGINAL, target)
        print("PACKETS", different, flush=True)
        levels = compare_light(ORIGINAL, target)
        prior = film.SHOTS
        try:
            film.SHOTS = SHOTS
            report = film.check_video(target, 1920, FRAMES)
        finally:
            film.SHOTS = prior
        report.update(
            video=str(VIDEO),
            sha256=digest(target),
            scene_sha256=base["scene_sha256"],
            score_sha256=base["score_sha256"],
            credits_sha256=base["credits_sha256"],
            original_sha256=base["sha256"],
            recipe=digest(__file__),
            packets=different,
            levels=levels,
            revision="xiasha76",
            no_graphics=True,
            method=(
                "Fixed Y curve on original post PNGs at D08, D15 only. Other decoded Y planes and compressed packets identical. "
                "Percent <6 on expanded Y (code <22), deep gain on 18..29, bright errors on >=65 in limited Y codes. Old, new. "
                "Added pulse is the largest absolute deviation of the frame mean gain from its two neighbours' mean within a shot, limited Y codes."
            ),
        )
        if mode == "write":
            target.rename(VIDEO)
            save(REPORT, report)
        assert report == inspect()
        print("VERIFIED", VIDEO, report["sha256"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("write", "verify", "check"))
    run(cli.parse_args().operation)
