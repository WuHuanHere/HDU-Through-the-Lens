"""Concatenate closed H.264 video shots with one edit of the local mix.

All inputs are confirmed 24 fps native UHD clips from the same scene. Audio
is taken once from the matching positions of the checked, licensed local WAV.
No clip-level fades, resampling of the video, or external music sources.
"""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import axis_shade
import conform_sky as film
import lake_cut
from produce_sky import ROOT, digest
from sky_credits import credit_text
from span_render76 import SHOTS


def extent(number):
    if not 11 <= number <= 18:
        raise ValueError(number)
    shot = SHOTS[number - 1]
    return shot["first"], shot["last"] - shot["first"] + 1


def window(numbers):
    numbers = tuple(numbers)
    if not numbers or numbers != tuple(range(numbers[0], numbers[-1] + 1)):
        raise ValueError("Only a contiguous, ordered series of complete shots")
    first = cursor = extent(numbers[0])[0]
    for number in numbers:
        f, length = extent(number)
        assert f == cursor and length % film.FPS == 0
        cursor += length
    return first, cursor - first


def trim(first, frames):
    assert film.FPS == 24 and first >= film.FIRST and first + frames <= film.LAST + 1
    begin = (first - film.FIRST) * 2000
    count = frames * 2000
    assert count > 6240
    return (
        f"atrim=start_sample={begin}:end_sample={begin + count},asetpts=PTS-STARTPTS,"
        f"afade=t=in:ss=0:ns=1440,afade=t=out:ss={count - 4800}:ns=4800"
    )


def payload(packets, first_index):
    """Fingerprint one presentation-ordered slice including the GOP starts."""
    if not packets:
        raise ValueError("Empty slice")
    rows = []
    for i, packet in enumerate(packets, first_index):
        if int(packet["pts"]) != i * 1000 or int(packet["duration"]) != 1000:
            raise ValueError(f"Incorrect video timestamp at {i}")
        sync = "K" in packet["flags"]
        if i == first_index and not sync:
            raise ValueError(f"Shot does not start with an IDR at {i}")
        rows.append((packet["data_hash"], sync, int(packet["dts"]) - i * 1000))
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def path_line(path):
    path = path.absolute()
    if (
        path.resolve(strict=True) != path
        or not path.is_relative_to(ROOT)
        or not path.is_file()
        or path.suffix != ".mp4"
        or any(x in str(path) for x in "\r\n")
    ):
        raise ValueError(path)
    return "file '" + str(path).replace("'", "'\\''") + "'\n"


def source(path, number):
    _, frames = extent(number)
    path_line(path)
    params = axis_shade.avcc(path, frames)
    packets = axis_shade.packets(path, "v:0")
    assert len(packets) == frames
    return {
        "source_sha256": digest(path),
        "avc": params,
        "payload_sha256": payload(packets, 0),
    }


def inspect(movie, signatures):
    first, length = window(signatures)
    packets = axis_shade.packets(movie, "v:0")
    avc = axis_shade.avcc(movie, length)
    probe = film.ffprobe(movie, "-show_streams", "-show_format")
    lake_cut.stream(probe, packets, length)
    for number, row in signatures.items():
        start, count = extent(number)
        a = start - first
        assert row["avc"] == avc
        assert row["payload_sha256"] == payload(packets[a : a + count], a), number
    return {
        "first": first,
        "last": first + length - 1,
        "pts_checked": length,
        "identical_video_packets": len(packets),
        "audio": film.inspect_audio(movie, window=(first - film.FIRST, length)),
        "movie_sha256": digest(movie),
        "score_sha256": digest(film.MASTER),
        "credits_sha256": digest(film.CREDIT),
    }


def join(clips, target):
    first, length = window(clips)
    film.check_audio(film.AUDIO)
    signatures = {number: source(clip, number) for number, clip in clips.items()}
    assert len({r["avc"] for r in signatures.values()}) == 1
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix="playlist-") as tmp:
        playlist = Path(tmp) / "shots.ffconcat"
        lines = ["ffconcat version 1.0\n"]
        for number, clip in clips.items():
            lines.append(path_line(clip))
            lines.append(f"duration {extent(number)[1] // film.FPS}\n")
        playlist.write_text("".join(lines))
        subprocess.run(
            axis_shade.FF
            + [
                # The first input's discarded AAC encoder delay can give
                # concat a negative start. Keep its *video* timestamps at
                # their original zero rather than shifting by an AAC frame.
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
                str(film.MASTER),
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
                trim(first, length),
                "-c:a",
                "aac",
                "-b:a",
                "320k",
                "-ar",
                "48000",
                "-metadata",
                f"title={film.TITLE}",
                "-metadata",
                "artist=HDU Through the Lens",
                "-metadata",
                "comment=" + credit_text().strip(),
                "-movflags",
                "+faststart",
                str(target),
            ],
            check=True,
        )
    return signatures, inspect(target, signatures)
