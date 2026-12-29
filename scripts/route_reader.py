"""Numerical tracks for the local review. No Blender, scene writes or map services.

Rows are [native frame, east, north, scene Z, clockwise degrees from north,
cumulative distance in the take]. Walking angles stay unwrapped. Flight samples
are individual integer frames, never interpolated across a cut.
"""

import json
import math
from pathlib import Path

import campus_edit
from campus_edit import FIRST, LAST

WALKS = {
    "east": ("walk", "Long walk", 1101, 24653),
    "west": ("west-camera", "West walk", 26001, 47716),
}
# Actual existing perspective checks along each path, including the two different
# focal lengths from the same origin. These are not interpolated video frames.
STILLS = {
    "east": {
        1101: "入校",
        1770: "湖畔垂柳",
        2950: "林荫路",
        5460: "沿水渠北行",
        9820: "教学楼间",
        13000: "转向路口",
        20000: "路旁长椅",
    },
    "west": {
        26001: "入校",
        36300: "仰看图书馆",
        39800: "体育馆前",
        46410: "田径场边",
        47716: "树下小路",
    },
}


def walking_keys(revision, side):
    source, _, start, stop = WALKS[side]
    path = Path(f"scratch/{revision}-{source}.json")
    raw = json.loads(path.read_text())
    if side == "east":
        raw = raw["route"]
    else:
        recorded = json.loads(Path(f"scratch/{revision}-west-walk.json").read_text())
        assert all(a[:2] == b[:2] for a, b in zip(raw, recorded["route"], strict=True))
    trail = []
    length = 0.0
    for offset, position, yaw, *_ in raw:
        frame = start - 1 + offset
        bearing = -math.degrees(yaw)
        if trail:
            prev = trail[-1]
            assert prev[0] < frame and abs(prev[4] - bearing) < 90
            length += math.dist(prev[1:4], position)
        trail.append([frame, *position, round(bearing, 5), round(length, 4)])
    assert (trail[0][0], trail[-1][0]) == (start, stop)
    assert start == min(STILLS[side]) and max(STILLS[side]) <= stop
    stem = "walk" if side == "east" else "west"
    survey = json.loads(Path(f"data/metadata/{stem}.json").read_text())
    assert survey["first_frame"] == start and survey["last_frame"] == stop
    assert abs(length - survey["animated_length_m"]) < 0.002
    return trail


def flight_frames(revision=None):
    script = campus_edit
    if revision == "xiasha76":
        import axis_edit as script

    frames = []
    for take in script.edit():
        length = 0.0
        previous = None
        for frame in range(take["first"], take["last"] + 1):
            xyz, aim, _ = script.pose(take, frame)
            dx, dy = aim[0] - xyz[0], aim[1] - xyz[1]
            assert math.hypot(dx, dy) > 0.01
            heading = math.degrees(math.atan2(dx, dy)) % 360
            if previous is not None:
                length += math.dist(previous, xyz)
            frames.append(
                [
                    frame,
                    *(round(v, 4) for v in xyz),
                    round(heading, 5),
                    round(length, 4),
                ]
            )
            previous = xyz
    assert [p[0] for p in frames] == list(range(FIRST, LAST + 1))
    return frames


def pack_walk(rows):
    """Store integer deltas to keep the static HTML small, one sample per frame."""
    previous = (0, 0, 0, 0)
    compact = []
    for _number, x, y, z, yaw, length in rows:
        assert abs(z - 1.71) < 0.0001
        values = tuple(round(v * 1000) for v in (x, y, yaw, length))
        compact.append([v - p for v, p in zip(values, previous, strict=True)])
        previous = values
    return compact


def unpack_walk(data, side):
    _, _, start, stop = WALKS[side]
    assert len(data) == stop - start + 1
    x = y = yaw = length = 0
    for frame, (dx, dy, da, ds) in enumerate(data, start):
        x, y, yaw, length = x + dx, y + dy, yaw + da, length + ds
        if frame > start:
            assert 0 <= ds <= 100 and math.hypot(dx, dy) <= 101
        else:
            assert length == 0
        yield [frame, x / 1000, y / 1000, 1.71, yaw / 1000, length / 1000]


def checked_trails(revision, scene_sha):
    path = Path(f"data/metadata/{revision}-positions.json")
    report = json.loads(path.read_text())
    assert report["revision"] == revision + "-explore"
    assert report["scene_sha256"] == scene_sha
    assert report["checked"] == 47573
    assert report["flight"] == flight_frames(revision)
    trails = report["walks"]
    for side in WALKS:
        route = list(unpack_walk(trails[side], side))
        for f, x, y, z, yaw, _ in walking_keys(revision, side):
            row = route[f - route[0][0]]
            assert math.dist(row[1:4], (x, y, z)) < 0.001
            assert abs(yaw - row[4]) < 0.005
    return trails


def trace(revision, scene_sha):
    walks = checked_trails(revision, scene_sha)
    return json.dumps(
        {
            "walks": walks,
            "start": {key: row[2] for key, row in WALKS.items()},
            "flight": flight_frames(revision),
        },
        allow_nan=False,
        separators=(",", ":"),
    )
