"""Validate persisted check results for a particular studio edition; never modify a .blend."""

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image
from reel import cuts


def digest(file):
    with file.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def verify_sky(v, read, folder):
    """Tie each reopened edit to the file actually inspected and to its independent views."""
    from campus_edit import FPS, LAUNCH, TOTAL, edit, samples

    if v == "xiasha76":
        from axis_edit import edit
    planned = list(edit())
    calendar = planned[12]
    records = []
    for rev in (v, v + "-explore"):
        audit = read(rev + "-flight")
        assert audit["scene_sha256"] == digest(Path("scenes", rev + ".blend")), rev
        if v == "xiasha76":
            axis = read(rev + "-axis")
            assert axis["scene_sha256"] == audit["scene_sha256"] and axis["revision"] == rev
            assert axis["section"] == calendar["section"] and axis["gate_frame"] == 57237
            assert axis["clearance"]["samples"] == 1533
            assert axis["clearance"]["min_static_clearance_bound_m"] > .52
            assert abs(axis["length_m"] - audit["shots"][12]["distance_m"]) < .001
        if int(v[6:]) >= 74:
            porch = read(rev + "-porch")
            assert porch["revision"] == rev and porch["scene_sha256"] == audit["scene_sha256"]
            assert not porch["issues"] and len(porch["lights"]) == 4
            assert len(porch["risers_and_range_m"]) == 10
            assert all(row[1] == 26 for row in porch["risers_and_range_m"])
            assert porch["tests"]["floor"] == porch["tests"]["free"] == 1790
            assert porch["tests"]["plaza"] == 398
            assert len(porch["visitors"]) == 6 and porch["tests"]["stance"] == 12
            assert porch["tests"]["reveal"] == 4
            gallery = porch["gallery"]
            assert gallery["arc_uv_loops"] > 8000 and gallery["max_uv_error_m"] < 0.00002
            assert gallery["rooms"] == 18 and gallery["lit"] == 13
            assert gallery["fixtures"] == {"shelf": 63, "porch": 21, "foyer": 5}
            assert porch["tests"]["diffuser"] == 267 and porch["tests"]["coping"] == 237
            assert all(a["cloth_checks"] == 9 for a in porch["visitors"].values())
        if int(v[6:]) >= 73:
            vine = read(rev + "-vine")
            assert vine["scene_sha256"] == audit["scene_sha256"]
            assert vine["revision"] == rev and not vine["issues"]
            assert len(vine["photos"]) >= 6 and vine["posts"] >= 68
            assert len(vine["lanes"]) >= 20 and sum(vine["lanes"].values()) >= 12000
            assert sum(vine["floor_hits"].values()) == sum(vine["lanes"].values())
            assert vine["max_offset_m"] <= 0.039
            assert vine["sockets"] == 10 and vine["bicycles"] == 10
            assert vine["construction_sha256"] == read(v + "-vine")["construction_sha256"]
            season = vine["season"]
            assert season == read(v + "-vine")["season"]
            assert set(season["materials"]) == {"vine", "fork", "row", "shade"}
            assert season["overrides"]["street"] == 10
            assert season["clock"][1:] == [[1, 1, 1, 1], [0, 0, 0, 0]]
        assert audit["revision"] == rev and audit["fps"] == FPS and not audit["issues"]
        assert audit["tests"]["camera"] == TOTAL
        assert audit["tests"]["span"] == TOTAL * 3 - len(planned)
        for entry, shot in zip(audit["shots"], planned, strict=True):
            assert all(
                entry[k] == shot[k] for k in ("first", "last", "name", "weather", "section", "lens")
            )
        rec = read(rev + "-calendar")
        assert (
            rec["revision"] == rev
            and rec["season_keys"] == calendar["last"] - calendar["first"] + 1
        )
        assert (rec["first"], rec["last"]) == (calendar["first"], calendar["last"])
        assert (
            len(rec["deposition_mesh_percentiles_m"]) == 8
            and rec["verified_batch_samples"] == 5
        )
        records.append(rec["sample_hash"])
    assert records[0] == records[1]
    race = read(v + "-race")
    assert (
        race["revision"] == v
        and race["launch"] == LAUNCH
        and race["flight"] == planned[16]["name"]
    )
    assert (
        race["mesh_samples"] == 3 * race["frames"] and race["hero_floor_m"][0] > -0.001
    )
    assert race["min_camera_m"][0] > 0.18 and 0.18 < race["min_shoulder_m"][0] < 1.4
    assert race["hero_track_max_error_m"] < 0.0005 and race["matrices"] > 2000
    if int(v[6:]) >= 72:
        handle = race["opening_shutter"]
        assert len(handle) == 3 and handle["0"]["marker"] == planned[15]["name"]
        assert all(sample["camera"] == planned[16]["name"] for sample in handle.values())
        assert all(handle[key]["marker"] == planned[16]["name"] for key in ("1", "2"))
        cut = read(v + "-opening-shutter")
        assert cut["revision"] == v and cut["frame"] == planned[16]["first"]
        assert cut["mean_abs"] < 0.08 and cut["p999"] <= 2
        assert len(cut["pixels_sha256"]) == 2 and cut["mode"] == "RGB8"
    rooms = read(v + "-classrooms")
    assert rooms["revision"] == v and len(rooms["fronts"]) == 2
    assert sum(r["rooms"] for r in rooms["fronts"].values()) == 66
    assert all(r["tested_panes"] == 2 * r["lights"] for r in rooms["fronts"].values())
    views = {
        "edit": [str(i) for i in {*samples(), LAUNCH, 57718, 57338}],
        "snow": [
            "SnowBranch",
            "WinterAvenue",
            "SnowWake",
            "WinterLibrary",
            "WinterGarden",
        ],
        "rooms": ["SecondLights", "SecondSashes"],
        "dusk": [
            "BellLight",
            "Ripples",
            "Afterglow",
            "LightAcross",
            "SouthLights",
            "SecondLights",
        ],
        "details": [
            "StudySeat",
            "GardenReaders",
            "VineGate",
            "VineRows",
            "EastNumber",
            "EastFlight",
            "EastGate",
            "EastGateBack",
            "EastSchool",
            "StartBlock",
            "TrackBend",
        ],
    }
    for series, names in views.items():
        for item in names:
            path = folder / "sky-watch" / series / (item + ".png")
            assert path.is_file(), path


