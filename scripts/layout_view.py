"""Optional local CPU path to time an edit with actual geometry before Cycles.

Uses evaluated Blender meshes, native motion curves and actual lens settings.
The deliberately simplified preview has diffuse materials, hard shadows, one
water reflection, key light and a sky gradient. It cannot assess final lighting.
"""

import ctypes as c
import math
from pathlib import Path

import numpy as np

F = np.ctypeslib.ndpointer(dtype=np.float32, ndim=2, flags=("C_CONTIGUOUS", "ALIGNED"))
I = np.ctypeslib.ndpointer(dtype=np.uint32, ndim=2, flags=("C_CONTIGUOUS", "ALIGNED"))
S = np.ctypeslib.ndpointer(dtype=np.uint16, ndim=1, flags=("C_CONTIGUOUS", "ALIGNED"))
C = np.ctypeslib.ndpointer(
    dtype=np.uint8, ndim=3, flags=("C_CONTIGUOUS", "ALIGNED", "WRITEABLE")
)


class View:
    def __init__(self, path, threads):
        b = c.CDLL(str(Path(path).resolve(strict=True)))
        b.new_view.argtypes = [c.c_int]
        b.new_view.restype = c.c_void_p
        b.free_view.argtypes = [c.c_void_p]
        b.free_view.restype = None
        b.mesh.argtypes = [c.c_void_p, c.c_uint, F, c.c_uint, I, S, c.c_int]
        b.object.argtypes = [c.c_void_p, c.c_uint, F, c.c_int]
        b.update.argtypes = [c.c_void_p, c.c_uint, c.c_uint, F]
        b.move_object.argtypes = b.object.argtypes
        b.draw.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, F, F, F, c.c_uint, C]
        self.lib = b
        self.p = b.new_view(threads)
        if not self.p:
            raise RuntimeError("Unable to create Embree 4 device")
        self.count = self.instances = self.faces = 0
        self.triangles = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.lib.free_view(self.p)
        self.p = None

    def mesh(self, v, t, m, changing):
        if (
            v.shape != (len(v), 3)
            or t.shape != (len(t), 3)
            or m.shape != (len(t),)
            or not np.isfinite(v).all()
        ):
            raise ValueError("mesh buffer")
        k = self.lib.mesh(self.p, len(v), v, len(t), t, m, changing)
        if k != self.count:
            raise ValueError("mesh upload")
        self.triangles.append(len(t))
        self.count += 1
        return k

    @staticmethod
    def matrix(a):
        m = np.ascontiguousarray(a, dtype="f")
        if m.shape != (4, 4) or not np.isfinite(m).all():
            raise ValueError("instance matrix")
        return m

    def put(self, k, xfm, on=True):
        i = self.lib.object(self.p, k, self.matrix(xfm), on)
        if i != self.instances:
            raise ValueError("instancing")
        self.instances += 1
        self.faces += self.triangles[k]
        return i

    def move(self, i, xfm, on):
        if self.lib.move_object(self.p, i, self.matrix(xfm), on) != 0:
            raise ValueError("transform")

    def change(self, k, v):
        if (
            v.shape != (len(v), 3)
            or not np.isfinite(v).all()
            or self.lib.update(self.p, k, len(v), v) != 0
        ):
            raise ValueError("morph")

    def draw(self, w, h, camera, lights, palette):
        samples = np.ascontiguousarray(camera, dtype="f")
        sun = np.ascontiguousarray([lights], dtype="f")
        colors = np.ascontiguousarray(palette, dtype="f")
        if (
            samples.shape != (len(samples), 16)
            or sun.shape != (1, 13)
            or colors.shape != (len(colors), 6)
            or not all(np.isfinite(d).all() for d in (samples, sun, colors))
            or not (1 <= w <= 4096 and 1 <= h <= 4096)
        ):
            raise ValueError("camera, lights or material matrix")
        buf = np.empty((h, w, 3), np.uint8)
        if (
            self.lib.draw(
                self.p, w, h, len(samples), samples, sun, colors, len(colors), buf
            )
            != 0
        ):
            raise ValueError("camera layout")
        return buf


