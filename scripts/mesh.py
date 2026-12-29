"""Small indexed construction kit. Mesh transport contains plain numeric arrays, no Python bytecode."""

import json
import math
from math import cos, hypot, pi, sin, tau

import numpy as np
from shapely import constrained_delaunay_triangles as cdt
from shapely.geometry.polygon import orient


def polygons(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon":
        if g.area > 0.00001:
            yield orient(g)
    elif hasattr(g, "geoms"):
        for q in g.geoms:
            yield from polygons(q)


def rings(g):
    for p in polygons(g):
        yield p.exterior
        yield from p.interiors


def segments(coords):
    return zip(coords, coords[1:])


class Kit:
    def __init__(self):
        self.info = dict(objects=[], instances=[], text=[])
        self.data = {}

    def mesh(self, group, title, **tags):
        return Builder(self, group, title, tags)

    def instance(self, group, source, p, scale=1, theta=0, **tags):
        self.info["instances"].append([group, source, p, scale, theta, tags])

    def text(self, group, title, p, size, m="gold", angle=0, vertical=False):
        self.info["text"].append([group, title, p, size, m, angle, vertical])

    def write(self, path):
        self.data["manifest"] = np.frombuffer(
            json.dumps(self.info, ensure_ascii=False).encode(), dtype="uint8"
        )
        print(
            "MESHES",
            len(self.info["objects"]),
            "INSTANCES",
            len(self.info["instances"]),
            "VERTS",
            sum(len(a) for k, a in self.data.items() if k.startswith("v")),
            flush=True,
        )
        np.savez(path, **self.data)


class Builder:
    def __init__(self, kit, group, title, tags):
        self.kit = kit
        self.item = [group, title, tags]
        self.v = []
        self.i = []
        self.off = []
        self.f = []
        self.ma = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if not self.f:
            return
        idx = str(len(self.kit.info["objects"]))
        self.kit.info["objects"].append(self.item + [list(self.ma)])
        for k, data in zip("viof", (self.v, self.i, self.off, self.f)):
            self.kit.data[k + idx] = np.array(data, dtype="float32" if k == "v" else "int32")

    def face(self, idx, m):
        self.off.append(len(self.i))
        self.i.extend(idx)
        self.f.append(self.ma.setdefault(m, len(self.ma)))

    def poly(self, points, m):
        n = len(self.v)
        self.v.extend(points)
        self.face(range(n, len(self.v)), m)

    def box(self, x, y, z, w, d, h, m, a=0):
        # z at bottom. Local X along frontage, Y inward.
        if min(w, d, h) <= 0:
            return
        u, v = cos(a) * w * 0.5, sin(a) * w * 0.5
        s, t = -sin(a) * d * 0.5, cos(a) * d * 0.5
        n = len(self.v)
        for zz in [z, z + h]:
            self.v.extend(
                [
                    (x - u - s, y - v - t, zz),
                    (x + u - s, y + v - t, zz),
                    (x + u + s, y + v + t, zz),
                    (x - u + s, y - v + t, zz),
                ]
            )
        self.face([n + 3, n + 2, n + 1, n], m)
        self.face([n + 4, n + 5, n + 6, n + 7], m)
        for j in range(4):
            k = n + (j + 1) % 4
            self.face((n + j, k, k + 4, n + j + 4), m)

    def beam(self, p, q, z, w, h, m):
        u = q[0] - p[0]
        v = q[1] - p[1]
        self.box((p[0] + q[0]) * 0.5, (p[1] + q[1]) * 0.5, z, hypot(u, v), w, h, m, math.atan2(v, u))

    def plane(self, g, z, m):
        for part in polygons(g):
            for t in cdt(part).geoms:
                self.poly([(x, y, z) for x, y in orient(t).exterior.coords[:-1]], m)

    def solid(self, g, z, top, m, cap=None, bottom=True):
        for p in polygons(g):
            idx = {}
            for ring in [p.exterior, *p.interiors]:
                for xy in ring.coords[:-1]:
                    idx[xy] = len(self.v)
                    self.v.extend([(*xy, z), (*xy, top)])
                for a, b in segments(ring.coords):
                    i = idx[a]
                    j = idx[b]
                    self.face([i, j, j + 1, i + 1], m)
            for t in cdt(p).geoms:
                a, b, c = [idx[xy] for xy in orient(t).exterior.coords[:-1]]
                self.face([a + 1, b + 1, c + 1], cap or m)
                if bottom:
                    self.face([c, b, a], m)

    def rod(self, p, q, r, m, n=8, end=None):
        x, y, z = p
        u, v, w = q[0] - x, q[1] - y, q[2] - z
        length = math.sqrt(u * u + v * v + w * w)
        if length < 1e-6:
            return
        u /= length
        v /= length
        w /= length
        l = hypot(u, v)
        a, b = (-v / l, u / l) if l > 1e-8 else (1.0, 0.0)
        i = len(self.v)
        for offset in range(n):
            f = tau * offset / n
            dx = a * cos(f) - w * b * sin(f)
            dy = b * cos(f) + w * a * sin(f)
            dz = (u * b - v * a) * sin(f)
            for (X, Y, Z), rad in ((p, r), (q, r if end is None else end)):
                self.v.append((X + dx * rad, Y + dy * rad, Z + dz * rad))
        self.face(range(i + 2 * n - 2, i - 1, -2), m)
        self.face(range(i + 1, i + 2 * n, 2), m)
        for j in range(n):
            a = i + 2 * j
            b = i + 2 * ((j + 1) % n)
            self.face((a, b, b + 1, a + 1), m)

    def cyl(self, x, y, z, h, r, m, n=24, end=None):
        self.rod((x, y, z), (x, y, z + h), r, m, n, end)

    def ring(self, x, y, z, r, width, h, m, n=64):
        for j in range(n):
            a = tau * (j + 0.5) / n
            self.box(
                x + r * cos(a),
                y + r * sin(a),
                z,
                2 * r * math.tan(pi / n) * 1.004,
                width,
                h,
                m,
                a + pi / 2,
            )

    def wire(self, path, r, m, n=6):
        for a, b in segments(path):
            self.rod(a, b, r, m, n)

    def frame(self, p, q):
        return Side(self, p, q)


class Side:
    def __init__(self, b, p, q):
        self.b = b
        self.p = p
        self.a = math.atan2(q[1] - p[1], q[0] - p[0])
        self.u = cos(self.a)
        self.v = sin(self.a)
        self.length = math.dist(p, q)

    def point(self, x, out):
        return self.p[0] + x * self.u + out * self.v, self.p[1] + x * self.v - out * self.u

    def box(self, x, out, z, w, d, h, m):
        self.b.box(*self.point(x, out), z, w, d, h, m, self.a)