def check(v, study=False):
    folder = Path("renders") / v
    meta = Path("data/metadata")

    def read(stem):
        return json.loads((meta / (stem + ".json")).read_text())

    studio = v + "-explore"
    assert read("geometry-" + v) == read("geometry-" + studio)
    clear = read(studio + "-clearance")
    assert not clear["candidates"]
    for axis, name in [("", "Long walk"), ("-west", "West walk")]:
        data = read(studio + axis + "-audit")
        assert data["revision"] == studio and not data["issues"]
        assert data["camera_segments"] + 1 == clear["routes"][name]["stations"]
        assert data["downward_rays"] == data["camera_segments"] // 4 + 1
    e = int(v.removeprefix("xiasha"))
    if e >= 71:
        verify_sky(v, read, folder)
    if e >= 17:
        terrain = read(studio + "-hill")
        assert terrain["revision"] == studio and not terrain["issues"] and terrain["paths"]
    if e >= 18:
        life = read(studio + "-life")
        assert life["revision"] == studio and not life["issues"] and life["actors"] > 0
        assert life["stations"] == sum(i["frames"] for i in life["records"])
        assert len(life["foot_offsets_m"]) == 8 and life["closest_walk_m"] > 1
    if e >= 21:
        bridges = read(studio + "-plaza")
        assert bridges["revision"] == studio and not bridges["issues"]
        assert (
            len(bridges["sections"]) == 14
            and sum(q["samples"] for q in bridges["sections"].values()) == 2490
        )
    if e >= 24:
        rooms = read(studio + "-rooms")
        assert rooms["revision"] == studio
        assert sum(item["fan_centres_checked"] for item in rooms["checks"].values()) == 78
        assert all(not item["outliers"] for item in rooms["checks"].values())
    if e >= 25:
        assert rooms["tower"]["upper_white_tiers"] == 3
        assert rooms["tower"]["rooms"] == 359 and len(rooms["graduate"]) == 6
    if e >= 27:
        street = read(studio + "-xuelin")
        assert street["revision"] == studio and not street["issues"]
        assert street["paint_strokes"] == 138 and len(street["paths"]) == 18
        assert sum(i["samples"] for i in street["paths"]) == 1818
        assert street["counts"]["north"] > 50 and street["counts"]["south"] > 50
    if e >= 28:
        skyline = read(studio + "-skyline")
        assert skyline["revision"] == studio and not skyline["issues"]
        assert skyline["source_ids"] == 1347 and len(skyline["underground"]) == 6
        assert skyline["tagged"] == 64 and skyline["tower"]["storeys"] == 22
    if e >= 29:
        area = read(studio + "-district")
        assert area["revision"] == studio and not area["issues"]
        assert (
            area["proxy_count"] == read("horizon-29")["retained"]
            and area["corner_checks"] == 4 * area["proxy_count"]
        )
        assert area["outer_trees"] > 0 and len(area["masters"]) == (11 if e >= 31 else 7)
        assert area["max_corner_delta_m"] < 0.002 and area["max_top_delta_m"] < 0.002
    if e >= 30:
        outer = read(v + "-outer")
        assert outer["stems"] == area["outer_trees"] and not any(
            r["below_limit"] for r in outer["triangles_and_sources"].values()
        )
        if e >= 31:
            assert not outer["curb"]["excess_triangle_count"]
        depot = read(studio + "-depot")
        assert not depot["issues"] and depot["door_samples"] == 171 and depot["vehicles"] == 5
        assert min(depot["headroom_m"]) > 0.18
    if e >= 32:
        guest = read(studio + "-dining")
        assert guest["revision"] == studio and not guest["issues"]
        assert (
            len(guest["sections"]) == 15
            and len(guest["letters"]) == 5
            and len(guest["garage_first_hit_m"]) == 8
        )
    if e >= 33:
        field = read(studio + "-markings")
        assert field["revision"] == studio and not field["issues"] and len(field["letters"]) == 13
        assert sum(p["count"] for p in field["paint"]) == 1104
    if e >= 34:
        clinic = read(studio + "-xinda")
        assert clinic["revision"] == studio and not clinic["issues"] and clinic["cycles"] == 2
        assert sum(p["ramp_probes"] for p in clinic["entrances"].values()) == 468
    if e >= 36:
        hall = read(studio + "-student")
        assert hall["revision"] == studio and not hall["issues"] and hall["cars"] >= 7
        assert (
            hall["flag"]["loop"] < 0.00005
            and hall["tests"]["aisle"] == 108
            and hall["tests"]["road"] > 1400
        )
    if e >= 38:
        vehicles = read(studio + "-fleet")
        assert vehicles["revision"] == studio and not vehicles["issues"] and vehicles["tyres"] >= 60
        assert all(len(w["tyre_error_m"]) == 16 for w in vehicles["items"])
    if e >= 39:
        seven = read(studio + "-xinbo")
        assert seven["revision"] == studio and not seven["issues"] and seven["tests"]["through"] > 700
    if e >= 40:
        avenue = read(studio + "-jinsha")
        assert avenue["revision"] == studio and not avenue["issues"]
        assert (
            avenue["trees"] > 32
            and avenue["bikes"] >= 12
            and avenue["tests"]["tyres"] == avenue["bikes"] * 2
        )
        if e >= 72:
            crowns = avenue["crowns"]
            assert crowns["height_m"] >= 3.4 and crowns["half_width_m"] >= 2.98
            assert crowns["actual_min_m"] >= crowns["half_width_m"] - 0.001
            assert avenue["tests"]["low vertices"] > 0 and avenue["tests"]["median trees"] > 0
    if e >= 43:
        bare = read(v + "-surfaces")
        live = read(studio + "-surfaces")
        assert not bare["exceptions"] and not live["exceptions"]
        assert live["revision"] == studio and bare["revision"] == v
        assert live["maps"] == bare["maps"] and bare["shaders_sha256"] == live["shaders_sha256"]
        assert live["material_count"] >= 70 and live["checked_edges"] > 10000
    if e >= 44:
        first = read(studio + "-xinren")
        assert first["revision"] == studio and not first["issues"]
        assert first["tests"]["bridge"] >= 90 and first["tests"]["lobby"] >= 385
    if e >= 45:
        assert min(first["tests"][side + "_ramp"] for side in ("north", "south")) >= 390
    if e >= 47:
        atlas = read(studio + "-foliage")
        source = read(v + "-foliage")
        assert atlas["uv_digest"] == source["uv_digest"] and atlas["revision"] == studio
        assert not atlas["issues"] and atlas["inlets"] > 140 and atlas["leaves"] > 260000
    if e >= 48:
        garden = read(studio + "-garden")
        assert garden["revision"] == studio and not garden["issues"]
        assert garden["letters"] == 8 and garden["tests"]["soffit"] == 4 * 3 * 9
        assert len(garden["paths"]) == 7 and garden["tests"]["w331501414"] > 2600
    if e >= 49:
        assert garden["features"]["shade"] >= 15 and garden["features"]["cycle"] >= 14
        assert garden["tests"]["tyres"] == garden["features"]["cycle"] * 2
    if e >= 50:
        xy = read(studio + "-xinyi")
        assert xy["revision"] == studio and not xy["issues"]
        assert xy["tests"]["feet"] == 4 and xy["tests"]["drive"] > 2140
        assert set(xy["paths"]) == {"w512993534", "w512993537"}
    if e >= 51:
        assert (
            xy["tests"]["roof cloth"] > 23 and xy["tests"]["rack base"] == 2 * xy["tests"]["roof cloth"]
        )
        assert xy["tests"]["bollards"] == 4 and xy["tests"]["aisle"] > 570
    if e >= 52:
        xl = read(studio + "-xinli")
        assert xl["revision"] == studio and not xl["issues"]
        assert xl["tests"]["west steps"] > 120 and xl["tests"]["north steps"] > 75
        assert set(xl["paths"]) == {"w649184355", "w649184356", "w331501394"}
    if e >= 54:
        assert xl["tests"]["grove to library"] > 2000 and xl["tests"]["grove cut"] > 600
    if e >= 55:
        xz = read(studio + "-xinzhi")
        assert xz["revision"] == studio and not xz["issues"]
        assert xz["tests"]["north treads"] == xz["tests"]["diagonal treads"] == 33 * 17
        assert xz["tests"]["service"] > 1000 and xz["tests"]["letters"] == 10
        assert set(xz["paths"]) == {"w869019207", "w869019208", "w1032714648", "w1493378397"}
    if e >= 63:
        from feature import TOTAL, edit, samples

        cut = read(studio + "-feature")
        green = read(studio + "-green")
        assert green["revision"] == studio and green["anchors"] > 150 and not green["issues"]
        assert cut["revision"] == studio and not cut["issues"] and cut["tests"]["camera"] == TOTAL
        assert len(cut["shots"]) == 21
        if e >= 65:
            assert cut["tests"]["water"] == 2 * TOTAL
            assert green["anchors"] > 3000 and len(green["regions"]) >= 7
        for live, plan in zip(cut["shots"], edit()):
            assert {name: live[name] for name in plan} == json.loads(json.dumps(plan))
    if e >= 62:
        arena = read(studio + "-athletics")
        assert arena["revision"] == studio and not arena["issues"]
        if e >= 65:
            assert arena["tests"]["moulded seat"] == 1561
        assert len(arena["grounds"]) == 2 and len(arena["fields"]) == 3
        assert arena["tests"]["track"] >= 3000 and arena["tests"]["grass"] > 2000
        assert all(read(studio + "-east")["tests"]["number " + str(k)] == 150 for k in (9, 10, 11, 12))
    if e >= 61:
        east = read(studio + "-east")
        assert east["revision"] == studio and not east["issues"] and len(east["paths"]) == 11
        assert east["tests"]["through"] == east["tests"]["soffit"] == 770
        assert all(east["tests"]["flight " + str(j)] == 29 * 7 for j in range(1, 6))
    if e >= 60:
        sky = json.loads((Path("data/metadata") / (v + "-explore-lighting.json")).read_text())
        assert len(sky["sources"]) == 4 and len(sky["swatches"]) == 8
    if e >= 57:
        blooms = read(studio + "-bloom")
        assert blooms["flowering"] and not blooms["issues"]
        assert blooms["tests"]["north treads"] == xz["tests"]["north treads"]
    if e >= 58:
        xc = read(studio + "-xincheng")
        assert xc["revision"] == studio and not xc["issues"]
        assert xc["tests"]["arc N"] == xc["tests"]["arc S"] == 3 * 26
        assert xc["tests"]["drive south"] > 3600 and xc["tests"]["drive north"] > 2400
        assert set(xc["paths"]) == {"w512993531", "w512993532"}
    frames = set()
    for cam, weather, a, b, *args in cuts():
        for i in [a, (a + b) // 2, b]:
            frames.add(folder / f"{i:05d}.png")
            if i in (a, b) or int(v.removeprefix("xiasha")) >= 14:
                assert str(i) in data["cameras"] and data["cameras"][str(i)][0] == cam
    frames.update(folder / "weather" / f"{i:05d}.png" for i in range(1001, 1009))
    frames.update(
        folder / "reverse" / (stem + ".png")
        for stem in "GateBack GateSide LibraryBack LibrarySide DingNW DingEast GymBack GymSide Faculties East Wenyi Stands LakeEast Alley DormHigh Flat".split()
    )
    from studies import models

    surveys = models(e)
    for name, q in read(studio + "-reproject").items():
        assert q["max_solver_difference_px"] < 0.02
        obs = next(r["cameras"][name] for r in surveys.values() if name in r["cameras"])
        assert abs(q["review_median_px"] - obs["review_median"]) < 0.02
        if study:
            continue
        file = folder / "registration" / (name + ".png")
        with Image.open(file) as pic:
            assert list(pic.size) == obs["dimensions"]
        frames.add(file)
    if e >= 63:
        frames.update(folder / "story" / f"{frame:05d}.png" for frame in samples())
    frames.update(folder.rglob("*.png"))
    for frame in frames:
        with Image.open(frame) as image:
            image.verify()
    if study:
        preview = folder / "test"
        if e >= 70:
            from campus_edit import samples as flight_samples

            preview = folder / "sky-watch" / "edit"
            assert all((preview / f"{j:05d}.png").is_file() for j in flight_samples())
        assert len(list(preview.glob("*.png"))) >= 2
        print(
            v,
            "study",
            len(frames),
            "verified PNGs including all cuts, weather and reverse lenses.",
            clear["queries"],
            "clearance tests",
        )
        return {str(p): digest(p) for p in [Path("scenes") / (r + ".blend") for r in (v, studio)]}
    book = Path("output") / f"HDU-review-{v}.html"
    text = book.read_text()
    assert 'src="http' not in text and "../references/" not in text and "@CHAPTERS@" not in text
    assert all("cam-" + n in text for n in read(studio + "-reproject"))
    print(
        v,
        "verified",
        len(frames),
        "PNGs,",
        text.count("data:image/jpeg;base64,"),
        "embedded,",
        clear["queries"],
        "clearance tests",
    )
    assets = [Path("scenes") / (r + ".blend") for r in (v, studio)] + [book]
    return {str(p): digest(p) for p in assets}


if __name__ == "__main__":
    for version in sys.argv[1:]:
        if version != "--study":
            print(json.dumps(check(version, "--study" in sys.argv), indent=2))
