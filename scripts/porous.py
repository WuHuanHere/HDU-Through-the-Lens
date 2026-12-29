"""Rough mineral skeleton, worn binder and partial water film.

A scan supplies the broad tonal structure. Individual procedural chips
and a second, coarser texture domain share a single packed data atlas.
No per-view branches. All distances are in campus metres.
"""

from shaders import rgb


def pavement(coat, clean, mix):
    m = coat
    edge, wheels, _ = m.wear

    def sample(scale, label):
        node = m.node("TexImage", label=label)
        node.image = m.cache["chips"]
        node.extension = "REPEAT"
        node.interpolation = "Linear"
        m.feed(node.inputs[0], m.vector(m.course, (1 / scale, 1 / scale, 1)))
        return m.channels(node.outputs[0])

    unit, _, joint = m.data["chips"]["span_m"]
    value, profile, _ = sample(unit, "Minerals · 0.5 mm")
    _, _, crack = sample(joint, "Repair seams · 4 mm")
    sand = m.mottling(13.39, "Coarse fill")
    uneven = m.mottling(0.392, "Binder condition")
    weather = m.mottling(0.1083, "Work sections")
    grit = m.mask(m.add(uneven, m.mult(0.317, sand)), 0.492, 0.826, 0.084, 0.904, "Aggregate turnover")
    # Cracks are scarce and concentrated near the edge and in worn areas.
    loss = m.add(m.add(m.mult(uneven, 0.67), m.mult(edge, 0.242)), m.mult(weather, 0.365))
    open_line = m.mult(crack, m.mask(loss, 0.395, 0.681, 0.077, 1, "Split joints"))
    dry = m.blend(
        m.tint(clean["Diffuse"], (1.009, 1.045, 1.068, 1)),
        m.tint(mix["Diffuse"], (0.784, 1.053, 1.52, 1)),
        grit,
    )
    patch = m.mask(weather, 0.321, 0.663, 0.706, 1.276, "Asphalt repairs")
    mixed = m.tint(dry, patch, 0.836)
    low = m.mask(sand, 0.283, 0.737, 0.664, 1.326, "Fines")
    chip = m.mask(value, 0.214, 0.876, 0.619, 1.93, "Fresh aggregate")
    scatter = m.mult(chip, low)
    base = m.tint(mixed, scatter, 0.74)
    base = m.tint(base, (0.684, 0.691, 0.723, 1), wheels)
    dirt = m.mult(edge, m.mask(uneven, 0.293, 0.637, 0.136, 0.599, "Verge debris"))
    base = m.blend(base, m.tint(rgb("796548"), scatter), dirt)
    base = m.blend(base, rgb("18171a"), open_line)
    # Tyres lower dry roughness without creating a mirror. Mineral facets
    # disrupt the clear coat, even on most of the damp section.
    r = m.blend(clean["Rough"], mix["Rough"], grit)
    r = m.blend(r, m.mask(profile, 0.293, 0.849, 0.928, 0.673, "Exposed chip roughness"), 0.593)
    r = m.blend(r, 0.61, m.mult(wheels, 0.732))
    r = m.blend(r, 0.936, open_line)
    scan = m.blend(clean["Displacement"], mix["Displacement"], grit)
    relief = m.mask(scan, 0.333, 0.552, 0.116, 0.871, "Scan relief")
    normals = m.blend(clean["nor_gl"], mix["nor_gl"], grit)
    m.detailmap({"nor_gl": normals, "Displacement": relief}, 0.529, 0.00462, 0.826)
    m.relief(m.add(profile, m.mult(open_line, -0.799)), 0.456, 0.00289)
    # Proportional darkening on damp ground. Water only collects on the
    # lowest parts of the surface; dry skies produce no top coat at all.
    saturation = m.mask(m.wet, 0.08, 0.99, 0, 0.985, "Retained moisture")
    pools = m.add(
        m.add(m.mult(m.mottling(0.617, "Local settlement"), 0.91), m.mult(sand, 0.081)),
        m.mult(wheels, 0.08),
    )
    if m.data.get("edition", 0) >= 67:
        # Sparse puddles with a wider meniscus. Dry binder remains coarse.
        fill = m.mask(pools, 0.548, 0.742, 0.0, 1, "Shallow hollows")
        r = m.blend(r, m.mask(profile, 0.171, 0.85, 0.958, 0.719, "Matte binder"), 0.324)
    else:
        fill = m.mask(pools, 0.486, 0.604, 0.0, 1, "Shallow hollows")
    pool = m.mult(fill, saturation)
    damp = m.mult(saturation, m.add(0.692, m.mult(0.297, uneven)))
    m.toner = m.tint(base, (0.521, 0.568, 0.624, 1), damp)
    m.toner = m.tint(m.toner, (0.394, 0.428, 0.469, 1), pool)
    m.r = m.blend(m.blend(r, 0.574, damp), 0.211, pool)
    m.set("Specular IOR Level", 0.289)
    m.set("Coat Weight", m.add(m.mult(damp, 0.172), m.mult(pool, 0.808)))
    free = m.mask(pool, 0.297, 0.838, 0, 1, "Filled hollows")
    m.set("Coat Roughness", m.blend(0.322, 0.047, free))
    m.set("Coat IOR", 1.334)
    geo = m.node("NewGeometry", label="Water free surface")
    m.set("Coat Normal", m.blend(m.normal, geo.outputs["Normal"], free))
    m.m["aggregate_span_m"] = unit
    m.m["crack_span_m"] = joint
