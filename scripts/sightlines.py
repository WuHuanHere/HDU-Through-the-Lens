"""World-space grid accelerating short, finite tests against evaluated scene geometry.
This object is for an audit only. No edits or changes of visibility are made to the scene.
"""

from collections import defaultdict
from math import floor

from mathutils import Vector
from mathutils.bvhtree import BVHTree


class LocalRays:
    def __init__(self, s, graph, extent, pitch=9.0):
        self.graph = graph
        self.cache = {}
        self.cells = defaultdict(list)
        self.pitch = pitch
        self.calls = 0
        self.intersections = 0
        x0, y0, z0, x1, y1, z1 = extent
        # Do not silently lose particle/geometry-node systems in a future edition.
        assert not any(o.is_instancer for o in s.objects)
        for o in s.objects:
            if o.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META") or not o.visible_get():
                continue
            obj = o.evaluated_get(graph)
            mat = obj.matrix_world.copy()
            pts = [mat @ Vector(c) for c in obj.bound_box]
            x, y, z = zip(*pts)
            a, b, c, d, e, f = (
                min(x) - 0.002,
                min(y) - 0.002,
                min(z) - 0.002,
                max(x) + 0.002,
                max(y) + 0.002,
                max(z) + 0.002,
            )
            if x0 > d or y0 > e or z0 > f or x1 < a or y1 < b or z1 < c:
                continue
            record = (a, b, c, d, e, f, o, mat, mat.inverted())
            for cell in self.grid(max(a, x0), max(b, y0), min(x1, d), min(y1, e)):
                self.cells[cell].append(record)
        self.extent = extent

    def grid(self, x0, y0, x1, y1):
        for i in range(floor(x0 / self.pitch), floor(x1 / self.pitch) + 1):
            for j in range(floor(y0 / self.pitch), floor(y1 / self.pitch) + 1):
                yield (i, j)

    def hit(self, p, q, digits=3):
        self.calls += 1
        x0 = min(p.x, q.x)
        x1 = max(p.x, q.x)
        y0 = min(p.y, q.y)
        y1 = max(p.y, q.y)
        z0 = min(p.z, q.z)
        z1 = max(p.z, q.z)
        a, b, c, d, e, f = self.extent
        assert a <= x0 and b <= y0 and c <= z0 and x1 <= d and y1 <= e and z1 <= f
        best = None
        label = None
        dist = float("inf")
        for cell in self.grid(x0, y0, x1, y1):
            for a, b, c, d, e, f, o, mat, inv in self.cells.get(cell, ()):
                if a > x1 or b > y1 or c > z1 or d < x0 or e < y0 or f < z0:
                    continue
                self.intersections += 1
                if o not in self.cache:
                    self.cache[o] = BVHTree.FromObject(o, self.graph)
                v = inv @ p
                dv = inv @ q - v
                pt, _, _, r = self.cache[o].ray_cast(v, dv, dv.length)
                if r is None:
                    continue
                pt = mat @ pt
                gap = (pt - p).length
                if gap < dist:
                    best = pt
                    label = o.name
                    dist = gap
        return (label, tuple(round(x, digits) for x in best)) if best is not None else (None, None)
