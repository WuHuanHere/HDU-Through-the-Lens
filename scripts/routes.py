"""West branch, entirely along connected source lines. No invented link across the break south of the track."""

import json
from pathlib import Path

import numpy as np
from mesh import Kit
from site_data import read
from walk import save

anchors = [
    (5, 3),
    (3, 22),
    (34, 77),
    (2, 124),
    (2, 157),
    (32, 160),
    (32, 228),
    (32, 284),
    (37, 327),
    (32, 356),
    (33, 510),
    (4, 510),
    (-95, 524),
    (-213, 526),
    (-216, 593),
    (-133, 620),
    (-132, 686),
    (-136, 723),
    (-198, 724),
    (-222, 758),
    (-232, 758),
    (-233, 699),
    (-261, 656),
]


def save_index(name, first, out):
    raw = json.loads(Path("scratch/" + name + "-walk.json").read_text())
    route = raw.pop("route")
    raw.update(
        source="© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright",
        first_frame=first,
        last_frame=first - 1 + route[-1][0],
    )
    assert raw["simple"]
    Path("data/metadata/" + out + ".json").write_text(
        json.dumps(raw, indent=2, ensure_ascii=False) + "\n"
    )
    return route


def build(name):
    state = Kit()
    with np.load("scratch/" + name + ".npz", allow_pickle=False) as npz:
        state.info = json.loads(npz["manifest"].tobytes())
    save_index(name, 1101, "walk")
    save(list(read()), state, name + "-west", anchors)
    route = save_index(name + "-west", 26001, "west")
    # Slowly turn the head toward landmarks while retaining the trajectory.
    xy = np.array([p[1][:2] for p in route])
    yaw = np.array([p[2] for p in route])
    for point, gaze, width in [
        ((34, 64), (106, 34), 11),
        ((37, 317), (3, 320), 14),
        ((6, 510), (3, 551), 14),
        ((-208, 527), (-308, 526), 17),
        ((-134, 675), (-163, 688), 15),
        ((-232, 734), (-314, 757), 25),
    ]:
        u = np.argmin(np.linalg.norm(xy - np.array(point), axis=1))
        delta = np.array(gaze) - xy
        desired = np.arctan2(delta[:, 1], delta[:, 0]) - np.pi / 2
        angle = (desired - yaw + np.pi) % (2 * np.pi) - np.pi
        # Clamp the look rotation to keep facing forward at corners.
        weight = np.exp(-(((np.arange(len(yaw)) - u) / width) ** 2))
        if abs(angle[u]) > 2.6:
            continue
        signed = np.unwrap(angle)
        signed += angle[u] - signed[u]
        yaw += np.clip(signed, -1.39, 1.39) * weight
    library = np.exp(-(((xy[:, 0] - 6) / 15) ** 2 + ((xy[:, 1] - 510) / 5.6) ** 2))
    pitch = 0.045 + 0.603 * library
    for row, v, h in zip(route, yaw, pitch):
        row[2] = round(float(v), 6)
        row.append(float(h))
    print(
        "Max turn, deg/s",
        np.max(np.abs(np.diff(yaw) / np.diff([r[0] for r in route]))) * 24 * 180 / np.pi,
    )
    Path("scratch/" + name + "-west-camera.json").write_text(json.dumps(route))


if __name__ == "__main__":
    import sys

    build(sys.argv[1])
