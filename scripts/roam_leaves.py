"""Compact the actual leaves on the pergola, tall Wenyi stems and lake willows.

Source topology is defined by leafwork.blade and venation.BLADE. Keep original
vertex positions. Validate the entire face group before taking a shortcut.
There are no planes that rotate to face a camera.
"""

import numpy as np

SHOOTS = ("Upright · ", "Windward · ", "Creeper · ", "Wisteria ")
# From base to tip. Six-sided blades retain both shoulders and the central
# bend. The two-face version shares the original base-to-tip diagonal.
HEXAGON = [[0, 4, 6], [4, 10, 6], [10, 12, 6], [10, 16, 12]]
KITE = [[0, 7, 16], [0, 16, 9]]
WILLOW = [[0, 2, 1], [0, 1, 4], [1, 2, 5], [0, 3, 2], [0, 6, 3], [3, 7, 2]]


def small(v, t, ink):
    """Drop unused positions without changing orientation or material slots."""
    ids, lookup = np.unique(t.ravel(), return_inverse=True)
    tri = lookup.reshape(-1, 3).astype("u4")
    assert len(tri) == len(ink) and len(ids) and 0 <= ids.min() <= ids.max() < len(v)
    return v[ids], tri, np.asarray(ink, dtype="u2")


def paired(ends, colors):
    """Join two corresponding samples on opposite sides of a single twig."""
    assert ends.ndim == 3 and ends.shape[2] == 2 and len(ends) == len(colors)
    cells = np.concatenate([ends[:, :-1], ends[:, 1:]], axis=2).reshape(-1, 4)
    t = cells[:, [0, 1, 2, 2, 1, 3]].reshape(-1, 3)
    return t, np.repeat(colors, (ends.shape[1] - 1) * 2)


def folded(v, t, ink, level, row=False, mat=False):
    """Reduce only known 17-vertex, 20-triangle leaves, never their stems."""
    assert level in (0, 1, 2)
    if level == 2 and not row:
        return None
    assert len(t) == len(ink) and len(t) and len(t) % 20 == 0
    assert not (row and mat)
    groups = t.reshape(-1, 20, 3)
    first = groups.min(axis=(1, 2))
    assert first[0] >= 0 and int(first[-1]) + 16 < len(v)
    assert (np.diff(first.astype("i8")) >= 17).all()
    assert (np.ptp(ink.reshape(-1, 20), axis=1) == 0).all()
    relative = groups - first[:, None, None]
    # The two halves share a vein. Blender can triangulate the quads in
    # either direction, but cannot change the anchors of each half.
    assert np.array_equal(relative[:, 0], np.tile([0, 1, 2], (len(first), 1)))
    assert np.array_equal(relative[:, 10], np.tile([0, 2, 3], (len(first), 1)))
    assert (relative[:, [9, 19], :] == [[13, 16, 14], [14, 16, 15]]).all()
    for half in range(2):
        for j in range(4):
            offset = 10 * half + 1 + 2 * j
            faces = relative[:, offset : offset + 2]
            # Both diagonals are legal. The triangles need four distinct
            # corners, and the repeated vertices have to be opposite corners.
            anchor = 1 + half + j * 3
            corners = np.sort(faces, axis=2)
            assert (np.diff(corners, axis=2) > 0).all()
            values = np.sort(corners.reshape(-1, 6), axis=1) - anchor
            assert np.all(
                (values == [0, 0, 1, 3, 4, 4]).all(axis=1)
                | (values == [0, 1, 1, 3, 3, 4]).all(axis=1)
            )
    colors = ink[::20]
    if level == 2:
        # vine_park.broadleaf produces six opposite pairs per lateral twig.
        # Do not close the large gaps between successive lateral branches.
        assert len(first) % 12 == 0
        pairs = first.reshape(-1, 6, 2)
        assert np.allclose(v[pairs[:, :, 0]], v[pairs[:, :, 1]], atol=1e-5, rtol=0)
        # Two 17-point blades, then a four-sided stem with eight vertices.
        # No metric threshold here: wind can bend a whole lateral branch.
        assert (pairs[:, :, 1] == pairs[:, :, 0] + 17).all()
        assert (np.diff(pairs[:, :, 0], axis=1) == 42).all()
        tri, palette = paired(pairs[:, [0, 2, 5]] + 8, colors[::12])
    elif mat and level == 1:
        # Three leaves per rosette in the shallow bed immediately below.
        assert len(first) % 3 == 0
        group = first.reshape(-1, 3)
        assert np.allclose(v[group], v[group[:, :1]], atol=1e-5, rtol=0)
        tri = group + 16
        palette = colors[::3]
    else:
        poly = KITE if level == 1 or mat else HEXAGON
        tri = (first[:, None, None] + np.asarray(poly, "u4")).reshape(-1, 3)
        palette = np.repeat(colors, len(poly))
    return small(v, tri, palette)


