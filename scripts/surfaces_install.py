"""Install the metre-scale and exposure UV layers and packed source images."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from finish_maps import paths, validate

ROOT = Path(__file__).resolve().parents[1]
UV = "Course · metres"
RAIN = "Water · runoff"


def layer(me, title, data):
    uv = me.uv_layers.new(name=title, do_init=False)
    uv.uv.foreach_set("vector", data.ravel())
    return uv


def attach_uv(src, k, me, data):
    key = str(k)
    if "dress" + key in src:
        from student_style import UV as DRESS

        uv = layer(me, DRESS, src["dress" + key])
        me.uv_layers.active = uv
        uv.active_render = True
        return
    if "botany" + key in src:
        from leaf_shader import UV as VEGETATION

        ids = np.empty(len(me.loops), dtype="int32")
        me.loops.foreach_get("vertex_index", ids)
        blade = src["botany" + key][ids].astype("float32") / 65535
        layer(me, VEGETATION, blade)
    if "course" + key not in src:
        return
    uv = layer(me, UV, src["course" + key])
    if "rainLoop" + key in src:
        dims = data["runoff"]
        points = np.empty((len(me.loops), 2), dtype="<f4")
        points[:] = (0.5 / dims["width"], 0.5 / dims["height"])
        points[src["rainLoop" + key]] = src["rainCoord" + key]
        layer(me, RAIN, points)
    me.uv_layers.active = uv
    uv.active_render = True


def generated(name, src, s):
    # The input array contains a PNG of scalar values, not a Python object.
    raw = src["leafMap" if name == "veins" and "leafMap" in src else name].tobytes()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    if (
        s.get("revision", "").startswith("xiasha")
        and s["revision"][6:].isdigit()
        and int(s["revision"][6:]) >= 44
    ):
        p = ROOT / "assets/cache" / (s["revision"] + "-" + name + ".png")
        if p.exists():
            assert p.read_bytes() == raw, f"Preserving existing map {p}. Choose a new scene name."
        else:
            with p.open("xb") as f:
                f.write(raw)
        im = bpy.data.images.load(str(p))
        im.colorspace_settings.name = "Non-Color"
        im.pack()
        im["material_source"] = "Procedural ceramic" if name == "kiln" else "Generated from geometry"
        return im
    with TemporaryDirectory() as d:
        p = Path(d) / (s["revision"] + "-" + name + ".png")
        p.write_bytes(raw)
        im = bpy.data.images.load(str(p))
        im.colorspace_settings.name = "Non-Color"
        im.pack()
        im["material_source"] = "Generated from geometry"
        return im


def install(s, data, src):
    from surface_shade import upgrade

    if data.get("name_stone"):
        from engraving import attach

        attach(s, data, src)

    for path, record in paths():
        assert validate((ROOT / path).read_bytes(), record), path
    cache = {}
    meta = json.loads((ROOT / "data/metadata/finishes.json").read_text())
    for name, rec in meta["surfaces"].items():
        for kind, spec in rec["maps"].items():
            path = ROOT / "assets/cache/finishes" / Path(spec["url"]).name
            im = bpy.data.images.load(str(path), check_existing=True)
            im["material_source"] = "Poly Haven"
            im["material_role"] = kind
            im["material_url"] = rec["url"]
            im["material_rights"] = "CC0-1.0 · " + ", ".join(rec["authors"])
            if kind != "Diffuse":
                im.colorspace_settings.name = "Non-Color"
            cache[name, kind] = im
    for name in ("runoff", "streetmask", "kiln", "veins", "chips", "epdm"):
        if name not in data:
            continue
        cache[name] = im = generated(name, src, s)
        if name == "chips":
            im["material_source"] = "Procedural aggregate"
        size = data[name]
        assert tuple(im.size) == (size["width"], size["height"])
        s[name] = json.dumps(size, sort_keys=True)
    enhanced = []
    for m in list(bpy.data.materials):
        if m.use_nodes and upgrade(m, cache, data):
            enhanced.append(m.name)
    if "veins" in data:
        from leaf_shader import glaze

        cache["veins"]["material_source"] = "Procedural botanical atlas"
        s["leaf_surfaces"] = sorted(
            m.name for m in list(bpy.data.materials) if m.use_nodes and glaze(m, cache["veins"])
        )
    if "epdm" in data:
        import film_finish

        film_finish.install(s, cache, data)
    s["surface_version"] = data["edition"]
    s["detailed_surfaces"] = sorted(enhanced)
    print(
        "MATERIAL LAYERS",
        len(enhanced),
        len(cache),
        "unused",
        [k for k, i in cache.items() if i.users == 0],
        flush=True,
    )
