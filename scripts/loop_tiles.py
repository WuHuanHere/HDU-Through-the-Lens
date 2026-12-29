"""Lossless, synchronous native detail loops for the offline pixel desk.

Crop integer source pixels. FFmpeg never rescales, synthesizes or blends them.
Decode the PNG tiles and compare each RGB byte against an independent reader.
"""

import hashlib
import json
import subprocess
import tempfile
from itertools import pairwise
from pathlib import Path

from PIL import Image
from produce_sky import digest, save

W, H, COLS = 576, 324, 6
# Start, length, left/top in 3840 x 2160 screen coordinates, not scene metres.
WINDOWS = [
    (56770, 24, 1640, 750, "穿堂 · 树冠下沿"),
    (56904, 24, 1632, 1080, "林下 · 桌面与发丝"),
    (57294, 24, 1090, 620, "学林街 · 秋冬交替"),
    (57452, 24, 1970, 1160, "藤廊 · 斑驳光影"),
    (57685, 48, 1632, 762, "田径场 · 蹬地到越肩"),
    (57882, 24, 1632, 1296, "月雅湖 · 反射与水纹"),
    # Covers the wet reflection at (2472, 1848) in the largest P95
    # excursion of the locked edit. End at the cut without leaking D21.
    (58137, 24, 2184, 1686, "三省问天 · 夜灯倒影"),
]


# Athlete leaving frame left. Hand-picked pixel centres on the D17 contact
# sheet. Only the magnifier moves. The movie and its camera stay untouched.
SPLITS = [
    (57685, 1940, 785),
    (57691, 1930, 805),
    (57696, 1890, 875),
    (57700, 1830, 702),
    (57704, 1740, 711),
    (57709, 1570, 815),
    (57712, 1535, 836),
    (57715, 1410, 895),
    (57718, 1190, 850),
    (57721, 1030, 928),
    (57724, 900, 867),
    (57727, 546, 869),
    (57730, 324, 830),
    (57732, 288, 833),
]


def shoulder(first, count):
    """Exact top-left positions for a second, moving D17 window."""
    if first != SPLITS[0][0] or first + count - 1 != SPLITS[-1][0]:
        raise ValueError((first, count))
    coords = []
    for (a, x, y), (b, u, v) in pairwise(SPLITS):
        for f in range(a, b):
            t = (f - a) / (b - a)
            coords.append(
                [round(x + (u - x) * t) - W // 2, round(y + (v - y) * t) - H // 2]
            )
    _, x, y = SPLITS[-1]
    return coords + [[x - W // 2, y - H // 2]]


def verify(tile, folder, first, coords):
    count = len(coords)
    with Image.open(tile) as atlas:
        if (
            atlas.format != "PNG"
            or atlas.size != (W * COLS, H * (count // COLS))
            or atlas.mode != "RGB"
        ):
            raise ValueError("wrong tile format")
        for i, (x, y) in enumerate(coords):
            j, k = i % COLS * W, i // COLS * H
            with Image.open(folder / f"{first + i}.png") as frame:
                src = frame.crop((x, y, x + W, y + H)).tobytes()
            if src != atlas.crop((j, k, j + W, k + H)).tobytes():
                raise ValueError(f"crop mismatch in frame {first + i}")


def position(coords, axis):
    values = [pair[axis] for pair in coords]
    if len(set(values)) == 1:
        return str(values[0])
    return "+".join(f"eq(n,{i})*{v}" for i, v in enumerate(values))


def native_origin(x, y, wh):
    """Preserve the point of interest, with a 576 by 324 native crop at every size."""
    w, h = wh
    if w < W or h < H or w * 9 != h * 16:
        raise ValueError(wh)
    u = round((x + W / 2) * w / 3840) - W // 2
    v = round((y + H / 2) * h / 2160) - H // 2
    return [min(w - W, max(0, u)), min(h - H, max(0, v))]


def tiles(folder, output, first, count, x, y, track=None, *, wh=(3840, 2160)):
    coords = [[x, y]] * count if track is None else track
    if (
        not count
        or len(coords) != count
        or count % COLS
        or any(
            type(a) is not int
            or type(b) is not int
            or not (0 <= a <= wh[0] - W and 0 <= b <= wh[1] - H)
            for a, b in coords
        )
    ):
        raise ValueError((count, coords))
    index = [digest(folder / f"{i}.png") for i in range(first, first + count)]
    content = {
        "first": first,
        "count": count,
        "xywh": [x, y, W, H],
        "cols": COLS,
        "source": index,
    }
    if track is not None:
        content["track"] = coords
    key = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    path = output / f"{first}-{key[:24]}.png"
    check = path.with_suffix(".json")
    if path.is_file() and check.is_file():
        cached = json.loads(check.read_text())
        if cached == {"input": content, "png_sha256": digest(path)}:
            return path
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        result = Path(tmp) / "tile.png"
        filtergraph = (
            f"trim=end_frame={count},crop={W}:{H}:'{position(coords, 0)}':'{position(coords, 1)}':exact=1,"
            f"tile={COLS}x{count // COLS}:nb_frames={count}:padding=0:margin=0"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-xerror",
                "-threads",
                "1",
                "-f",
                "image2",
                "-start_number",
                str(first),
                "-start_number_range",
                "1",
                "-framerate",
                "24",
                "-i",
                str(folder / "%05d.png"),
                "-filter_threads",
                "1",
                "-vf",
                filtergraph,
                "-frames:v",
                "1",
                "-fps_mode",
                "passthrough",
                "-c:v",
                "png",
                "-pix_fmt",
                "rgb24",
                "-threads",
                "1",
                "-compression_level",
                "3",
                "-update",
                "1",
                str(result),
            ],
            check=True,
        )
        verify(result, folder, first, coords)
        if index != [digest(folder / f"{i}.png") for i in range(first, first + count)]:
            raise ValueError("source changed during extraction")
        result.replace(path)
        save(check, {"input": content, "png_sha256": digest(path)})
    print("EXACT RGB", first, count, path, flush=True)
    return path


def attach(data, src, post, *, windows=WINDOWS):
    output = Path("output", data["version"] + "-loops")
    output.mkdir(exist_ok=True, parents=True)
    if output.is_symlink():
        raise ValueError(output)
    wh = data.get("width", 3840), data.get("height", 2160)
    for shot in data["shots"]:
        for first, count, left, top, title in windows:
            if not set(range(first, first + count)).issubset(shot["frames"]):
                continue
            x, y = native_origin(left, top, wh)
            settings = {
                "first": first,
                "count": count,
                "width": W,
                "height": H,
                "cols": COLS,
                "x": x,
                "y": y,
                "title": title,
            }
            if first == SPLITS[0][0]:
                settings["follow"] = {
                    "xy": [native_origin(u, v, wh) for u, v in shoulder(first, count)]
                }
            for which, base in (("raw", src), ("post", post if shot["post"] else None)):
                if base:
                    path = tiles(base, output, first, count, x, y, wh=wh)
                    settings[which] = path.relative_to("output").as_posix()
                    if "follow" in settings:
                        view = settings["follow"]
                        track = view["xy"]
                        path = tiles(
                            base, output, first, count, *track[0], track=track, wh=wh
                        )
                        view[which] = path.relative_to("output").as_posix()
            shot["loop"] = settings
