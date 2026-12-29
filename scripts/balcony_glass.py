"""Thin sheet approximation for closed loggias with modelled contents.

The two surfaces of a box each contribute one interface. Shadows take
the straight-through path. No caustics and no metallic tint on the view
through the glass. The ripple pattern is stationary in world coordinates.
"""

import bpy
from shaders import Graph, rgb


def casement(key):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.diffuse_color = rgb("66727b")
    tree = m.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    out = g.node("OutputMaterial", 1143, 0)
    mix = g.node("MixShader", 862, 0)
    g.feed(out.inputs[0], mix.outputs[0])
    transparent = g.node("BsdfTransparent", 493, 45)
    transparent.inputs[0].default_value = rgb("f7faf9")
    bs = g.node("BsdfPrincipled", 492, -145)
    bs.inputs["Base Color"].default_value = rgb("f4f5f5")
    bs.inputs["Metallic"].default_value = 1
    bs.inputs["Roughness"].default_value = 0.057
    geo = g.node("NewGeometry", -1783, 241)
    p = geo.outputs["Position"]
    marks = g.noise(g.vec(p, (1, 1, 0.127), -1539, -28), 8.181, -1252, -102, "Dust trails")
    subtle = g.noise(p, 0.786, -1197, 311, "Glass distortion")
    bump = g.node("Bump", -604, 189)
    g.feed(bump.inputs["Height"], subtle)
    bump.inputs["Strength"].default_value = 0.208
    bump.inputs["Distance"].default_value = 0.0083
    g.feed(bs.inputs["Normal"], bump.outputs[0])
    diffuse = g.math(marks, 0.091, "MULTIPLY", -718, -201)
    g.feed(bs.inputs["Roughness"], g.math(diffuse, 0.022, "ADD", -368, -215))
    fres = g.node("Fresnel", -262, 368)
    fres.inputs["IOR"].default_value = 1.509
    g.feed(fres.inputs["Normal"], bump.outputs[0])
    # Fresnel at glancing angles on a thin panel, avoiding a second
    # angle-dependent internal reflection when there is no refracted ray.
    back = g.node("Math", -294, 631)
    back.operation = "SUBTRACT"
    back.inputs[0].default_value = 1
    g.feed(back.inputs[1], geo.outputs["Backfacing"])
    hit = g.math(fres.outputs[0], back.outputs[0], "MULTIPLY", 2, 531)
    g.feed(mix.inputs[0], g.math(hit, 0.029, "ADD", 264, 527))
    g.feed(mix.inputs[1], transparent.outputs[0])
    g.feed(mix.inputs[2], bs.outputs[0])
    space = "window reveal" if key == "classGlass" else "balcony"
    m["layer"] = f"Thin pane over a modelled {space}. Inferred transmission, no ray offset."
    return m