def vtx(mesh):
    array = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", array.ravel())
    return array


def material_id(material, palette):
    """Evaluated mesh slots contain dependency-graph copies of the saved IDs."""
    if material is None:
        return 0
    return palette[material.original]


def triangles(mesh, palette):
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    it = np.empty((count, 3), "i")
    mesh.loop_triangles.foreach_get("vertices", it.ravel())
    material = np.empty(count, "i")
    mesh.loop_triangles.foreach_get("material_index", material)
    slots = np.array(
        [material_id(m, palette) for m in mesh.materials] or [0], dtype="u2"
    )
    if (material < 0).any() or (material >= len(slots)).any():
        raise ValueError(mesh.name)
    return it.view("u4"), slots[material]


def channels(obj, key):
    ad = obj.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return sorted(
        (c for c in curves if c.data_path == key), key=lambda c: c.array_index
    )


def shutter(camera, frame, steps, exposure):
    from mathutils import Quaternion, Vector

    if camera.parent or camera.constraints or camera.rotation_mode != "QUATERNION":
        raise ValueError("requires the keyed, unparented flight rig")
    eye = channels(camera, "location")
    rot = channels(camera, "rotation_quaternion")
    d = camera.data
    if d.sensor_fit == "VERTICAL" or d.type != "PERSP" or d.shift_x or d.shift_y:
        raise ValueError("requires horizontal sensor fit and unshifted perspective")
    span = d.sensor_width / d.lens
    # Fixed stratification. Camera handles belong to this shot, including both cut frames.
    rays = []
    for i in range(steps):
        t = (i + 0.5) / steps
        sample = frame + (t - 0.5) * exposure
        p = [f.evaluate(sample) for f in eye]
        angle = Quaternion([f.evaluate(sample) for f in rot]).normalized()
        direction = angle @ Vector((0, 0, -1))
        right = angle @ Vector((span, 0, 0))
        up = angle @ Vector((0, span, 0))
        dx, dy = {
            1: [(0.5, 0.5)],
            2: [(0.25, 0.25), (0.75, 0.75)],
            4: [(0.375, 0.125), (0.875, 0.375), (0.125, 0.625), (0.625, 0.875)],
        }[steps][i]
        rays.append([*p, *direction, *right, *up, dx, dy, d.clip_start, d.clip_end])
    return rays


def surface_table(materials):
    """Read the Blender viewport palette once. No texture graphs or private photos."""
    from surface_classes import GROUND

    palette = np.zeros((len(materials) + 1, 6), "f")
    palette[0, :3] = 0.32
    canopy = {}
    lookup = {}
    if len(materials) >= 65535:
        raise ValueError("material count")
    for i, material in enumerate(materials, 1):
        lookup[material] = i
        key = material.name
        palette[i, :3] = material.diffuse_color[:3]
        if material.get("season_response") == "canopy" or "summer_rgb" in material:
            # The viewport always shows the autumn swatch on the boulevard.
            # Retain the animated socket for shots outside the seasonal take.
            manual = material.node_tree.nodes.get("Autumn")
            canopy[i] = (
                np.array(material.get("summer_rgb", palette[i, :3])[:3]),
                np.array(material.get("fall_rgb", palette[i, :3])[:3]),
                manual.outputs[0] if manual else None,
                key.endswith("Red") or key.startswith("plum"),
                key.endswith("Fan"),
            )
        palette[i, 3] = {"lamp": 3, "lit": 0.65, "lantern": 2, "roomLit": 0.63}.get(
            key, 0
        )
        if key in ("water", "lake", "pool"):
            palette[i, 4] = 1
        if key in GROUND or material.get("season_response") == "surface":
            palette[i, 5] = (
                0.76
                if key not in ("road", "mastic", "cycle", "yellow", "stripe")
                else 0.16
            )
    return lookup, palette, canopy


