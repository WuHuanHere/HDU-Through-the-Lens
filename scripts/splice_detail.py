"""Join accepted supersampled shots to a copy of the canopy print.

Run on a new, separate target. Copy all audio and untouched GOPs. Require the
original profile, timestamps, leading audio priming and every other packet.
Do not encode anything directly from the movie. Only post PNGs can supply a
replacement. If D15 is replaced, preserve its fixed shadow curve once.
"""

import itertools
import subprocess
from pathlib import Path

import axis_shade as canopy
import conform_sky as film
import native_pass
from campus_edit import FIRST, FPS, LAST, TOTAL

AVAILABLE = tuple(sorted((13, 14, *native_pass.CENTRES)))


def cuts(shots):
    """Partition at both sides of each insert, including adjacent D13/D14."""
    selected = set(shots)
    if not selected or not selected.issubset(AVAILABLE):
        raise ValueError("Only complete native shots from this study can be inserted")
    spans = {}
    points = {FIRST, LAST + 1}
    for number in selected:
        shot = canopy.SHOTS[number - 1]
        a, b = shot["first"], shot["last"] + 1
        assert a > FIRST and b <= LAST and (a - FIRST) % FPS == (b - FIRST) % FPS == 0
        points.update([a, b])
        spans[a] = (number, b)
    sections = []
    for a, b in itertools.pairwise(sorted(points)):
        number, stop = spans.get(a, (None, b))
        assert stop == b and (b - a) % FPS == 0
        sections.append((a, b - a, number))
    assert sum(row[1] for row in sections) == TOTAL
    return sections


def segment(tmp, movie, sections):
    header = canopy.avcc(movie, TOTAL)
    boundaries = ",".join(str((s - FIRST) // FPS) for s, _, _ in sections[1:])
    subprocess.run(
        canopy.FF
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
            boundaries,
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
    parts = [tmp / f"seg{i}.mp4" for i in range(len(sections))]
    assert set(tmp.glob("seg*.mp4")) == set(parts)
    for path, (_, size, _) in zip(parts, sections, strict=True):
        assert canopy.avcc(path, size) == header
    return parts


def transfer(number):
    if number not in AVAILABLE:
        raise ValueError(number)
    filters = [canopy.CONVERT]
    if number in canopy.GAINS:
        filters.append(canopy.lut(number))
    # Blender's first PNG supplies 1:1 via pHYs. OpenCV's square-pixel
    # reductions carry no pHYs. Declare the same geometry before x264 writes
    # its aspect-ratio flag, and still require byte-identical AVC headers.
    return ",".join([*filters, canopy.MARK, "setsar=1/1"])


def render_insert(output, frames, start, count, number):
    subprocess.run(
        canopy.FF
        + [
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-framerate",
            str(FPS),
            "-start_number",
            str(start),
            "-i",
            str(frames / "%05d.png"),
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            transfer(number),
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
            str(count),
            str(output),
        ],
        check=True,
    )


def assemble(tmp, target, replacements):
    movie = canopy.VIDEO
    if (
        target.exists()
        or target.is_symlink()
        or not target.resolve().is_relative_to(tmp.resolve())
    ):
        raise ValueError("Expected a new temporary print")
    sections = cuts(replacements)
    tracks = segment(tmp, movie, sections)
    header = canopy.avcc(movie, TOTAL)
    for index, (start, size, number) in enumerate(sections):
        if number is None:
            continue
        path = tmp / f"corrected{number}.mp4"
        render_insert(path, replacements[number], start, size, number)
        if canopy.avcc(path, size) != header:
            raise ValueError("Mismatched H.264 headers. Check the FFmpeg/x264 version.")
        tracks[index] = path
    playlist = tmp / "print.ffconcat"
    playlist.write_text(
        "ffconcat version 1.0\n" + "".join(f"file {p.name}\n" for p in tracks)
    )
    subprocess.run(
        canopy.FF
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


def compare_packets(path, selected):
    expected = {
        f
        for a, n, which in cuts(selected)
        if which is not None
        for f in range(a, a + n)
    }
    source = canopy.VIDEO
    assert canopy.avcc(path, TOTAL) == canopy.avcc(source, TOTAL)
    audio = canopy.packets(source, "a")
    assert audio == canopy.packets(path, "a") and audio[0]["pts"] == -1024
    assert any(d.get("skip_samples") == 1024 for d in audio[0]["side_data_list"])
    old = canopy.packets(source, "v")
    new = canopy.packets(path, "v")
    assert len(old) == len(new) == TOTAL
    for at, (a, b) in enumerate(zip(old, new, strict=True), FIRST):
        assert (
            a["pts"] == b["pts"] == (at - FIRST) * 1000
            and a["duration"] == b["duration"] == 1000
        )
        if at in expected:
            assert a["data_hash"] != b["data_hash"], at
        else:
            assert a == b, at
    return {
        "changed": len(expected),
        "unchanged_video": TOTAL - len(expected),
        "unchanged_audio": len(audio),
    }


class Deck:
    """The decode check reads the first, middle and last source image of every shot."""

    def __init__(self, replacements):
        self.folders = {}
        for a, size, number in cuts(replacements):
            selected = replacements[number] if number is not None else canopy.FRAMES
            for f in range(a, a + size):
                self.folders[f] = selected
        assert len(self.folders) == TOTAL

    def __truediv__(self, filename):
        frame = int(Path(filename).stem)
        assert filename == f"{frame}.png"
        return self.folders[frame] / filename


def readback(movie, replacements):
    base = canopy.inspect()
    proof = compare_packets(movie, replacements)
    prior = film.SHOTS
    try:
        film.SHOTS = canopy.SHOTS
        result = film.check_video(movie, 1920, Deck(replacements))
    finally:
        film.SHOTS = prior
    assert result["audio"] == base["audio"]
    for n, (old, new) in enumerate(zip(base["cuts"], result["cuts"], strict=True), 1):
        assert old["name"] == new["name"] and old["frames"] == new["frames"]
        if n not in replacements:
            assert old == new
    return {**result, "packets": proof}
