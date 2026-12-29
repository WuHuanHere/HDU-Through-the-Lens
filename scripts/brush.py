"""Rebuild the OFL text subset used to approximate the stone-wall inscription in photo 00."""

import hashlib
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

face = Path("references/lettering/MaShanZheng-Regular.ttf")
assert (
    hashlib.sha256(face.read_bytes()).hexdigest()
    == "6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb"
)
tt = TTFont(face, recalcTimestamp=False)
caption = "前沿科学技术研究中心"
assert all(ord(c) in tt.getBestCmap() for c in caption)
s = subset.Subsetter()
s.populate(text=caption + " ")
s.subset(tt)
for record in tt["name"].names:
    if record.nameID in (1, 3, 4, 6, 16):
        record.string = "FourthHallBrush".encode(record.getEncoding())
out = Path("assets/props/FourthHallBrush.ttf")
out.parent.mkdir(exist_ok=True, parents=True)
tt.save(out)
print(out, hashlib.sha256(out.read_bytes()).hexdigest())
