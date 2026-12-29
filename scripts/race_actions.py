"""Native Rigify performance and shared shape actions. No playback handlers."""

import bpy
import numpy as np
from mathutils import Matrix, Vector


def prepare(s, src, data, collection):
    """Generate before loading surrounding buildings or crowds.

    The source rig is built from the fitted hm08 joints. Rigify super_copy
    gives each one a keyable FK control and a separate DEF bone. The IK
    contacts and capture retarget have already been solved in metres.
    """
    if "rigify" not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module="rigify")
    from rigify.generate import generate_rig

    group = collection(data["sprint_group"])
    arm = bpy.data.armatures.new("HDU · 预备姿势骨架")
    meta = bpy.data.objects.new("metarig · 短跑", arm)
    group.objects.link(meta)
    view = bpy.context.view_layer
    view.active_layer_collection = view.layer_collection.children[group.name]
    view.objects.active = meta
    meta.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for (name, parent), pole in zip(data["rig_joints"], src["rig_rest"]):
        b = arm.edit_bones.new(name)
        b.head, b.tail = Vector(pole[0]), Vector(pole[1])
        assert b.length > 0.004
        if parent:
            b.parent = arm.edit_bones[parent]
        b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    layers = arm.collections.new("短跑 · FK")
    for name, _ in data["rig_joints"]:
        ctrl = meta.pose.bones[name]
        layers.assign(ctrl.bone)
        ctrl.rigify_type = "basic.super_copy"
        ctrl.rigify_parameters.make_widget = False
        ctrl.rigify_parameters.make_deform = True
        ctrl.rigify_parameters.make_control = True
    view.update()
    old = set(bpy.data.texts)
    generate_rig(bpy.context, meta)
    rig = arm.rigify_target_rig
    # This character uses no dynamic Rigify UI or driver expressions. The
    # native controls can be edited without permitting embedded scripts.
    for block in set(bpy.data.texts) - old:
        block.use_module = False
    rig.name = "短跑 · 04 道 · Rigify"
    rig.data.name = "HDU · 起跑与加速"
    rig["source"] = "Rigify basic.super_copy · hm08 CC0 · CMU StartRun 104_53 / 104_54"
    rig.show_in_front = False
    rig.display_type = "WIRE"
    rig.hide_render = True
    s["starter_rig"] = rig.name
    meta.hide_render = True
    meta.hide_viewport = True
    view.active_layer_collection = view.layer_collection
    bpy.ops.object.select_all(action="DESELECT")
    view.objects.active = None
    print("RIG", rig.name, len(rig.pose.bones), flush=True)