def willow(v, t, ink, level):
    """Sample along the hanging shoots instead of closing the whole crown."""
    assert level in (0, 1, 2) and len(t) == len(ink)
    # Rods and ground leaves can use the same surface as hanging blades.
    # Match the complete index pattern including the later shoulder range.
    first = np.flatnonzero((t[:, 0] + 2 == t[:, 1]) & (t[:, 0] + 1 == t[:, 2]))
    first = first[first <= len(t) - 6]
    rows = first[:, None] + np.arange(6)
    faces = t[rows].reshape(-1, 18)
    layout = np.ravel(WILLOW)
    blades = faces[:, np.unique(layout, return_index=True)[1]]
    matches = np.all(blades[:, layout] == faces, axis=1)
    matches &= np.ptp(ink[rows], axis=1) == 0
    # Only retain the repeated roots. The litter at the foot has a distinct
    # base per blade. No threshold on how low a hanging branch can reach.
    ids = blades[matches]
    colors = ink[first[matches]]
    assert len(ids) and ids.min() >= 0 and ids.max() < len(v)
    assert (np.diff(np.sort(ids, axis=1), axis=1) > 0).all()
    roots = v[ids[:, 0]]
    same = np.all(roots[:-1] == roots[1:], axis=1)
    doubled = np.r_[False, same] | np.r_[same, False]
    ids, colors = ids[doubled], colors[doubled]
    assert len(ids) and len(ids) % 36 == 0
    stems = ids.reshape(-1, 18, 2, 8)
    assert (v[stems[:, :, 0, 0]] == v[stems[:, :, 1, 0]]).all()
    # The original four points of each opposite blade precede the six
    # stem vertices. Extra shoulders are in a separate range of indices.
    assert (stems[:, :, 1, 0] == stems[:, :, 0, 0] + 4).all()
    assert (np.diff(stems[:, :, 0, 0], axis=1) == 14).all()
    assert (np.diff(v[stems[:, :, 0, 0], 2], axis=1) < 0).all()
    if level == 0:
        tri = ids[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
        palette = np.repeat(colors, 2)
    else:
        selection = [0, 5, 11, 17] if level == 1 else [0, 17]
        tri, palette = paired(stems[..., 1][:, selection], colors[::36])
    return small(v, tri, palette)


# Blueprint order from boulevard_trees.sprig and venation.patterns. A fan
# and a palmate blade do not share the same midrib or point of attachment.
def radial(count):
    return [[i, (i + 1) % count, count] for i in range(count)]


BOULEVARD = {
    "Maple": (radial(10), [[0, 1, 5], [0, 5, 9]]),
    "Ginkgo": ([[0, 1, 2], [0, 2, 3], [0, 3, 4]], [[0, 1, 3], [0, 3, 4]]),
    "Camphor": (radial(6), [[0, 2, 3], [0, 3, 4]]),
    "Tree": (WILLOW, [[0, 2, 1], [0, 3, 2]]),
}
HEDGES = ("Laurel", "Photinia", "Azalea", "Pittosporum", "Hedgerow")


def avenue(v, t, ink, name):
    """Keep one pair of faces for every complete high-level leaf."""
    habit, _, variant = name.partition(" ")
    if habit not in BOULEVARD or not variant.isdecimal():
        return None
    template, outline = BOULEVARD[habit]
    batch = len(template)
    assert len(t) == len(ink) and len(t) > 0 and len(t) % batch == 0
    faces = t.reshape(-1, batch * 3)
    assert np.all(np.ptp(ink.reshape(-1, batch), axis=1) == 0)
    # Canopy refinements append shoulders at the end of the mesh. Match
    # their actual indices rather than assuming a contiguous triangle fan.
    layout = np.ravel(template)
    ids = faces[:, np.unique(layout, return_index=True)[1]]
    assert np.all(ids[:, layout] == faces)
    assert np.all(np.diff(np.sort(ids, axis=1), axis=1) > 0)
    assert 0 <= ids.min() <= ids.max() < len(v)
    tri = ids[:, outline].reshape(-1, 3)
    colors = np.repeat(ink[::batch], 2)
    return small(v, tri, colors)


def hedge(v, t, ink):
    """Filter sub-millimetre midribs interspersed with the 17-point blades."""
    starts = np.flatnonzero((t[:, 0] + 1 == t[:, 1]) & (t[:, 0] + 2 == t[:, 2]))
    starts = starts[starts <= len(t) - 20]
    first = starts[(t[starts + 10] == t[starts, 0, None] + [0, 2, 3]).all(axis=1)]
    # leafwork.blade optionally appends five quads made of six left/right
    # point pairs along the vein. A missing blade must not become a gap.
    spacing = np.diff(np.r_[first, len(t)])
    assert len(first) and first[0] == 0 and np.isin(spacing, (20, 30)).all()
    extras = first[spacing == 30]
    if len(extras):
        mid = extras[:, None] + np.arange(20, 30)
        start = t[extras, 0] + 17
        assert (np.ptp(ink[mid], axis=1) == 0).all()
        for i in range(5):
            rib = t[mid[:, 2 * i : 2 * i + 2]].reshape(-1, 6)
            target = start + 2 * i
            assert (rib.min(axis=1) == target).all() and (
                rib.max(axis=1) == target + 3
            ).all()
            assert (
                np.count_nonzero(np.diff(np.sort(rib, axis=1), axis=1), axis=1) == 3
            ).all()
    blades = (first[:, None] + np.arange(20)).ravel()
    return folded(v, t[blades], ink[blades], 1)
