"""Roof and stair observations in three local 2024 crops. Upper-left xy, normalised
back to the uncropped 1000-pixel wide raster. Labels are hypotheses."""

import json
from pathlib import Path

coords = {
    # synchronized clicks in three frame crops
    "12 main": ((143, 194), (140, 186), (148, 161)),
    "12 wing": ((447, 165), (490, 164), (530, 143)),
    "12 badge": (None, (130, 242), (138, 222)),
    "10 west": ((496, 210), (373, 230), (400, 198)),
    "10 turn": ((567, 215), (422, 236), (455, 204)),
    "10 east": ((837, 187), (808, 202), (875, 173)),
    "10 disk": (None, (389, 314), (419, 290)),
    "10 lip": ((614, 241), (480, 265), (516, 236)),
    "10 mid": ((708, 250), (552, 280), (596, 250)),
    "10 bottom": ((707, 300), (552, 333), (596, 310)),
    "10 SE": ((922, 216), (882, 235), (956, 207)),
    "10 tower": ((872, 168), (900, 180), (976, 153)),
    "10 head": ((938, 170), (966, 188), (1047, 157)),
    "10 outer": ((946, 188), (966, 206), (1046, 180)),
    "10 edge": ((1075, 193), (1099, 218), (1191, 188)),
    "10 E": ((1193, 173), (1303, 200), (1415, 170)),
    "12 lift": ((639, 128), (710, 121), (769, 97)),
    "12 lift W": ((587, 123), (666, 118), (723, 93)),
    "11 lift": ((859, 114), (1003, 103), (1089, 77)),
    "11 east": ((1073, 113), (1326, 104), (1450, 87)),
    "9 front": ((1235, 165), (1370, 192), (1484, 160)),
    "9 tower": ((1169, 137), (1367, 150), (1482, 124)),
}
views = {560014: [685, 0, 1920, 1590], 570014: [1280, 400, 2048, 1600], 570515: [1320, 393, 1840, 1600]}


def survey():
    result = {}
    for name, values in coords.items():
        row = {}
        for (frame, (x, y, w, t)), pair in zip(views.items(), values):
            if pair:
                row[str(frame)] = [round((d + v * w / t) / 3.84, 4) for d, v in zip((x, y), pair)]
        result[name] = row
    return result


if __name__ == "__main__":
    Path("data/metadata/east-study.json").write_text(json.dumps(survey(), indent=2) + "\n")