def bind(o, rig, src, data):
    o.parent = rig
    o.location = (0, 0, 0)
    o.rotation_euler = (0, 0, 0)
    weights = src["rig_weights"]
    assert len(weights) == len(o.data.vertices)
    for i, (name, _) in enumerate(data["rig_joints"]):
        target = "DEF-" + name
        assert target in rig.pose.bones
        group = o.vertex_groups.new(name=target)
        v = weights[:, i]
        keep = np.flatnonzero(v > 0.0)
        for x in keep:
            group.add([int(x)], float(v[x]), "REPLACE")
    mod = o.modifiers.new("hm08 · 四元数蒙皮", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True
    mod.use_vertex_groups = True


def curve_channels(owner):
    ad = owner.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves


def assign(c, frames, values):
    assert len(frames) == len(values) and np.all(np.diff(frames) > 0)
    pairs = np.column_stack((frames, values)).astype("f")
    points = c.keyframe_points
    assert len(points) == 1
    points.add(len(frames) - 1)
    points.foreach_set("co", pairs.ravel())
    for key in points:
        key.interpolation = "LINEAR"
    c.extrapolation = "CONSTANT"
    c.update()


def pose_action(rig, src, data, timing):
    # local = Rest^-1 . ParentRest . ParentPose^-1 . Pose
    # Bones have no inherited scaling. All matrices describe rigid rotations
    # and translations, so the only free channels are translation and quaternion.
    stack = src["rig_matrices"]
    joints = data["rig_joints"]
    rest = {name: rig.data.bones[name].matrix_local.copy() for name, _ in joints}
    samples = {name: [] for name, _ in joints}
    for row in stack:
        mapping = {name: Matrix(a.tolist()) for (name, _), a in zip(joints, row)}
        for name, parent in joints:
            matrix = rest[name].inverted()
            if parent:
                matrix = matrix @ mapping[parent].inverted()
            matrix = matrix @ mapping[name] @ rest[name]
            q = matrix.to_quaternion()
            if samples[name] and q.dot(samples[name][-1][1]) < 0:
                q.negate()
            samples[name].append((matrix.translation, q))
    channels = {}
    for name, values in samples.items():
        bone = rig.pose.bones[name]
        bone.rotation_mode = "QUATERNION"
        for k, prop in enumerate(("location", "rotation_quaternion")):
            values_ = np.asarray([tuple(item[k]) for item in values])
            if k == 0 and np.max(np.abs(values_)) < 0.000003:
                continue
            bone.keyframe_insert(prop, frame=1, group=name)
            channels[bone.path_from_id(prop)] = values_
    frames, indices = timing.T
    indices = indices.astype(int)
    for c in curve_channels(rig):
        a = channels[c.data_path]
        assign(c, frames, a[indices, c.array_index])
    rig.animation_data.action.name = "预备 · 蹬伸 · 前四步 · 加速 | CMU + IK"


def follow(o, path):
    for i in [0, 1]:
        o.keyframe_insert("location", index=i, frame=1)
    o.keyframe_insert("rotation_euler", index=2, frame=1)
    for c in curve_channels(o):
        if c.data_path in ("location", "rotation_euler"):
            assign(c, path[:, 0], path[:, 1 + c.array_index])


def animate(o, stream, timing, name):
    # Shape keys are absolute. Two successive samples read the same key at
    # the loop seam. A duplicate zero at the end prevents backwards scrubbing.
    o.shape_key_add(name="准备", from_mix=False)
    k = o.data.shape_keys
    k.use_relative = False
    k.key_blocks[0].interpolation = "KEY_LINEAR"
    for j, frame in enumerate(stream, 1):
        block = o.shape_key_add(name=f"训练 {j:03}", from_mix=False)
        block.data.foreach_set("co", frame.ravel())
        block.interpolation = "KEY_LINEAR"
    ticks = np.array([b.frame for b in k.key_blocks])
    k.keyframe_insert("eval_time", frame=1)
    (c,) = curve_channels(k)
    frames, ids = timing.T
    ids = ids.astype(int)
    # A jump from the last key back to key 1 of the repeated stride must
    # never scrub through that whole stride during the centred shutter.
    jump = np.flatnonzero(np.diff(ids) < 0) + 1
    if jump.size:
        assert np.max(np.abs(stream[ids[jump[0] - 1] - 1] - stream[ids[jump[0]] - 2])) < 0.0001
        # Blender 5.3 coalesces adjacent keys below .01 frames on update.
        # At ~58k frames this is four float32 ticks. Both poses at the
        # seam are identical. Hold one until the new cycle starts.
        frames = np.insert(frames, jump, frames[jump - 1] + 0.015625)
        ids = np.insert(ids, jump, ids[jump] - 1)
    assign(c, frames, ticks[ids])
    assert len(c.keyframe_points) == len(frames), (name, len(c.keyframe_points), len(frames))
    for j in np.flatnonzero(np.diff(ids) < 0):
        c.keyframe_points[int(j)].interpolation = "CONSTANT"
    k.animation_data.action.name = name


def install(s, src, data):
    rig = s.objects[s["starter_rig"]]
    athletes = {o["athlete"]: o for o in s.objects if o.get("athlete")}
    for rec in data["runners"]:
        k = rec["code"]
        o = athletes[k]
        schedule = src[k + "time"]
        path = src[k + "path"]
        carrier = o
        if rec.get("rig"):
            rig.location = o.location
            rig.rotation_euler = o.rotation_euler
            bind(o, rig, src, data)
            pose_action(rig, src, data, schedule)
            if "tailoring" in src:
                animate(o, src["tailoring"], schedule, "织物 · 受力与余振")
            carrier = rig
        else:
            animate(o, src[k + "poses"], schedule, "动作 · " + o.name)
        follow(carrier, path)
        carrier["start_frame"] = rec["start"]
        if carrier != rig:
            carrier.animation_data.action.name = "路线 · " + o.name
    s["runners"] = len(data["runners"])
    s.frame_set(1)
    print("TRACK", s["runners"], s["starter_rig"], flush=True)
