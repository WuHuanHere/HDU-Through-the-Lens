"""Continuous native D11–D18 projection of the unretimed 76 edit.

Run 'make' with the four verified span_post76 products, then 'check' to
repeat frame, packet, audio and HD alignment tests. 'inspect' is the small
portable receipt check. Neither check needs a render farm or cached PNGs.
"""

import argparse
import fcntl
import hashlib
import itertools
import json
import tempfile
from pathlib import Path

import axis_uhd_finish as axis
import conform_sky as film
import film_tones
import final76
import lake_cut
import native_excerpts as native
import playback76
import span_join76 as joiner
import span_post76 as post
import span_render76 as render
from axis_uhd import META, doc
from produce_sky import ROOT, digest, save
from sky_credits import credit_text

VIDEO = final76.VIDEO.with_name("library-to-lake-4k.mp4")
REPORT = META / "xiasha76-span.json"
ORDER = tuple(range(11, 19))
KEPT = (13, 14, 17, 18)
SIZE = (3840, 2160)
SHOTS = render.SHOTS[10:18]
SCENE = Path("scenes/xiasha76.blend")
DESCRIPTION = (
    "41 seconds from the same 76 scene, D11 through D18 inclusive. "
    "D11, D12 and D16 are native fills. D15 uses the HD edit's restrained toe "
    "on full-size lossless post frames. D13, D14, D17 and D18 retain the "
    "released video packets. No resize, interpolation, added graphics or "
    "independent time remapping. The existing local stereo mix is trimmed "
    "once at sample boundaries, with 30 ms head and 100 ms tail fades."
)


def common():
    assert joiner.window(ORDER) == (56985, 984) == (render.START, render.LENGTH)
    assert SHOTS[-1]["last"] == render.END == 57968
    assert film.FPS == 24 and post.SIZE == SIZE
    assert VIDEO.parent.resolve(strict=True) == ROOT / VIDEO.parent
    master = doc(final76.REPORT)
    assert master["scene_sha256"] == digest(SCENE)
    assert master["sha256"] == digest(final76.VIDEO)
    assert master["score_sha256"] == digest(film.MASTER)
    assert (VIDEO.parent / "CREDITS.txt").read_text() == credit_text()
    return {
        "revision": "xiasha76",
        "description": DESCRIPTION,
        "range": [render.START, render.END],
        "size": list(SIZE),
        "fps": film.FPS,
        "samples": 72,
        "video": str(VIDEO),
        "no_graphics": True,
        "scene_sha256": master["scene_sha256"],
        "reference_hd_sha256": master["sha256"],
        "trial_sha256": digest(render.STUDY),
        "code": {
            k: digest(f"scripts/{k}.py")
            for k in (
                "span_finish76",
                "span_join76",
                "span_post76",
                "playback76",
                "axis_uhd_finish",
                "film_tones",
                "axis_shade",
                "lake_cut",
                "conform_sky",
                "axis_edit",
                "sky_credits",
            )
        },
    }


def retained(number):
    if number == 13:
        return axis.CLIP, axis.REPORT, axis.inspect()
    if number == 18:
        return lake_cut.VIDEO, lake_cut.REPORT, lake_cut.inspect()
    if number not in (14, 17):
        raise ValueError(number)
    return *native.files(number), native.inspect(number)


def validate_sources(data):
    scene_sha = data["scene_sha256"]
    assert set(data["post"]) == set(map(str, post.NEW))
    assert set(data["kept"]) == set(map(str, KEPT))
    for n in ORDER:
        a, length = joiner.extent(n)
        k = str(n)
        sig = data["signatures"][k]
        if n in KEPT:
            path, receipt, proof = retained(n)
            assert data["kept"][k] == {
                "movie": str(path),
                "report_sha256": digest(receipt),
            }
            assert sig == joiner.source(path, n)
        else:
            proof = data["post"][k]
            native.validate(proof, post.fixed(n, scene_sha))
            if n == 15:
                shade = proof["shade"]
                assert (
                    shade["before_peak"]["frame"] == shade["same_frame_after"]["frame"]
                )
                assert (
                    shade["after_peak"]["below_6_pct"]
                    < shade["before_peak"]["below_6_pct"]
                )
            else:
                assert proof["accepted_batches"] == length
        assert proof["range"] == [a, a + length - 1]
        assert proof["decoded"] == proof["pts_checked"] == length
        assert proof["samples"] == 72 and proof["scene_sha256"] == scene_sha
        assert proof["score_sha256"] == data["stream"]["score_sha256"]
        assert proof["no_graphics"] and proof["sha256"] == sig["source_sha256"]


