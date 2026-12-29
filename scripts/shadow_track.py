"""Editable, continuous RGB counterpart of the two Y' display curves.

Blender's VSE compositor effect receives linear colours even with an sRGB
sequencer. Work on display values, keep alpha and add the same excursion to
all three channels. The release encoder instead rounds to 8-bit TV codes
before and after the curve, so this RGB master need not be byte identical.
"""

COEFFICIENTS = (0.2126, 0.7152, 0.0722)
KNEE = 39 / 219
CONTROL = "Canopy gain"


def grade(seq, strip, name, gain):
    import bpy

    if strip.type != "IMAGE" or strip.channel != 2 or not 0 < gain < 2:
        raise ValueError((strip.name, gain))
    group = bpy.data.node_groups.new(name, "CompositorNodeTree")
    group.is_strip_modifier = True
    for direction in ("INPUT", "OUTPUT"):
        group.interface.new_socket(
            name="Image", in_out=direction, socket_type="NodeSocketColor"
        )

    def node(kind, label, x, y):
        p = group.nodes.new(kind)
        p.location = (x, y)
        p.label = label
        p.width = 165
        return p

    def wire(value, target):
        if isinstance(value, (float, int)):
            target.default_value = value
        else:
            group.links.new(value, target)

    def math(kind, a, b, label, x, y):
        p = node("ShaderNodeMath", label, x, y)
        p.operation = kind
        wire(a, p.inputs[0])
        wire(b, p.inputs[1])
        return p.outputs[0]

    def convert(a, label, src, dest, x):
        p = node("CompositorNodeConvertColorSpace", label, x, 360)
        p.from_color_space = src
        p.to_color_space = dest
        wire(a, p.inputs[0])
        return p.outputs[0]

    original = node("NodeGroupInput", "原片", -1430, 360)
    display = convert(original.outputs[0], "显示值", "scene_linear", "sRGB", -1210)
    channels = node("CompositorNodeSeparateColor", "拆分 RGB", -990, 360)
    wire(display, channels.inputs[0])
    rgb = channels.outputs
    parts = [
        math("MULTIPLY", rgb[i], k, label, -775, -40 - i * 225)
        for i, (k, label) in enumerate(
            zip(COEFFICIENTS, ("红", "绿", "蓝"), strict=True)
        )
    ]
    rg = math("ADD", parts[0], parts[1], "红与绿", -565, -80)
    luma = math("ADD", rg, parts[2], "BT.709 亮度", -360, -230)
    position = math("DIVIDE", luma, KNEE, "暗部范围", -145, -230)
    fade = math("SUBTRACT", 1, position, "保留中间调与高光", 70, -230)
    fade.node.use_clamp = True
    taper = math("POWER", fade, 3, "平滑过渡", 285, -230)
    amount = math("MULTIPLY", luma, taper, "保留纯黑", 500, -230)
    lift = math("MULTIPLY", amount, gain, "树荫强度 · 设 0 还原", 715, -230)
    lift.node.name = CONTROL
    lift.node.use_custom_color = True
    lift.node.color = (0.14, 0.40, 0.29)
    join = node("CompositorNodeCombineColor", "合并 RGB", 1160, 360)
    for i, label in enumerate(("红", "绿", "蓝")):
        value = math("ADD", rgb[i], lift, label, 930, 720 - i * 235)
        value.node.use_clamp = True
        wire(value, join.inputs[i])
    wire(rgb[3], join.inputs[3])
    result = convert(join.outputs[0], "回到线性空间", "sRGB", "scene_linear", 1380)
    end = node("NodeGroupOutput", "校色结果", 1600, 360)
    wire(result, end.inputs[0])
    for p in group.nodes:
        p.select = False
    group.nodes.active = lift.node
    lift.node.select = True
    effect = seq.strips.new_effect(
        name, "COMPOSITOR", 3, int(strip.content_start), input1=strip
    )
    effect.use_default_fade = False
    effect.effect_fader = 1.0
    effect.node_group = group
    effect.color_tag = "COLOR_04"
    effect.blend_type = "REPLACE"
    effect.select = False
    assert effect.input_1 == strip and effect.duration == strip.duration
    return effect
