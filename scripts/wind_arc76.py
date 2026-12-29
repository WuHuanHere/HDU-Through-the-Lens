"""Original-resolution 46–82 second passage of Wind at Xiasha.

Seven continuous shots. Only exact whole shots may pass through as compressed
packets. Two shortened shots are cut from their full RGB post sequences and
encoded once. A third shot uses the new W16 camera from the Wind model.
Use the original uncompressed Wind mix for one continuous sample trim.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import axis_shade
import conform_sky as film
import numpy as np
import span_join76 as join
import wind_uhd76 as native
from produce_sky import ROOT, digest, save
from wind_edit76 import FILM, FPS, MIX, SCENE, SHA, TITLE, cues, timeline
from wind_foley76 import CREDITS, credit_text
from wind_reel76 import FF, STATS
from wind_sources76 import EDIT, META, doc

TAGS = timeline()[11:18]
START = TAGS[0].start
END = TAGS[-1].stop
COUNT = END - START
POST = (14, 15, 16, 17)
SIZE = (3840, 2160)
WORK = Path("scratch/xiasha76-wind-arc")
VIDEO = FILM.with_name("风起下沙-门楣到月雅湖-4K.mp4")
RECORD = META / "xiasha76-wind-arc.json"
MOTION = META / "xiasha76-wind-arc-motion.json"
NAME = TITLE + " · 门楣到月雅湖"
FADE = (1440, 4800)


def layout():
    assert (START, END, COUNT) == (46 * FPS, 82 * FPS, 864)
    assert len(TAGS) == 7 and sum(t.size for t in TAGS) == COUNT
    rows = []
    for t in TAGS:
        if t.number == 16:
            assert t.camera == "W16 Arena" and t.size == 102
            source = "new W16 native take"
        elif t.number in POST:
            assert t.first == t.origin["first"] and (
                t.last < t.origin["last"]
                if t.number in (14, 17)
                else t.last == t.origin["last"]
            )
            source = "original native RGB post sequence"
        else:
            assert t.first == t.origin["first"] and t.last == t.origin["last"]
            source = "whole native AVC shot"
        rows.append(
            {
                "camera": t.camera,
                "label": t.origin["section"],
                "source": source,
                "stage": [t.first, t.last],
                "edit": [t.start + 1, t.stop],
                "local": [t.start - START + 1, t.stop - START],
                "frames": t.size,
            }
        )
    assert rows[0]["local"][0] == 1 and rows[-1]["local"][1] == COUNT
    assert sum(r["frames"] for r in rows if r["source"].startswith("whole")) == 384
    return rows


def trim():
    assert 48000 // FPS == 2000
    return (
        f"atrim=start_sample={START * 2000}:end_sample={END * 2000},asetpts=PTS-STARTPTS,"
        f"afade=t=in:ss=0:ns={FADE[0]},afade=t=out:ss={COUNT * 2000 - FADE[1]}:ns={FADE[1]}"
    )


def path(n):
    assert n in POST
    return WORK / f"t{n}.mp4", WORK / f"t{n}.json"


def packet_signature(file, t):
    join.path_line(file)
    avc = axis_shade.avcc(file, t.size)
    packets = axis_shade.packets(file, "v:0")
    assert len(packets) == t.size
    return {
        "avc": avc,
        "payload": join.payload(packets, 0),
        "file_sha256": digest(file),
    }


def snapshot():
    d = doc(EDIT)
    release = doc(STATS)
    assert release["sha256"] == digest(FILM)
    assert d["scene_sha256"] == release["scene_sha256"] == digest(SCENE)
    assert d["base_sha256"] == SHA and release["edl_sha256"] == digest(EDIT)
    assert release["mix_sha256"] == digest(MIX)
    assert CREDITS.read_text() == credit_text()
    for t, shot in zip(TAGS, d["shots"][11:18], strict=True):
        assert shot["stage"] == [t.first, t.last] and shot["camera"] == t.camera
        assert shot["edit_1based"] == [t.start + 1, t.stop]
        assert shot["shadow_gain"] == (0.51 if t.number == 15 else None)
    return {
        "revision": "xiasha76-wind",
        "title": NAME,
        "fps": FPS,
        "size": list(SIZE),
        "frames": COUNT,
        "duration_s": COUNT / FPS,
        "no_graphics": True,
        "motion_blur": 0.44,
        "window_frames_0based_half_open": [START, END],
        "shots": layout(),
        "audio_samples_0based_half_open": [START * 2000, END * 2000],
        "edge_fade_samples": list(FADE),
        "scene_sha256": d["scene_sha256"],
        "edl_sha256": digest(EDIT),
        "wind_sha256": release["sha256"],
        "mix_sha256": digest(MIX),
        "credits_sha256": digest(CREDITS),
        "cues": {k: i - START + 1 for k, i in cues().items() if START <= i < END},
    }


def encode_rgb(folder, out, t):
    convert = axis_shade.CONVERT.replace("1920:1080", "3840:2160")
    assert "3840:2160" in convert and "1920" not in convert
    subprocess.run(
        FF
        + [
            "-filter_threads",
            "1",
            "-threads",
            "2",
            "-framerate",
            "24",
            "-start_number",
            str(t.first),
            "-i",
            str(folder / "%05d.png"),
            "-frames:v",
            str(t.size),
            "-map",
            "0:v:0",
            "-an",
            "-map_metadata",
            "-1",
            "-vf",
            convert + "," + axis_shade.MARK,
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "13",
            "-threads",
            "2",
            "-g",
            "48",
            "-color_range",
            "tv",
            "-color_primaries",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "24000",
            str(out),
        ],
        check=True,
    )


def bake(n):
    import cv2 as cv
    import stabilize_light
    from PIL import Image

    t = timeline()[n - 1]
    cv.setNumThreads(3)
    target, report = path(n)
    assert not target.exists() and not report.exists()
    if n == 16:
        source = native.folder(n)
        spec = native.recipe(n)
        rows = native.validate(n, spec, full=True, done=True)
        a, b = t.first, t.last
        assert spec["sha256"] == doc(EDIT)["scene_sha256"]
    elif n in (14, 17):
        import span_finish76

        source_movie, source_report, _ = span_finish76.retained(n)
        WORK.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix=f"clip{n}-") as d:
            tmp = Path(d) / target.name
            subprocess.run(
                FF
                + [
                    "-i",
                    str(source_movie),
                    "-frames:v",
                    str(t.size),
                    "-map",
                    "0:v:0",
                    "-an",
                    "-map_metadata",
                    "-1",
                    "-vf",
                    axis_shade.CONVERT.replace("1920:1080", "3840:2160")
                    + ","
                    + axis_shade.MARK,
                    "-fps_mode",
                    "passthrough",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "slow",
                    "-crf",
                    "13",
                    "-threads",
                    "2",
                    "-g",
                    "48",
                    "-color_range",
                    "tv",
                    "-color_primaries",
                    "bt709",
                    "-colorspace",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    str(tmp),
                ],
                check=True,
            )
            sig = packet_signature(tmp, t)
            proof = {
                "shot": t.camera,
                "source": str(source_movie),
                "source_sha256": digest(source_movie),
                "source_report_sha256": digest(source_report),
                "scene_sha256": SHA,
                "frames": t.size,
                "kept": [t.first, t.last],
                "signature": sig,
            }
            save(Path(d) / report.name, proof)
            os.link(tmp, target)
            os.link(Path(d) / report.name, report)
        print("ARC CLIP", t.camera, t.size, flush=True)
        return
    else:
        import native_excerpts
        import resolve_shot

        source, orig, refs = resolve_shot.sources(n)
        a, b = orig["first"], orig["last"]
        spec, rows = (doc(source / p) for p in ("source.json", "frames.json"))
        assert (
            spec["sha256"] == SHA
            and t.first == a
            and t.last <= b
            and orig["name"] == t.camera
        )
        assert native_excerpts.inspect(n)["frames_sha256"] == digest(
            source / "frames.json"
        )
        assert all(refs[i]["native"] == rows[str(i)]["sha256"] for i in range(a, b + 1))
    assert [spec["width"], spec["height"]] == list(SIZE)
    assert spec["fps"] == FPS and spec["shutter"] == 0.44
    assert all(v.get("samples", spec.get("samples")) == 72 for v in rows.values())
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve() == ROOT / WORK
    if shutil.disk_usage(WORK).free < 12 * 2**30 + (b - a + 1) * 32 * 2**20:
        raise OSError("Check temporary storage")
    with tempfile.TemporaryDirectory(dir=WORK, prefix=f"w{n}-") as d:
        dst = Path(d)
        post = dst / "post"
        receipt = stabilize_light.filter_shot(source, post, a, b, tag=t.camera)
        assert receipt["input"]["source"] == [
            rows[str(i)]["sha256"] for i in range(a, b + 1)
        ]
        frames = receipt["frames"][: t.size]
        assert [r["frame"] for r in frames] == list(range(t.first, t.last + 1))
        assert frames[0]["sha256"] == rows[str(t.first)]["sha256"]
        if n == 16:
            assert frames[-1]["sha256"] == rows[str(t.last)]["sha256"]
        for item in frames:
            image = post / (str(item["frame"]) + ".png")
            assert digest(image) == item["sha256"]
            with Image.open(image) as f:
                assert f.mode == "RGB" and f.size == SIZE
        tmp = dst / target.name
        encode_rgb(post, tmp, t)
        sig = packet_signature(tmp, t)
        # Compare each fresh encode to its exact graded 4K frames before cleanup.
        psnr = dst / "psnr.txt"
        filt = f"[0:v]{axis_shade.CONVERT.replace('1920:1080', '3840:2160')}[original];[1:v][original]psnr=stats_file={psnr}:shortest=1"
        subprocess.run(
            FF
            + [
                "-filter_complex_threads",
                "1",
                "-threads",
                "2",
                "-framerate",
                "24",
                "-start_number",
                str(a),
                "-i",
                str(post / "%05d.png"),
                "-threads",
                "2",
                "-i",
                str(tmp),
                "-filter_complex",
                filt,
                "-an",
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        err = [
            float(line.split("psnr_avg:")[1].split()[0])
            for line in psnr.read_text().splitlines()
        ]
        assert len(err) == t.size and min(err) > 28 and np.isfinite(err).all()
        proof = {
            "shot": t.camera,
            "source": str(source),
            "raw": [a, b],
            "kept": [t.first, t.last],
            "scene_sha256": spec["sha256"],
            "samples": 72,
            "spec_sha256": digest(source / "source.json"),
            "raw_sha256": digest(source / "frames.json"),
            "filter": {k: v for k, v in receipt["input"].items() if k != "source"},
            "post_digest": hashlib.sha256(
                b"".join(bytes.fromhex(v["sha256"]) for v in frames)
            ).hexdigest(),
            "psnr_median_db": round(float(np.median(err)), 3),
            "psnr_min_db": min(err),
            "psnr_min_frame": t.first + int(np.argmin(err)),
            "signature": sig,
        }
        save(dst / report.name, proof)
        os.link(tmp, target)
        os.link(dst / report.name, report)
        print(
            "ARC RGB",
            t.camera,
            t.size,
            proof["psnr_median_db"],
            proof["psnr_min_db"],
            flush=True,
        )


def inputs():
    import span_finish76
    import span_post76

    rows = []
    for t in TAGS:
        n = t.number
        if n in POST:
            file, rec = path(n)
            proof = doc(rec)
            sig = packet_signature(file, t)
            assert proof["signature"] == sig and proof["shot"] == t.camera
            assert proof["kept"] == [t.first, t.last] and proof["samples"] == 72
            assert proof["scene_sha256"] == (
                doc(EDIT)["scene_sha256"] if n == 16 else SHA
            )
            row = {"rgb": proof}
        else:
            if n in (14, 17):
                file, rec = path(n)
                proof = doc(rec)
                assert proof["shot"] == t.camera and proof["kept"] == [t.first, t.last]
            elif n in (12, 15):
                file, rec = span_post76.paths(n)
                proof = span_post76.verify(n)
                assert proof["scene_sha256"] == SHA
                if n == 15:
                    assert proof["grade"] == span_post76.CANOPY
            else:
                file, rec, _ = span_finish76.retained(n)
            sig = packet_signature(file, t)
            row = {
                "whole": {
                    "source": str(file),
                    "proof_sha256": digest(rec),
                    "signature": sig,
                }
            }
        rows.append((file, row))
    assert len({signature(row)["avc"] for _, row in rows}) == 1
    return rows


def signature(row):
    return row["rgb" if "rgb" in row else "whole"]["signature"]


def remux(rows, dest):
    with tempfile.TemporaryDirectory(dir=WORK, prefix="sequence-") as temp:
        playlist = Path(temp) / "shots.ffconcat"
        lines = ["ffconcat version 1.0\n"]
        for (movie, row), t in zip(rows, TAGS, strict=True):
            # All segments have one identical-format video stream. Strip any old
            # AAC priming and metadata before crossing an edit with a partial GOP.
            silent = Path(temp) / f"native{t.number}.mp4"
            subprocess.run(
                FF
                + [
                    "-i",
                    str(movie),
                    "-map",
                    "0:v:0",
                    "-an",
                    "-map_metadata",
                    "-1",
                    "-map_chapters",
                    "-1",
                    "-c:v",
                    "copy",
                    "-video_track_timescale",
                    "24000",
                    str(silent),
                ],
                check=True,
            )
            check = packet_signature(silent, t)
            assert all(check[k] == signature(row)[k] for k in ("avc", "payload"))
            lines.extend((join.path_line(silent), f"duration {t.size / FPS:.6f}\n"))
        playlist.write_text("".join(lines))
        subprocess.run(
            FF
            + [
                "-copyts",
                "-f",
                "concat",
                "-safe",
                "0",
                "-auto_convert",
                "0",
                "-protocol_whitelist",
                "file",
                "-i",
                str(playlist),
                "-i",
                str(MIX),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-c:v",
                "copy",
                "-avoid_negative_ts",
                "disabled",
                "-video_track_timescale",
                "24000",
                "-af",
                trim(),
                "-c:a",
                "aac",
                "-b:a",
                "320k",
                "-ar",
                "48000",
                "-metadata",
                "title=" + NAME,
                "-metadata",
                "artist=HDU Through the Lens",
                "-metadata",
                "comment=" + credit_text().strip(),
                "-movflags",
                "+faststart",
                str(dest),
            ],
            check=True,
        )


def audio(file):
    def pcm(path, *args):
        block = subprocess.check_output(
            FF + ["-i", str(path), "-map", "0:a:0", "-vn", *args, "-f", "f32le", "-"]
        )
        return np.frombuffer(block, "<f4").reshape(-1, 2)

    a, b = pcm(file), pcm(MIX, "-af", trim())
    assert len(b) == COUNT * 2000 and 0 <= len(a) - len(b) < 1024
    padding = len(a) - len(b)
    a = a[: len(b)]
    scores = []
    for i in range(0, len(b), 48000):
        x = a[i : i + 48000].mean(1).astype(float)
        y = b[i : i + 48000].mean(1).astype(float)
        peak = np.fft.irfft(np.fft.rfft(x) * np.conj(np.fft.rfft(y)))
        off = int(peak.argmax())
        score = float(peak[off] / np.sqrt((x @ x) * (y @ y)))
        assert off == 0 and score > 0.94, (i, off, score)
        scores.append(score)
    snr = 10 * np.log10(
        np.sum(b.astype(float) ** 2) / np.sum((a.astype(float) - b) ** 2)
    )
    assert snr > 24
    return {
        "samples_per_channel": len(b),
        "extra_decoder_samples": padding,
        "windows": len(scores),
        "minimum_correlation": round(min(scores), 6),
        "max_offset_samples": 0,
        "snr_db": round(float(snr), 3),
    }


def validate(file, proof):
    streams = film.ffprobe(file, "-show_streams", "-show_format", "-show_chapters")
    v, a = streams["streams"]
    assert not streams["chapters"] and streams["format"]["tags"]["title"] == NAME
    assert streams["format"]["tags"]["comment"].strip() == credit_text().strip()
    assert (v["width"], v["height"], v["codec_name"], v["pix_fmt"]) == (
        *SIZE,
        "h264",
        "yuv420p",
    )
    assert v["color_range"] == "tv" and all(
        v[k] == "bt709" for k in ("color_space", "color_transfer", "color_primaries")
    )
    assert Fraction(v["r_frame_rate"]) == Fraction(v["avg_frame_rate"]) == FPS
    assert (a["codec_name"], a["channels"], int(a["sample_rate"])) == ("aac", 2, 48000)
    for stream in (v, a):
        assert int(stream["start_pts"]) == 0
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) * FPS == COUNT
    avc = axis_shade.avcc(file, COUNT)
    packets = axis_shade.packets(file, "v:0")
    assert len(packets) == COUNT
    for t, row in zip(TAGS, proof["sources"], strict=True):
        s = signature(row)
        i = t.start - START
        assert s["avc"] == avc and s["payload"] == join.payload(
            packets[i : i + t.size], i
        )
    return {
        "sha256": digest(file),
        "bytes": file.stat().st_size,
        "pts_checked": len(packets),
        "unchanged_video_packets": COUNT,
        "audio": audio(file),
    }


def compare_images(movie):
    import film_tones
    from PIL import Image

    def small(raw, size):
        y = Image.frombuffer("L", size, raw)
        return np.asarray(y.resize((480, 270), Image.Resampling.BOX), dtype=np.int16)

    ref = []
    for i, raw in film_tones.planes(FILM, (1920, 1080), 0, 2304):
        if START <= i < END:
            ref.append(small(raw, (1920, 1080)).astype(np.uint8))
    assert len(ref) == COUNT
    err = []
    alternatives = []
    distinct = set()
    tones = []
    for i, raw in film_tones.planes(movie, SIZE, 0, COUNT):
        distinct.add(hashlib.sha256(raw).digest())
        tones.append(film_tones.inspect(raw, SIZE, i + 1))
        f = small(raw, SIZE)
        candidates = {
            j: float(np.abs(f - ref[j]).mean())
            for j in (i - 1, i, i + 1)
            if 0 <= j < COUNT
        }
        err.append(candidates.pop(i))
        alternatives.append(min(candidates.values()) - err[-1])
    assert len(distinct) == COUNT and max(err) < 8
    shots = [
        {"name": t.camera, "first": t.start - START + 1, "last": t.stop - START}
        for t in TAGS
    ]
    levels = film_tones.summary(tones, shots)
    levels.pop("sequence")
    checks = []
    for t in TAGS:
        a, b = t.start - START, t.stop - START
        k = a + int(np.argmax(err[a:b]))
        checks.append(
            {
                "shot": t.camera,
                "mae_median": round(float(np.median(err[a:b])), 5),
                "mae_worst": round(err[k], 5),
                "local_frame": k + 1,
                "stage_frame": t.first + k - a,
                "nearest_is_neighbour": [
                    j + 1 for j in range(a, b) if alternatives[j] <= 0
                ],
            }
        )
    return {
        "distinct_decoded_luma_frames": len(distinct),
        "tone": levels,
        "alignment_method": "Both editions decoded at native size. Compare 480 x 270 box-filtered Y planes to HD and both adjacent HD frames. Near-static shots can be ambiguous.",
        "paired": checks,
    }


def motion():
    import cv2 as cv
    import temporal

    assert digest(VIDEO) == doc(RECORD)["sha256"]
    cv.setNumThreads(3)
    with tempfile.TemporaryDirectory(dir=WORK) as d:
        temp = Path(d) / "tracked.json"
        temporal.measure(
            temporal.read_clip(VIDEO, 640),
            [(t.camera, t.size) for t in TAGS],
            temp,
            str(VIDEO),
        )
        data = doc(temp)
    assert data["frames"] == COUNT and sum(r["triples"] for r in data["shots"]) == 850
    for t, row in zip(TAGS, data["shots"], strict=True):
        assert (
            row["name"] == t.camera
            and row["frames"] == t.size
            and row["triples"] == t.size - 2
        )
        i = row["worst"]["frame"] - 1 + START
        row["worst"]["source_frame"] = t.native_frame(i)
        row["worst"]["edit_frame"] = i + 1
    data.update(
        sha256=digest(VIDEO),
        opencv=cv.__version__,
        script=digest("scripts/temporal.py"),
    )
    assert not MOTION.exists()
    save(MOTION, data)


def verify(decode=False):
    proof = doc(RECORD)
    assert snapshot().items() <= proof.items()
    assert validate(VIDEO, proof).items() <= proof.items()
    if decode:
        assert compare_images(VIDEO).items() <= proof.items()
    print("WIND NATIVE VERIFIED", COUNT, proof["sha256"], flush=True)
    return proof


def make():
    assert not any(p.exists() or p.is_symlink() for p in (VIDEO, RECORD))
    proof = snapshot()
    rows = inputs()
    proof["sources"] = [row for _, row in rows]
    with tempfile.TemporaryDirectory(dir=VIDEO.parent, prefix="native-") as temp:
        movie = Path(temp) / VIDEO.name
        remux(rows, movie)
        proof.update(validate(movie, proof))
        proof.update(compare_images(movie))
        os.link(movie, VIDEO)
        save(RECORD, proof)
    print("WIND NATIVE", proof["sha256"], flush=True)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("post", "make", "verify", "decode", "motion"))
    cli.add_argument("shots", type=int, nargs="*")
    args = cli.parse_args()
    if args.action == "post":
        for n in args.shots or POST:
            bake(n)
    else:
        assert not args.shots
        if args.action == "make":
            make()
        elif args.action == "motion":
            motion()
        else:
            verify(args.action == "decode")
