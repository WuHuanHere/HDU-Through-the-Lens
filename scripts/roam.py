"""Assemble and check the standalone daylight preview of the saved full campus.

The browser only reads the current page. This script runs from the project
root. Conversion uses numeric NPZs without pickle and a temporary rasterizer
compiled from the project's own C++ source. No .blend or photo is modified.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
import zlib
from collections import Counter
from html import escape
from pathlib import Path

import numpy as np
from produce_sky import ROOT, digest, save
from roam_ambient import FOLDER as LIGHTING
from roam_ambient import audit as check_lighting
from roam_ambient import layers as light_layers
from roam_film import signature, timeline
from roam_floor import ARBOUR, SCHOOL, lookup, read_layer
from roam_floor import check as check_ground
from roam_model import Scene, palette, unplanar
from roam_source import GEOMETRY_FILES, recipe
from roam_sun import LAYOUT, read_light
from roam_surfaces import audit as check_materials
from roam_surfaces import collect
from route_reader import STILLS, WALKS, checked_trails
from vine_paths import lines, sample, samples
from walk_edition import BASE, EDITION, INSTANCES, MESHES, MODEL, NAME, SCENE, V

META = Path("data/metadata")
POSITIONS = META / (V + "-positions.json")
MOVIE_SOURCE = META / (NAME + "-flight.json" if EDITION == 76 else "xiasha72-positions.json")
PAGE = Path(f"output/HDU-walk-{V}.html")
REPORT = META / (V + "-web.json")
REPLAY = META / "xiasha73-web-replay.json"
ORIGINAL = "e542a8ac23d6226b91d66ffd081ac89babfead2f634ea7f5db92d86b1fd5842d"
PLATES = BASE / "day"
ROAM_FILES = [
    *GEOMETRY_FILES,
    "scripts/roam.py",
    "scripts/roam_film.py",
    "scripts/campus_edit.py",
    "scripts/flight_edit.py",
    "scripts/roam_surfaces.py",
    "scripts/finish_maps.py",
    "scripts/navigate.py",
    "scripts/route_reader.py",
    "scripts/vine_paths.py",
    "docs/roam.html",
    "docs/roam_input.js",
    "docs/roam_atlas.js",
    "docs/roam_gl.js",
    "docs/roam_shader.js",
]
PLACES = {
    "ArrivalWalk": "南门 · 步行入校",
    "Gateway": "南门 · 长虹揽月",
    "Truss": "南门 · 桁架下",
    "Lake": "月雅湖 · 对岸",
    "Tower": "门塔与湖岸",
    "Windows": "信义楼 · 窗间",
    "UnderSouth": "信仁楼 · 廊下",
    "GardenBank": "花园 · 浅渠",
    "Square": "问鼎广场",
    "Bronze": "三省问天 · 近观",
    "ThirdSouth": "信礼楼 · 南翼",
    "Xinzhi": "信智楼",
    "EastGate": "东教学区 · 下穿",
    "EastNine": "东教学区 · 九教",
    "EastBack": "东教学区 · 求新楼北面（十一教）",
    "SixEast": "信诚楼 · 东侧",
    "StudySeat": "图书馆前 · 林下",
    "GardenReaders": "自习园 · 俯瞰",
    "Library": "图书馆 · 树下",
    "WinterLibrary": "图书馆 · 主楼",
    "QuietDoor": "图书馆 · 入门",
    "LibraryType": "图书馆 · 题字",
    "ClinicBoard": "校医院",
    "Gym": "体育馆",
    "Swim": "游泳健身中心",
    "TrackBend": "田径场 · 弯道",
    "Field": "草场 · 看台",
    "Residence": "文一苑",
    "CanteenBack": "食堂一侧",
    "VineGate": "藤廊 · 西口",
    "VineInside": "藤廊 · 廊内",
    "VineSouth": "藤廊 · 木路",
    "VineEast": "藤廊 · 题刻",
    "VineNorthEast": "藤廊 · 树行",
    "VinePlatform": "藤廊 · 平台",
    "VineScript": "藤廊寄梦 · 石刻",
    "VineRows": "藤廊 · 鸟瞰",
    "GReverse": "东侧研究生区 · 自北向南",
    "Cover": "校门上空",
    "FromNorth": "中轴线 · 回望南门",
}
if EDITION == 76:
    ROAM_FILES += ["scripts/axis_edit.py"]
if EDITION in (74, 76):
    import roam_steps

    ROAM_FILES += [
        "scripts/roam_steps.py",
        "scripts/roam_steps.cpp",
        "docs/roam_steps.js",
        "docs/roam_step_eye.js",
    ]
    PLACES.update(
        {
            "StepsWalk": "图书馆 · 从广场上台阶",
            "StudySouth": "图书馆 · 南立面",
            "ShallowArc": "图书馆 · 扇阶",
            "BronzeHand": "图书馆 · 檐下",
            "GlassEye": "图书馆 · 圆窗",
            "EyeReturn": "图书馆 · 东侧仰望",
            "UnderPorch": "图书馆 · 第二跑",
            "BetweenClasses": "图书馆 · 课间",
            "EastLine": "东南林带 · 树梢",
        }
    )
if EDITION == 76:
    import axis_locations

    ROAM_FILES.append("scripts/axis_locations.py")
    PLACES = axis_locations.catalogue(PLACES)


def parse(path):
    return json.loads(Path(path).read_text())


def surface_shaders(edition):
    """Use eye-relative derivatives in the 74 viewer and keep 73 reproducible.

    At the library the ordinate is 537 m. A pixel at the door may be
    only 0.2 mm wide. Differentiating an interpolated absolute position
    there quantizes the inferred normal and produces stripes on glass.
    Subtract at each vertex, before interpolation. Retain the unmodified
    world coordinate for material placement and the shadow projection.
    """
    text = Path("docs/roam_shader.js").read_text()
    if edition == 73:
        return text
    assert edition in (74, 76)
    # The depth pass has no eye of its own and needs no normal. Its unused
    # interpolator is removed by the linker. Eye, motion and reflected
    # passes already set the matching high-precision `eye` uniform.
    for before, after, count in (
        ("out vec3 world;", "out vec3 world;\nuniform vec3 eye;\nout vec3 eyeRay;", 1),
        ("    gl_Position=clip*", "    eyeRay=world-eye;\n    gl_Position=clip*", 1),
        ("in vec3 world;", "in vec3 world;\nin vec3 eyeRay;", 4),
        ("vec3 ray=world-eye;", "vec3 ray=eyeRay;", 3),
        ("dFdx(world)", "dFdx(eyeRay)", 3),
        ("dFdy(world)", "dFdy(eyeRay)", 3),
    ):
        assert text.count(before) == count, before
        text = text.replace(before, after)
    return text


def header(model, info):
    with np.load(model, allow_pickle=False) as archive:
        md = json.loads(archive["manifest"].tobytes())
        assert info["format"] == "planes-1"
        positions = parse(POSITIONS)
        cams = md["cameras"]
        if EDITION in (74, 76):
            # The only additional free walking start. The other places are
            # actual fixed cameras from the two saved Blender projects.
            assert "StepsWalk" not in cams
            cams["StepsWalk"] = list(roam_steps.FRONT)
        assert info["name"] == md["revision"] == NAME and md["frame"] == 57464
        assert (
            info["sha256"] == md["sha256"] == positions["scene_sha256"] == digest(SCENE)
        )
        assert positions["walks"] == checked_trails(V, md["sha256"])
        info["film"] = timeline(parse(MOVIE_SOURCE), positions)
        assert set(PLACES).issubset(cams), set(PLACES).difference(cams)
        assert (
            len(md["geometry"]) == info["counts"]["source_meshes"]
            and md["instances"] == info["counts"]["source_instances"]
        )
        info["sun"] = md["sun"]
        # Geometry encodes only slot IDs. Rebuild the display palette so a
        # material-only iteration never changes positions or decimation.
        info["colors"] = palette(md["materials"])[0]
        info["places"] = [
            {"key": k, "label": label, "camera": cams[k]} for k, label in PLACES.items()
        ]
        if EDITION == 76:
            for place in info["places"]:
                place["region"] = axis_locations.GROUPS[place["key"]]
        for key in PLACES:
            x, y, z, yaw, pitch, lens = cams[key]
            assert (
                SCHOOL[0] <= x < SCHOOL[0] + SCHOOL[2]
                and SCHOOL[1] <= y < SCHOOL[1] + SCHOOL[3]
                and 0.68 <= z <= 350
                and -84 <= pitch <= 84
                and np.isfinite(yaw)
                and lens > 0
            ), (key, cams[key])
        info["walks"] = {}
        for key, rows in positions["walks"].items():
            start = WALKS[key][2]
            assert cams[key][:2] == [start, start + len(rows) - 1]
            pitch = archive["pitch_" + key]
            assert np.all(np.isfinite(pitch)) and np.abs(pitch).max() < 80
            encoded = np.diff(
                np.rint(pitch.astype("f8") * 1000).astype("i4"), prepend=0
            ).tolist()
            info["walks"][key] = {
                "start": start,
                "delta": rows,
                "pitch": encoded,
                "stops": list(STILLS[key].items()),
                "lens": cams[key][2],
            }


def plan(edition=EDITION):
    """Project only the same approved inventory as the review book."""
    import csv

    import shapely as sh
    from revisions import apply
    from shapely.geometry import box
    from site_data import fitted, read
    from sky_book import curve, rings
    from vine_alley import Verge

    snapshot = list(read())
    blocks = fitted(snapshot)
    apply(blocks, edition)
    site = next(f.g for f in snapshot if f.uid == "r9347156")
    bounds = box(-480, -108, 2260, 1004)
    with (META / f"buildings-xiasha{edition}.csv").open() as file:
        ledger = {t["osm"]: t for t in csv.DictReader(file) if t["parcel"] != "周边"}
    assert len(ledger) == 94
    parts = ['<g class="site"><path d="' + rings(site) + '"/></g>']
    for f in snapshot:
        if not f.g.intersects(bounds):
            continue
        if f["natural"] == "water" and f.g.geom_type in ("Polygon", "MultiPolygon"):
            parts.append('<path class="water" d="' + rings(f.g.simplify(0.7)) + '"/>')
        if f["highway"] and f.g.geom_type == "LineString":
            parts.append(
                '<path class="road" d="' + curve(f.g.simplify(0.7).coords) + '"/>'
            )
    for f, descriptor in blocks:
        if descriptor["building_type"] == "context":
            continue
        rec = ledger.pop(f.uid)
        title = escape(rec["label"] or rec["parcel"])
        parts.append(
            f'<path class="roof" d="{rings(f.g)}"><title>{title}</title></path>'
        )
    assert not ledger
    avenue = Verge(snapshot)
    arcade = avenue.approach
    parts.append('<g class="arbour">')
    for fill, areas in (
        ("#aebbae", [avenue.walk]),
        ("#bd9369", [arcade.board, arcade.upper, arcade.east_join, *arcade.links]),
        ("#e9e1c4", [arcade.entrance, *arcade.treads]),
        ("#63775a", [arcade.main, arcade.arm]),
    ):
        shape = sh.union_all(areas)
        if fill != "#aebbae":
            shape = arcade.transform(shape)
        parts.append(f'<path fill="{fill}" d="{rings(shape)}"/>')
    for x, y in arcade.tables:
        u, v = arcade.world(x, y)
        parts.append(
            f'<rect x="{u - 0.7:.2f}" y="{-v - 0.8:.2f}" width="1.4" height="1.6" fill="#734838"/>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def reflectors(model, ground):
    """Check the actual lake surface, then identify potential viewing areas.

    A cell is only used to avoid an extra pass far away from water. The
    final extent still comes from projecting the actual triangles.
    """
    with np.load(model, allow_pickle=False) as z:
        md = json.loads(z["manifest"].tobytes())
        (j,) = [
            i
            for i, g in enumerate(md["geometry"])
            if g["name"] == "月雅湖 · 水池及河渠"
        ]
        poses = z["instances"]
        (pose,) = poses[poses[:, 0] == j, 1:].reshape(-1, 3, 4)
        xyz = z[f"v{j}"] @ pose[:, :3].T + pose[:, 3]
        lake = [
            i
            for i, row in enumerate(md["materials"])
            if row["name"] in {"lake", "pond"}
        ]
        heights = xyz[z[f"t{j}"][np.isin(z[f"m{j}"], lake)], 2]
        top = float(heights.max())
        assert abs(top + 0.326) < 0.0001
        surfaces = int(np.count_nonzero(heights.min(axis=1) >= top - 0.0001))
        assert surfaces > 4000
    grid, _, layers = ground
    span = 8
    step = span * grid["res"]
    active = []
    starts = np.arange(0, grid["w"], step)
    for row in range(0, grid["h"], step):
        wet = (layers[row : row + step] == 254).any(axis=0)
        ids = np.flatnonzero(np.logical_or.reduceat(wet, starts))
        for i in ids:
            active.extend(
                [
                    grid["x"] + int(i) * span + span // 2,
                    grid["y"] + row // grid["res"] + span // 2,
                ]
            )
    assert active and len(active) % 2 == 0
    return {"height": round(top, 5), "faces": surfaces, "step": span, "cells": active}


def mesh_packet(text, entry, palette_size):
    """Decode every position, material, triangle index and pose and compare
    with the original bytes before compression. No reliance on pixel counts.
    """
    size, rows, expected = entry
    assert 0 < size < 64 * 1024 * 1024
    obj = zlib.decompressobj()
    body = obj.decompress(base64.b64decode(text.strip(), validate=True), size + 1)
    assert obj.eof and not obj.unused_data and len(body) == size
    sha = hashlib.sha256()
    offset = 0
    counts = Counter(raw_bytes=size, groups=len(rows))
    for nv, lods, n, origin, step, center, r, layer in rows:
        assert (
            nv > 0
            and len(lods) == 5
            and lods == sorted(lods, reverse=True)
            and lods[-1] >= 0
        )
        assert n >= 0 and -1 <= layer < 9 and (layer < 0 or n)
        assert (
            r > 0 and min(step) > 0 and np.isfinite([*origin, *step, *center, r]).all()
        )
        vertices, offset = unplanar(body, offset, nv, 4, "<u2")
        assert vertices[:, 3].max() < palette_size
        indices, offset = unplanar(
            body, offset, lods[0], 3, "<u2" if nv < 65536 else "<u4"
        )
        assert indices.max() < nv
        for a in (vertices, indices):
            sha.update(memoryview(a).cast("B"))
        if offset % 4:
            assert body[offset : offset + 2] == bytes(2)
            offset += 2
        if n:
            poses = np.frombuffer(body, dtype="<f4", count=n * 12, offset=offset)
            assert np.isfinite(poses).all()
            sha.update(memoryview(poses).cast("B"))
            offset += poses.nbytes
        counts.update(vertices=nv, triangles=lods[0])
    assert len(body) == offset and sha.hexdigest() == expected
    return counts


def ground_audit(floor, deck):
    meta = parse(META / (V + "-vine.json"))
    with np.load("scratch/" + V + ".npz", allow_pickle=False) as z:
        data = json.loads(z["manifest"].tobytes())["wenyi_bays"]
    probes = list(samples(data))
    observed = Counter(r[0] for r in probes)
    assert dict(observed) == meta["lanes"]
    xyz = np.array([row[1:] for row in probes])
    xy = xyz[:, :2]
    foot = lookup(xy, floor, deck)
    assert (foot < 253).all(), [probes[i] for i in np.flatnonzero(foot >= 253)[:6]]
    err = np.abs(foot * 0.01 - xyz[:, 2])
    assert err.max() < 0.050, probes[np.argmax(err)]
    # Independently traverse the entire centre of each tread and each
    # walkway with a spacing smaller than half a fine cell. Two separately
    # enumerated treads are not a jump from the top to the bottom of a flight.
    contiguous = 0
    maximum = 0
    for name, p, q in lines(data):
        path = np.array(list(sample(p, q, pace=0.014)))[2::5, :2]
        z = lookup(path, floor, deck)
        assert (z < 253).all(), (name, path[z >= 253][:4])
        changes = np.abs(np.diff(z.astype("i2")))
        peak = int(changes.max(initial=0))
        assert peak <= 32, (name, peak)
        contiguous += len(path)
        maximum = max(maximum, peak)
    return {
        "routes": len(observed),
        "tracks": len(probes),
        "max_ground_difference_mm": round(1000 * float(err.max()), 2),
        "center_blocked": int((foot[2::5] >= 253).sum()),
        "blocked": int((foot >= 253).sum()),
        "continuous_checks": contiguous,
        "largest_step_cm": maximum,
        "water_cells": int(np.count_nonzero(floor[2] == 254)),
        "solid_cells": int(np.count_nonzero(floor[2] == 255)),
    }


def compile_model(dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(
            f"Use a fresh scratch subdirectory for the geometry: {dest}"
        )
    with tempfile.TemporaryDirectory(dir=BASE, prefix="building-") as stage:
        stage = Path(stage)
        lib = stage / "raster.so"
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                "scripts/roam_floor.cpp",
                "scripts/roam_sun.cpp",
                "-o",
                lib,
            ],
            check=True,
        )
        source = recipe()
        with np.load(MODEL, allow_pickle=False) as z:
            meta = json.loads(z["manifest"].tobytes())
            assert (
                meta["revision"] == NAME
                and meta["sha256"] == digest(SCENE)
                and meta["frame"] == 57464
            )
            Scene(stage / "model", z, lib).go()
        assert source == recipe()
        save(stage / "model" / "geometry.json", source)
        (stage / "model").rename(dest)


def assemble(folder, target, light=LIGHTING):
    source = parse(folder / "geometry.json")
    assert source == recipe(), (
        "Capture or geometry recipe changed. Rebuild in a fresh folder."
    )
    info = parse(folder / "view.json")
    header(MODEL, info)
    floor = read_layer(folder, "floor", SCHOOL)
    deck = read_layer(folder, "deck", ARBOUR)
    info["floor"], terrain, _ = floor
    info["deck"], timber, _ = deck
    trail = check_ground(floor, deck, POSITIONS)
    assert set(trail) == {"west", "east", "vine"} and all(
        q[-1] == 0 for q in trail.values()
    )
    ground = ground_audit(floor, deck)
    info["water"] = reflectors(MODEL, floor)
    del floor, deck, _
    info["distant"], depth = read_light(folder, info["sun"])
    info["contact"], receivers = light_layers(light, source["capture"])
    assert info["sun"] == info["contact"]["campus"]["ray"]
    info["surfaces"], swatches = collect()
    extensions = dict.fromkeys(
        ("SOUTH_STEPS", "GROUND_RANGE", "STEP_RANGE", "READ_STEPS", "STEP_EYE"), ""
    )
    if EDITION in (74, 76):
        stair, payload = roam_steps.read(source["capture"])
        info["approach"] = {**stair, "encoded": payload}
        extensions.update(
            SOUTH_STEPS=Path("docs/roam_steps.js").read_text(),
            STEP_EYE=Path("docs/roam_step_eye.js").read_text(),
            GROUND_RANGE=" && at<=255",
            STEP_RANGE=" && target<=255",
            READ_STEPS=(
                "const g=data.approach; g.grid=new Uint8Array(await inflate(g.encoded,g.w*g.h));"
                "delete g.encoded;\n    "
            ),
        )
    template = Path("docs/roam.html").read_text()
    controls = Path("docs/roam_input.js").read_text()
    if EDITION == 76:
        # Resolve links before expanding binary payloads. Keep the output
        # path separate from the file names embedded in the document.
        for link, replacement in [
            ("HDU-Through-the-Lens.html", "HDU-axis-xiasha76.html"),
            ("HDU-360-xiasha72.html", "HDU-review-xiasha76.html#walk"),
            ("打开第 72 版渲染全景", "打开第 76 版校园手册"),
            ("72 版全景", "76 版校园手册"),
        ]:
            assert link in template
            template = template.replace(link, replacement)
            controls = controls.replace(link, replacement)
    one, two = template.split("@BUNDLES@")
    one = (
        one.replace("@SHADERS@", surface_shaders(EDITION))
        .replace("@VIEW@", Path("docs/roam_gl.js").read_text())
        .replace(
            "@DATA@",
            json.dumps(
                info, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ).replace("<", "\\u003c"),
        )
        .replace("@FLOOR@", terrain)
        .replace("@DECK@", timber)
        .replace("@SUN@", depth)
    )
    if "@SITE@" in one:
        one = one.replace("@SITE@", plan())
    two = two.replace("@INPUT@", controls)
    two = two.replace("@ATLAS@", Path("docs/roam_atlas.js").read_text())
    for key, code in extensions.items():
        hook = "/*@" + key + "@*/"
        assert two.count(hook) == 1
        two = two.replace(hook, code)
    one = one.replace("@EDITION@", str(EDITION))
    two = two.replace("@EDITION@", str(EDITION))
    assert not re.search(r"@[A-Z]+@", one + two)
    counts = Counter()
    with target.open("x", encoding="utf8") as f:
        f.write(one)
        for name, packet in zip(info["contact"]["regions"], receivers, strict=True):
            f.write(
                f'<script type="application/octet-stream" id="lit-{name}">'
                + packet
                + "</script>\n"
            )
        for field in swatches:
            f.write(
                '<script type="application/octet-stream" class="grain">'
                + field
                + "</script>\n"
            )
        with (folder / "base.txt").open() as stream:
            for packet, spec in zip(stream, info["bundles"], strict=True):
                counts.update(mesh_packet(packet, spec, len(info["colors"]) // 4))
                f.write(
                    '<script type="application/octet-stream" class="packet">'
                    + packet.strip()
                    + "</script>\n"
                )
        f.write(two)
    assert all(info["counts"][k] == v for k, v in counts.items())
    result = {
        "edition": V,
        "frame": 57464,
        "capture": source["capture"],
        "scene_sha256": info["sha256"],
        "paths_sha256": digest(POSITIONS),
        "flight": {
            "film_source": digest(MOVIE_SOURCE),
            "view_signature": signature(info["film"]["frames"]),
            "frames": len(info["film"]["frames"]),
            "horizontal_sensor_mm": 36,
        },
        "step_samples": trail,
        "ground": ground,
        "layers": [info["floor"], info["deck"]],
        "surfaces": info["surfaces"],
        "sun": info["distant"],
        "contact": info["contact"],
        "reflection": {k: info["water"][k] for k in ("height", "faces", "step")},
        "presets": list(PLACES),
        "counts": info["counts"],
        "packets": len(info["bundles"]),
        "script_sha256": {p: digest(p) for p in ROAM_FILES},
        "page_sha256": digest(target),
        "page_bytes": target.stat().st_size,
        "limits": "Static daytime derivative. Guided paths are sampled from Blender. The low-level grid approximates walkable ground, not interiors, safety or accessibility. Camera settings never write back to the scene.",
    }
    if EDITION in (74, 76):
        result["approach"] = stair
    print("VERIFIED HTML", target, result["page_bytes"], counts, ground, flush=True)
    return result


def same_publication(old, new):
    """The first 73 publication stays untouched. Compare the complete page,
    allowing only the two embedded tables of build-time hashes to change.
    No mesh, layer, shader, HTML element or JavaScript may have changed.
    """
    assert EDITION == 73 and digest(REPORT) == ORIGINAL
    assert (
        digest(PAGE) == old["page_sha256"] and PAGE.stat().st_size == old["page_bytes"]
    )
    assert (
        old["contact"]["source"].keys() | {"scripts/walk_edition.py"}
        == new["contact"]["source"].keys()
    )
    assert (
        old["script_sha256"].keys() | {"scripts/walk_edition.py"}
        == new["script_sha256"].keys()
    )
    allowed = {
        "contact": {**old["contact"], "source": new["contact"]["source"]},
        "surfaces": {**old["surfaces"], "packing": new["surfaces"]["packing"]},
    }
    assert new == {
        **old,
        **allowed,
        "script_sha256": new["script_sha256"],
        "page_sha256": new["page_sha256"],
        "page_bytes": new["page_bytes"],
    }

    def encoded(obj):
        return json.dumps(
            obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()

    page = PAGE.read_bytes()
    for key in ("contact", "surfaces"):
        before = encoded(old[key])
        assert page.count(before) == 1
        page = page.replace(before, encoded(allowed[key]), 1)
    assert (
        len(page) == new["page_bytes"]
        and hashlib.sha256(page).hexdigest() == new["page_sha256"]
    )


def verify(page=PAGE, report=REPORT):
    original = doc = parse(report)
    if (
        page == PAGE
        and report == REPORT
        and EDITION == 73
        and digest(report) == ORIGINAL
    ):
        doc = parse(REPLAY)
        same_publication(original, doc)
    assert (
        doc["edition"] == V and doc["frame"] == 57464 and doc["presets"] == list(PLACES)
    )
    assert doc["scene_sha256"] == digest(SCENE) and doc["paths_sha256"] == digest(
        POSITIONS
    )
    assert (
        original["page_sha256"] == digest(page)
        and original["page_bytes"] == page.stat().st_size
    )
    assert doc["script_sha256"] == {p: digest(p) for p in ROAM_FILES}
    assert doc["capture"]["arrays"] == 3 * doc["counts"]["source_meshes"] + 4
    assert re.fullmatch(r"[0-9a-f]{64}", doc["capture"]["arrays_sha256"])
    check_materials(doc["surfaces"])
    check_lighting(doc["contact"], doc["capture"])
    if EDITION in (74, 76):
        roam_steps.verify(doc["approach"], doc["capture"])
    flight = timeline(parse(MOVIE_SOURCE), parse(POSITIONS))
    assert doc["flight"] == {
        "film_source": digest(MOVIE_SOURCE),
        "view_signature": signature(flight["frames"]),
        "frames": 2304,
        "horizontal_sensor_mm": 36,
    }
    assert doc["ground"]["center_blocked"] == 0 and doc["ground"]["routes"] == 20
    audit = doc["ground"]
    assert audit["tracks"] == 12640 and audit["blocked"] == 0
    assert audit["max_ground_difference_mm"] < 50 and audit["largest_step_cm"] <= 32
    assert audit["continuous_checks"] > 16000
    assert audit["water_cells"] > 1_000_000 and audit["solid_cells"] > 1_000_000
    assert (
        doc["counts"]["lattice_members"] == 2964
        and doc["counts"]["lattice_instances"] == 1
    )
    assert doc["sun"]["layout"] == LAYOUT and min(doc["sun"]["occupied"]) > 1000
    assert doc["reflection"]["height"] == -0.326 and doc["reflection"]["faces"] > 4000
    assert [
        len(doc["presets"]),
        doc["counts"]["source_instances"],
        doc["counts"]["source_meshes"],
    ] == [{73: 40, 74: 49, 76: 83}[EDITION], INSTANCES, MESHES]
    assert {k: v[0] for k, v in doc["step_samples"].items()} == {
        "east": 23553,
        "west": 21716,
        "vine": 96,
    }
    assert doc["packets"] > 1 and doc["counts"]["triangles"] > 0
    assert all(not v[-1] for v in doc["step_samples"].values())
    print("OFFLINE MODEL OK", page, original["packets"], original["page_sha256"])
    return original


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "stage", choices=["build", "preview", "export", "verify", "replay"]
    )
    cli.add_argument("--folder", type=str, default=PLATES.name)
    cli.add_argument("--lighting", type=str, default=LIGHTING.name)
    opt = cli.parse_args()
    assert (
        all(
            re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,29}", x)
            for x in (opt.folder, opt.lighting)
        )
        and Path.cwd() == ROOT
    )
    folder = BASE / opt.folder
    light = BASE / opt.lighting
    if not __debug__ or folder.is_symlink() or light.is_symlink():
        raise SystemExit("Run from project root with checks enabled")
    if opt.stage == "build":
        compile_model(folder)
    elif opt.stage == "replay":
        assert EDITION == 73 and digest(REPORT) == ORIGINAL
        candidate = verify(folder / "walk.html", folder / "check.json")
        same_publication(parse(REPORT), candidate)
        if REPLAY.exists():
            assert parse(REPLAY) == candidate
        else:
            save(REPLAY, candidate)
        print("SAME 73 MODEL AND VIEWER", digest(REPLAY))
        verify()
    elif opt.stage == "verify":
        verify()
    else:
        portable = opt.stage == "export"
        page, report = (
            (PAGE, REPORT)
            if portable
            else (folder / "walk.html", folder / "check.json")
        )
        if portable and (page.exists() or report.exists()):
            raise FileExistsError(
                "Retain verified copy. Export in a fresh project directory."
            )
        with tempfile.TemporaryDirectory(dir=page.parent) as stage:
            out = Path(stage) / "page"
            doc = assemble(folder, out, light)
            out.replace(page)
        save(report, doc)
        verify(page, report)


if __name__ == "__main__":
    main()
