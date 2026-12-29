"""Verify edition 66 preview frames and report temporal luminance stability."""
import argparse
import json
import math
import struct
from pathlib import Path

from PIL import Image, ImageStat

p = argparse.ArgumentParser()
p.add_argument("folder", type=Path)
p.add_argument("--frames", nargs="+", type=int)
p.add_argument("--width", type=int, default=1152)
p.add_argument("--out", type=Path)
a = p.parse_args()
frames = sorted(a.frames or [int(p.stem) for p in a.folder.glob("*.png") if p.stem.isdigit()])
if not frames:
    raise SystemExit("no preview frames")
size = (a.width, round(a.width * 9 / 16))
rows = []
for n in frames:
    f = a.folder / f"{n:05d}.png"
    with f.open("rb") as fp:
        head = fp.read(24)
        fp.seek(-8, 2)
        assert head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:]) == size and fp.read() == b"IEND\xaeB`\x82", f
    with Image.open(f).convert("RGB") as im:
        stat = ImageStat.Stat(im.crop((im.width // 5, im.height // 5, im.width * 4 // 5, im.height * 4 // 5)))
        mean = sum(stat.mean) / (3 * 255.0)
        rows.append({"frame": n, "mean_luma": mean})
changes = [abs(b["mean_luma"] - c["mean_luma"]) for b, c in zip(rows, rows[1:])]
median = sorted(changes)[len(changes) // 2] if changes else 0.0
outliers = [changes[i] for i in range(len(changes)) if changes[i] > max(0.08, median * 5.0)]
result = {"folder": str(a.folder), "frames": frames, "size": size, "mean_luma": rows, "adjacent_luma_delta": changes, "median_delta": median, "outlier_count": len(outliers), "note": "Large changes at shot boundaries are expected. Consecutive same-shot bursts should have no isolated spikes."}
if a.out:
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
