"""Time in frames. Each cut defines its own lens path but uses the same meshes."""

# title, weather, duration, focal length, camera position and gaze at start, camera position and gaze at end
takes = [
    ("01 Arrival", "dawn", 60, 26, (-12, -49, 3.6), (8, 6, 10), (-9, -45, 4.1), (9, 7, 10)),
    ("02 Across campus", "sun", 60, 39, (11, -192, 88), (4, 152, 15), (-1, -166, 79), (4, 157, 10)),
    ("03 Walk", "sun", 144, 27, (3, -11.7, 1.7), (2, 45, 9.1), (3, -2.6, 1.7), (2, 51, 5.9)),
    ("04 Red brick", "sun", 36, 52, (-34.7, 116, 4), (-76, 147, 11), (-37, 116, 4.2), (-79, 147, 11)),
    ("05 Three pillars", "after", 48, 37, (6, 257, 2.1), (3, 320, 7.7), (2, 258, 2.3), (3, 319, 7.5)),
    ("06 Reading", "after", 48, 27, (13, 436, 2.1), (4, 534, 24), (9, 439, 2.3), (3, 534, 24)),
    ("06b Arena", "sun", 48, 23, (-201, 525, 2.5), (-310, 529, 14), (-205, 529, 2.9), (-310, 529, 14)),
    ("07 Track", "sun", 36, 30, (-277, 691, 6.6), (-334, 759, 4), (-272, 695, 6.4), (-332, 758, 4)),
    (
        "08 Vine shade",
        "sun",
        48,
        37,
        (-65, 779.95, 1.45),
        (-29, 779.44, 1.9),
        (-62, 779.91, 1.45),
        (-29, 779.44, 1.86),
    ),
    (
        "09 Residence",
        "sun",
        36,
        32,
        (95, 797.64, 2.1),
        (76, 838, 6.4),
        (94.9, 800, 2.25),
        (76, 838, 6.8),
    ),
    ("10 A last class", "dusk", 48, 44, (17, 568, 98), (2, 205, -23), (8, 561, 96), (2, 202, -24)),
    ("11 Reflection", "blue", 60, 39, (124, 40, 1.5), (8, 4, 10), (125, 36, 1.5), (8, 4, 10)),
    ("12 Night", "night", 96, 32, (-12, -65, 7), (4, 15, 10), (-15, -72, 8.6), (4, 14, 9.9)),
]


def cuts():
    frame = 1
    for title, key, frames, lens, p, a, q, b in takes:
        yield title, key, frame, frame + frames - 1, lens, p, a, q, b
        frame += frames


total = sum(t[2] for t in takes)
