"""Re-express sparse crop observations on a common 1000px image.
No survey coordinates, raw media, faces or text from private material.
"""

import json
from pathlib import Path


def normalise(crops, rows):
    result = {}
    for k, row in rows.items():
        result[k] = {}
        for (frame, span, x, y, w), point in zip(crops, row, strict=True):
            if not point:
                continue
            a, b = point
            result[k][str(frame)] = [
                round((x + a * (span / w)) / 3.84, 3),
                round((y + b * (span / w)) / 3.84, 3),
            ]
    return result


def landmarks():
    west = normalise(
        [(14, 2144, 426, 750, 1120), (305, 2340, 275, 782, 1060), (597, 2574, 0, 910, 1190)],
        {
            "NW": [(349, 556), (337, 607), None],
            "north low south": [(576, 460), (549, 505), None],
            "north high north": [(151, 331), (161, 372), None],
            "north high south": [(340, 275), (337, 311), None],
            "north return": [(15, 139), (46, 160), None],
            "return corner": [(130, 132), (152, 165), (111, 337)],
            "middle NW": [(637, 245), (611, 276), (704, 562)],
            "middle SW": [(762, 205), (726, 233), (868, 478)],
            "middle NE": [(349, 218), (346, 124), (379, 249)],
            "middle SE": [(413, 76), (428, 95), (493, 205)],
            "west join north": [(642, 338), (616, 360), None],
            "west join south": [(759, 292), (728, 313), None],
            "curve N": [(826, 393), (784, 424), None],
            "curve S": [(877, 369), (831, 400), None],
            "portal N": [(851, 416), (809, 440), None],
            "portal S": [(887, 397), (842, 424), None],
            "portal base": [(856, 497), (811, 508), None],
            "badge": [(407, 574), (390, 619), None],
            "landing": [(442, 517), (424, 570), None],
            "low exit": [(254, 330), (256, 368), None],
            "south NW": [(982, 184), (935, 210), (1160, 429)],
            "south SW": [(1095, 149), (1031, 174), None],
            "south NE": [(574, 47), (559, 66), (663, 156)],
            "south rear": [(872, 81), (823, 105), (1002, 231)],
            "turn": [(545, 85), (481, 65), (562, 156)],
            "tank corner": [(447, 30), (446, 55), (526, 138)],
            "bridge south": [None, (747, 250), (918, 438)],
            "bridge foot": [(340, 223), (356, 235), (406, 390)],
            "east turret": [None, (330, 109), (371, 216)],
            "stairs": [None, (298, 268), (320, 442)],
        },
    )
    # Higher resolution corner observations replace provisional crops.
    high = normalise(
        [(14, 1472, 413, 743, 1021)],
        {
            "middle NE": [(463, 136)],
            "middle SE": [(585, 109)],
            "south NE": [(775, 67)],
            "tank corner": [(609, 51)],
            "low exit": [(353, 457)],
            "bridge foot": [(478, 301)],
            "turn": [(654, 63)],
        },
    )
    for key, values in high.items():
        west[key].update(values)
    south = normalise(
        [(1199, 980, 676, 765, 912), (512, 1390, 0, 326, 1010)],
        {
            "blade head": [(591, 241), (156, 206)],
            "blade joint": [(592, 264), (158, 248)],
            "blade back": [(612, 233), (278, 192)],
            "blade shoe": [(597, 488), (217, 752)],
            "blade light": [(540, 264), (35, 248)],
            "blade head left": [(540, 243), (35, 205)],
            "tip": [(734, 270), (533, 290)],
            "tip back": [(748, 256), (610, 272)],
            "fourth sill": [(734, 381), (548, 503)],
            "right return": [(778, 279), (742, 317)],
            "right head": [(784, 196), (756, 178)],
            "edge plate": [(804, 254), (850, 293)],
            "north edge": [(811, 248), (866, 282)],
        },
    )
    # The top of the further stair is cropped or obscured in 0059.
    del south["right head"]["1199"]
    return {
        "source": "2024-10-29 / 0064 and 0059, 2024-10-27 / 0025, local architectural comparison only.",
        "west": west,
        "south": south,
    }


if __name__ == "__main__":
    Path("data/metadata/xincheng-study.json").write_text(
        json.dumps(landmarks(), indent=2, ensure_ascii=False) + "\n"
    )