def scan(movie):
    hashes = {str(n): hashlib.sha256() for n in ORDER}
    position, previous = 0, None
    levels = []
    for frame, plane in film_tones.planes(movie, SIZE, render.START, render.LENGTH):
        if frame > SHOTS[position]["last"]:
            position += 1
        assert SHOTS[position]["first"] <= frame <= SHOTS[position]["last"]
        if previous == plane:
            raise ValueError(("Repeated native frame", frame))
        previous = plane
        hashes[str(ORDER[position])].update(plane)
        levels.append(film_tones.inspect(plane, SIZE, frame))
    result = film_tones.summary(levels, SHOTS)
    sequence = result.pop("sequence")
    result["levels_sha256"] = hashlib.sha256(
        json.dumps(
            sequence, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()
    result["decoded_y_sha256"] = {
        key: value.hexdigest() for key, value in hashes.items()
    }
    return result


def align(movie):
    """Verify every frame at the same time, never search across cuts."""
    larger = playback76.frames(movie, render.LENGTH)
    hd = playback76.frames(final76.VIDEO, film.TOTAL)
    matches = {}
    try:
        for _ in range(render.START - film.FIRST):
            next(hd)
        for number in ORDER:
            first, count = joiner.extent(number)
            full = list(itertools.islice(larger, count))
            normal = list(itertools.islice(hd, count))
            assert len(full) == len(normal) == count
            matches[str(number)] = playback76.compare(normal, full, first)
        assert not list(larger)
        assert sum(1 for _ in hd) == film.LAST - render.END
    finally:
        hd.close()
        larger.close()
    return matches


def inspect(movie=VIDEO, record=REPORT, *, decoded=False):
    for path in (movie, record):
        if (
            not path.is_file()
            or path.is_symlink()
            or not path.resolve().is_relative_to(ROOT)
        ):
            raise ValueError(path)
    data = doc(record)
    assert common().items() <= data.items()
    assert movie.stat().st_size == data["bytes"]
    assert set(data["signatures"]) == set(map(str, ORDER))
    validate_sources(data)
    signatures = {n: data["signatures"][str(n)] for n in ORDER}
    stream = joiner.inspect(movie, signatures)
    assert data["stream"] == stream
    assert stream["audio"]["pcm_samples"] == 1968000
    assert stream["pts_checked"] == stream["identical_video_packets"] == render.LENGTH
    assert stream["movie_sha256"] == data["sha256"]
    levels = data["native"]
    assert levels["frames"] == render.LENGTH and len(levels["shots"]) == len(ORDER)
    assert (
        set(data["alignment"])
        == set(levels["decoded_y_sha256"])
        == set(map(str, ORDER))
    )
    for number, item in zip(ORDER, levels["shots"], strict=True):
        first, count = joiner.extent(number)
        row = data["alignment"][str(number)]
        assert row["frames"] == count
        assert (
            row["range"] == [item["first"], item["last"]] == [first, first + count - 1]
        )
        assert item["name"] == render.SHOTS[number - 1]["name"]
        margin, centre, neighbour = row["smallest_margin"]
        assert margin > 0 and abs(centre - neighbour) == 1
        assert all(first <= i < first + count for i in (centre, neighbour))
        if number in post.NEW:
            assert item == data["post"][str(number)]["levels"]
    if decoded:
        assert levels == scan(movie)
        assert data["alignment"] == align(movie)
    return data


def make():
    expected = common()
    for target in (VIDEO, REPORT):
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
    clips, kept, cuts = {}, {}, {}
    for number in ORDER:
        if number in KEPT:
            path, receipt, _ = retained(number)
            kept[str(number)] = {"movie": str(path), "report_sha256": digest(receipt)}
        else:
            path = post.paths(number)[0]
            cuts[str(number)] = post.verify(number)
        clips[number] = path
    with tempfile.TemporaryDirectory(dir=post.WORK, prefix="projection-") as tmp:
        stage = Path(tmp)
        movie, record = stage / VIDEO.name, stage / REPORT.name
        signatures, stream = joiner.join(clips, movie)
        print("PACKETS", stream, flush=True)
        levels = scan(movie)
        print("DECODED", levels["frames"], flush=True)
        data = {
            **expected,
            "sha256": digest(movie),
            "bytes": movie.stat().st_size,
            "signatures": {str(k): v for k, v in signatures.items()},
            "stream": stream,
            "post": cuts,
            "kept": kept,
            "native": levels,
            "alignment": align(movie),
        }
        save(record, data)
        assert inspect(movie, record) == data
        VIDEO.hardlink_to(movie)
        REPORT.hardlink_to(record)
    return data


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("make", "check", "inspect"))
    command = parser.parse_args().action
    if command == "make":
        with (post.WORK / ".lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = make()
    else:
        result = inspect(decoded=command == "check")
    print("CONTINUOUS 4K", command, result["native"]["frames"], result["sha256"])