def seasonal_palette(palette, canopy, controls):
    """Approximate the mean leaf tones, without evaluating spatial noise."""
    key, spring, autumn, shed, snow, _ = controls
    colors = palette.copy()
    for i, (summer, fall, manual, pink, fan) in canopy.items():
        fraction = (1 - key) * (manual.default_value if manual else 0) + key * autumn
        rgb = summer + (fall - summer) * fraction
        bud = np.array([0.91, 0.497, 0.562] if pink else [0.332, 0.502, 0.092])
        rgb += (bud - rgb) * (0.39 if pink else 0.148) * spring
        if fan or pink:
            amber = np.array([0.716, 0.314, 0.015] if fan else [0.617, 0.065, 0.007])
            rgb += (amber - rgb) * (0.43 if fan else 0.095) * autumn
            rgb += (np.array([0.079, 0.055, 0.039]) - rgb) * 0.92 * shed
        colors[i, :3] = rgb
        colors[i, 5] = 0.44 if snow else 0
    return colors


def daylight(scene, palette, canopy):
    import bpy
    from mathutils import Vector
    from phenology import CONTROLS
    from seasons import YEAR

    nodes = bpy.data.node_groups[YEAR].nodes
    controls = [nodes[k].outputs[0].default_value for k in CONTROLS]
    snow = controls[4]
    colors = seasonal_palette(palette, canopy, controls)
    sun = scene.objects["Sun"]
    direction = sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    direct = [v * sun.data.energy / math.pi for v in sun.data.color]
    world = scene.world.node_tree.nodes
    tint = world["Tint"].inputs[2].default_value[:3]
    ambient = world["Skylight"].inputs[1].default_value
    night = (
        bpy.data.materials["lamp"]
        .node_tree.nodes["Night light"]
        .outputs[0]
        .default_value
        / 6.2
    )
    exposure = 2.0**scene.view_settings.exposure
    return [*direction, *direct, *tint, ambient, night, snow, exposure], colors


class Campus:
    def __init__(self, scene, view, graph, materials):
        self.view = view
        self.scene = scene
        self.graph = graph
        self.materials = materials
        self.cache = {}
        self.assignments = np.zeros(len(materials) + 1, dtype=np.int64)
        self.motion = []
        self.bodies = {}
        self.waiting = []
        # A collection hidden at load can contain the alternative flower bed.
        # Weather objects are animated individually and enter when first visible.
        inactive = set()
        for layer in scene.collection.children:
            if layer.hide_render:
                inactive.update(o.as_pointer() for o in layer.all_objects)
        for o in scene.objects:
            if (
                o.type not in ("MESH", "FONT", "CURVE", "SURFACE")
                or o.as_pointer() in inactive
            ):
                continue
            if o.hide_render:
                if o.animation_data or o.get("weather_effect"):
                    self.waiting.append(o)
                continue
            self.attach(o)

    def attach(self, obj):
        ev = obj.evaluated_get(self.graph)
        convert = obj.type != "MESH"
        deform = (not convert and bool(obj.data.shape_keys)) or any(
            m.type in ("ARMATURE", "LATTICE", "MESH_DEFORM") for m in obj.modifiers
        )
        one_off = (
            convert
            or bool(obj.modifiers)
            or any(s.link == "OBJECT" for s in obj.material_slots)
        )
        key = (
            ("object", obj.as_pointer()) if one_off else ("mesh", obj.data.as_pointer())
        )
        if key not in self.cache:
            me = ev.to_mesh() if convert else ev.data
            try:
                if not me or not me.polygons:
                    return
                tri, colors = triangles(me, self.materials)
                if (
                    one_off
                    and not convert
                    and any(s.link == "OBJECT" for s in obj.material_slots)
                ):
                    ids = np.empty(len(tri), "i")
                    me.loop_triangles.foreach_get("material_index", ids)
                    slots = np.array(
                        [
                            material_id(s.material, self.materials)
                            for s in obj.material_slots
                        ],
                        "u2",
                    )
                    colors = slots[ids]
                self.assignments += np.bincount(colors, minlength=len(self.assignments))
                k = self.view.mesh(vtx(me), tri, colors, deform)
                self.cache[key] = k
                if deform:
                    self.bodies[k] = obj
            finally:
                if convert:
                    ev.to_mesh_clear()
        k = self.cache[key]
        index = self.view.put(k, ev.matrix_world)
        if (
            deform
            or obj.animation_data
            or obj.parent
            or obj.constraints
            or obj.get("weather_effect")
        ):
            self.motion.append((index, obj))

    def refresh(self):
        for o in self.waiting.copy():
            if not o.hide_render:
                self.attach(o)
                self.waiting.remove(o)
        for k, o in self.bodies.items():
            if not o.hide_render:
                self.view.change(k, vtx(o.evaluated_get(self.graph).data))
        # Instances must recommit bounds after their child scene changes.
        for idx, o in self.motion:
            ev = o.evaluated_get(self.graph)
            self.view.move(idx, ev.matrix_world, not o.hide_render)


