"""SC glyph subset for geometric signage. Use freely licensed Noto and rename the subset."""

import json
import os
import sys

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont

with np.load("scratch/" + sys.argv[1] + ".npz", allow_pickle=False) as kit:
    data = json.loads(kit["manifest"].tobytes())
    chars = "".join(a[1] for a in data["text"])
font = os.getenv("HDU_FONT", "/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc")
if data.get("edition", 0) >= 14:
    font = os.getenv("HDU_SANS_FONT", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc")
tt = TTFont(font, fontNumber=int(os.getenv("HDU_FONT_INDEX", "2")))
s = subset.Subsetter()
s.populate(text=chars + " ")
s.subset(tt)
for record in tt["name"].names:
    if record.nameID in (1, 3, 4, 6, 16):
        record.string = "XiashaSignSubset".encode(record.getEncoding())
tt["CFF "].cff.fontNames[0] = "XiashaSignSubset"
tt.save("scratch/signs.otf")