def pilot(args):
    import hashlib
    import json
    import os
    import subprocess
    import time

    import bpy
    from campus_edit import FIRST, FPS, LAST, edit
    if args.revision == "xiasha76":
        from axis_edit import edit
    from sky_credits import credit_text

    scene = bpy.context.scene
    loaded = Path(bpy.data.filepath).resolve()
    work = Path(args.folder).resolve()
    root = Path.cwd()
    if (
        loaded != root / "scenes" / (args.revision + ".blend")
        or not work.is_relative_to(root / "scratch")
        or work == root / "scratch"
    ):
        raise ValueError("run the launcher from the project directory")
    if not (
        scene["flight_start"] == FIRST
        and scene["flight_end"] == LAST
        and scene.render.fps == FPS
        and scene.render.fps_base == 1
        and scene.render.motion_blur_position == "CENTER"
    ):
        raise ValueError("the Blender file must contain the campus_edit timeline")
    width, height = args.width, args.width * 9 // 16
    shots = list(edit())
    frames = (
        list(range(args.first, args.last + 1)) if not args.sheet else list(args.sheet)
    )
    if (
        not frames
        or frames != sorted(set(frames))
        or not FIRST <= frames[0] <= frames[-1] <= LAST
    ):
        raise ValueError(frames)
    if args.sheet and len(frames) > 100:
        raise ValueError("choose at most 100 proof frames")
    if (work / "view.json").exists():
        raise FileExistsError(work)
    scene.frame_set(frames[0])
    graph = bpy.context.evaluated_depsgraph_get()
    lookup, palette, canopy = surface_table(bpy.data.materials)
    step = scene.render.motion_blur_shutter if scene.render.use_motion_blur else 0
    info = {
        "revision": args.revision,
        "method": "CPU layout only",
        "width": width,
        "height": height,
        "fps": FPS,
        "camera_samples": args.samples,
        "camera_shutter": step,
        "frames": [],
    }
    start = time.perf_counter()
    ff = None
    with View(work / "view.so", args.threads) as viewport:
        campus = Campus(scene, viewport, graph, lookup)
        info.update(
            instances=viewport.instances,
            meshes=viewport.count,
            triangles=sum(viewport.triangles),
            material_ids=int(np.count_nonzero(campus.assignments[1:])),
            unassigned_triangles=int(campus.assignments[0]),
            motion=len(campus.motion),
            animated_meshes=len(campus.bodies),
        )
        info["build_seconds"] = round(time.perf_counter() - start, 3)
        print("LAYOUT INITIAL", info, flush=True)
        if not args.sheet:
            # Trim audio in exact 2000-sample edit frames. No captions, graphic filters or respeed.
            sound = root / "audio/through-sky/master.wav"
            audio = f"atrim=start_sample={(frames[0] - FIRST) * 2000}:end_sample={(frames[-1] + 1 - FIRST) * 2000},asetpts=PTS-STARTPTS"
            ff = subprocess.Popen(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-n",
                    "-f",
                    "rawvideo",
                    "-pixel_format",
                    "rgb24",
                    "-video_size",
                    f"{width}x{height}",
                    "-framerate",
                    str(FPS),
                    "-i",
                    "pipe:0",
                    "-i",
                    str(sound),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-af",
                    audio,
                    "-c:a",
                    "aac",
                    "-b:a",
                    "256k",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "2",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "15",
                    "-pix_fmt",
                    "yuv420p",
                    "-vf",
                    "scale=out_color_matrix=bt709:out_range=tv",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-fps_mode",
                    "passthrough",
                    "-metadata",
                    "title=HDU / " + args.revision + " / camera rehearsal",
                    "-metadata",
                    "comment=" + credit_text(),
                    "-movflags",
                    "+faststart",
                    str(work / "layout.mp4"),
                ],
                stdin=subprocess.PIPE,
            )
        try:
            for index, number in enumerate(frames):
                shot = next(s for s in shots if s["first"] <= number <= s["last"])
                scene.frame_set(number)
                camera = scene.camera
                if not camera or camera.name != shot["name"]:
                    raise ValueError(("wrong shot", number))
                ray = shutter(camera, number, 1, 0.0)[0]
                if math.dist(tuple(camera.matrix_world.translation), ray[:3]) > 0.0001:
                    raise ValueError(("camera location mismatch", number))
                test = camera.matrix_world.to_3x3().col[2]
                if math.dist(tuple(-test), ray[3:6]) > 0.0001:
                    raise ValueError(("look mismatch", number))
                active = shutter(camera, number, args.samples, step)
                campus.refresh()
                lights, colors = daylight(scene, palette, canopy)
                im = viewport.draw(width, height, active, lights, colors)
                if int(im.max()) - int(im.min()) <= 1:
                    raise ValueError(("empty frame", number))
                if ff is None:
                    with (work / f"{number}.ppm").open("xb") as stream:
                        stream.write(f"P6\n{width} {height}\n255\n".encode())
                        stream.write(im)
                else:
                    ff.stdin.write(im)
                info["frames"].append(
                    [number, camera.name, ray, hashlib.sha256(im).hexdigest()]
                )
                if args.sheet or (index + 1) % 24 == 0 or index == 0:
                    print(
                        "LAYOUT",
                        number,
                        camera.name,
                        index + 1,
                        round(time.perf_counter() - start, 2),
                        flush=True,
                    )
        finally:
            if ff:
                ff.stdin.close()
                if ff.wait() != 0:
                    raise RuntimeError("layout encoder failed")
        info.update(
            seconds=round(time.perf_counter() - start, 3),
            instances=viewport.instances,
            meshes=viewport.count,
            triangles=sum(viewport.triangles),
            animated_meshes=len(campus.bodies),
            motion=len(campus.motion),
            instanced_triangles=viewport.faces,
        )
    path = work / "view.json"
    if path.exists():
        raise FileExistsError(path)
    temp = path.with_suffix(".part")
    temp.write_text(json.dumps(info, ensure_ascii=False) + "\n")
    os.replace(temp, path)


if __name__ == "__main__":
    import argparse
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("folder")
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--samples", type=int, choices=(1, 2, 4), required=True)
    p.add_argument("--threads", type=int, required=True)
    p.add_argument("--first", type=int, required=True)
    p.add_argument("--last", type=int, required=True)
    p.add_argument("--sheet", type=int, nargs="+")
    pilot(p.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
