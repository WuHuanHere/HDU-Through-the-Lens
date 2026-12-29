"""Fit a clothed student from the CC0 MakeHuman / MPFB hm08 data.

Only numeric geometry crosses into Blender. The rest shape is never exported
on its own. Local +Y faces forward, +Z is up, the pelvis is at the origin.
"""

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import re

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

CACHE = Path(__file__).resolve().parents[1] / "assets/cache/cast"
SIDES = ("L", "R")
TORSO = ("hip", "lumbar", "rib", "neck", "head")
LIMBS = ("thigh", "shin", "shoe", "arm", "forearm", "palm", "fingers", "tips", "thumb")
JOINTS = TORSO + tuple(k + "." + side for side in SIDES for k in LIMBS)


@lru_cache(None)
def mesh(path, body=False):
    v, t, f, u = [], [], [], []
    group = None
    for row in path.read_text().splitlines():
        a = row.split()
        if not a:
            continue
        if a[0] == "v":
            v.append(a[1:4])
        if a[0] == "vt":
            t.append(a[1:3])
        if a[0] == "g":
            group = a[1]
        if a[0] == "f" and (not body or group == "body"):
            assert len(a) == 5
            pairs = [pt.split("/") for pt in a[1:]]
            f.append([i[0] for i in pairs])
            u.append([i[1] for i in pairs])
    f = np.array(f, dtype=np.int32) - 1
    coords = np.array(t, dtype=np.float32)[np.array(u, dtype=np.int32) - 1]
    assert np.isfinite(coords).all()
    return np.array(v, dtype=float), f, coords


@lru_cache(None)
def rig():
    result = json.loads((CACHE / "rig/default.mhskel").read_text())
    assert result["license"] == "CC0"
    return result


def group(name):
    base = name.split(".")[0]
    side = name[-2:]
    for prefix, dest in (
        ("upperleg", "thigh"),
        ("lowerleg", "shin"),
        ("foot", "shoe"),
        ("toe", "shoe"),
        ("upperarm", "arm"),
        ("lowerarm", "forearm"),
        ("wrist", "palm"),
        ("metacarpal", "palm"),
        ("finger1", "thumb"),
        ("finger", "fingers" if base.endswith("-1") else "tips"),
    ):
        if name.startswith(prefix):
            return dest + side
    if base in ("root", "pelvis", "spine05"):
        return "hip"
    if base in ("spine04", "spine03", "spine02"):
        return "lumbar"
    if base in ("spine01", "clavicle", "shoulder01", "breast"):
        return "rib"
    return "neck" if base.startswith("neck") else "head"


@lru_cache(None)
def weights():
    src = json.loads((CACHE / "rig/default_weights.mhw").read_text())
    assert src["license"] == "CC0"
    out = np.zeros((19158, len(JOINTS)))
    for name, pairs in src["weights"].items():
        if pairs:
            i, w = np.asarray(pairs).T
            out[i.astype(int), JOINTS.index(group(name))] += w
    assert (out.sum(axis=1) > 0).all()
    return out / out.sum(axis=1, keepdims=True)


@lru_cache(None)
def target(name):
    t = np.loadtxt(CACHE / "rig" / (name + ".target"))
    return t[:, 0].astype(int), t[:, 1:]


def sections(f, n):
    edges = np.stack((f.ravel(), np.roll(f, 1, axis=1).ravel()))
    g = coo_matrix((np.ones(edges.shape[1]), edges), shape=(n, n))
    return connected_components(g, directed=False)[1]


@lru_cache(None)
def garment(folder, name):
    path = CACHE / folder / name / name
    text = path.with_suffix(".mhclo").read_text()
    assert "CC0" in text and "basemesh hm08" in text
    coord = {}
    rows = []
    before, _, after = text.partition("delete_verts")
    for line in before.splitlines():
        a = line.split()
        if a and a[0].endswith("_scale"):
            coord[a[0][0]] = (int(a[1]), int(a[2]), float(a[3]))
        if a and a[0].isdigit():
            rows.append(a)
    it = np.array(rows, dtype=float)
    cover = np.zeros(19158, bool)
    for start, end in re.findall(r"(\d+)(?:\s*-\s*(\d+))?", after):
        cover[int(start) : int(end or start) + 1] = True
    v, f, uv = mesh(path.with_suffix(".obj"))
    assert it.shape == (len(v), 9), name
    return it[:, :3].astype(int), it[:, 3:6], it[:, 6:], coord, f, uv, cover, sections(f, len(v))


@dataclass
class Sewn:
    pos: np.ndarray
    wt: np.ndarray
    faces: np.ndarray
    uv: np.ndarray
    material: np.ndarray
    component: np.ndarray
    cover: np.ndarray

    def trim(self):
        keep = self.material != ""
        mapping, index = np.unique(self.faces[keep].ravel(), return_inverse=True)
        assert len(mapping)
        return (
            self.pos[mapping],
            self.wt[mapping],
            index.reshape(-1, 4),
            self.uv[keep],
            self.material[keep],
        )


@dataclass(frozen=True)
class Fitting:
    female: bool
    height: float
    muscle: float
    shirt: str
    hair: str
    top: str
    bottom: str
    trim: str
    shoe: str = "shoes05"
    bag: str = ""
    athletics: bool = False
    variation: int = 0
    glasses: bool = False


CLOSET = (
    Fitting(
        False,
        1.788,
        0.25,
        "male_casualsuit06",
        "short01",
        "Rice",
        "InkJeans",
        "Oxblood",
        bag="Nightpack",
    ),
    Fitting(
        False,
        1.744,
        0.4,
        "male_casualsuit02",
        "short02",
        "Sea",
        "Khaki",
        "Rice",
        "shoes06",
        "Slatepack",
        glasses=True,
    ),
    Fitting(
        True,
        1.663,
        0.24,
        "female_casualsuit01",
        "ponytail01",
        "Jade",
        "Charcoal",
        "Ecru",
        bag="Moss",
        variation=1,
        glasses=True,
    ),
    Fitting(
        True, 1.625, 0.15, "female_casualsuit01", "bob02", "Ecru", "BlueJeans", "Poppy", bag="Oxblood"
    ),
    Fitting(
        False,
        1.815,
        0.46,
        "male_casualsuit05",
        "short04",
        "Oxblood",
        "BlueJeans",
        "Charcoal",
        variation=2,
    ),
    Fitting(
        False,
        1.761,
        0.20,
        "male_casualsuit06",
        "short03",
        "Navy",
        "Khaki",
        "Rice",
        "shoes06",
        "Clay",
        variation=1,
    ),
    Fitting(
        True, 1.697, 0.34, "female_casualsuit01", "ponytail01", "Clay", "InkJeans", "Navy", variation=2
    ),
    Fitting(
        True,
        1.641,
        0.15,
        "male_casualsuit02",
        "bob02",
        "Iris",
        "InkJeans",
        "Violet",
        bag="Slatepack",
        variation=1,
        glasses=True,
    ),
)
TEAM = (
    Fitting(
        False, 1.798, 0.78, "male_casualsuit06", "short01", "Poppy", "Charcoal", "Rice", athletics=True
    ),
    Fitting(
        False,
        1.742,
        0.59,
        "male_casualsuit04",
        "short02",
        "Sea",
        "Navy",
        "Lemon",
        "shoes06",
        athletics=True,
        variation=1,
    ),
    Fitting(
        False,
        1.825,
        0.73,
        "male_casualsuit06",
        "short04",
        "Rice",
        "Oxblood",
        "Poppy",
        athletics=True,
        variation=2,
    ),
    Fitting(
        True, 1.69, 0.58, "female_casualsuit01", "ponytail01", "Iris", "Navy", "Milk", athletics=True
    ),
    Fitting(
        False, 1.722, 0.37, "male_casualsuit04", "short03", "Jade", "Charcoal", "Rice", athletics=True
    ),
)


def onehot(n, name):
    w = np.zeros((n, len(JOINTS)))
    w[:, JOINTS.index(name)] = 1
    return w


class Figure:
    def __init__(self, fitting):
        self.fitting = fitting
        base, faces, uv = mesh(CACHE / "base.obj", True)
        self.raw = base.copy()
        variant = (fitting.variation + int(fitting.height * 1000)) % 4
        blend = (0.21, 0.087, 0.345, 0.154)[variant]
        for tag, value in (
            ("female" if fitting.female else "male", 1 - blend),
            ("fneutral" if fitting.female else "neutral", blend),
            ("head-round", (0.32, 0.15, 0.43, 0.08)[variant]),
            ("head-long", (0.0, 0.16, 0.0, 0.29)[variant]),
            ("head-bwj", (0.37, 0.14, 0.02, 0.08)[variant]),
            ("chin-width-decr", (0.16, 0.42, 0.3, 0.08)[variant]),
            ("mouth-smile", 0.124 if fitting.athletics else (0.29, 0.47, 0.38, 0.51)[variant]),
            ("mouth-scale-vert-decr", 0.23),
            ("mouth-scale-horiz-incr", (0.07, 0.23, 0.04, 0.12)[variant]),
            ("l-eye-height2-incr", 0.285),
            ("r-eye-height2-incr", 0.285),
            ("l-eye-scale-incr", 0.136),
            ("r-eye-scale-incr", 0.136),
            ("nose-scale-horiz-decr", (0.17, 0.01, 0.29, 0.15)[variant]),
            ("toned" if fitting.female else "muscle", fitting.muscle),
            ("less", 0 if fitting.female else 0.095),
        ):
            ids, delta = target(tag)
            self.raw[ids] += delta * value
        j = rig()["joints"]
        # Adjust adult stature after body morphs, with a little independent
        # variation in shoulder width. hm08 coordinates are decimetres, Y up.
        self.pivot = self.raw[j["root____tail"]].mean(axis=0)
        self.ratio = fitting.height / np.ptp(self.raw[:13380, 1])
        self.raw[:, 0] *= (0.976, 1.017, 1.039)[fitting.variation]
        self.v = self.local(self.raw)
        self.p = {k: self.v[ix].mean(axis=0) for k, ix in j.items()}
        self.parts = {}
        cover = np.zeros(len(base), bool)
        for kind, folder, name in (
            ("uniform", "clothes", fitting.shirt),
            ("trainer", "clothes", fitting.shoe),
            ("hair", "hair", fitting.hair),
            ("eye", "eyes", "high-poly"),
            ("brow", "eyebrows", "eyebrow005" if fitting.female else "eyebrow007"),
        ):
            item = self.fit(folder, name)
            if kind == "uniform":
                self.dress(item)
            elif kind == "trainer":
                self.shoes(item)
            else:
                item.wt = onehot(len(item.pos), "head")
                item.material[:] = {"eye": "IrisBrown", "hair": fitting.hair, "brow": name}[kind]
            if kind == "eye":
                # hm08 also provides a transparent corneal cap. Use the
                # underlying sclera with a clear coat for the same highlight.
                cap = item.uv[:, :, 0].min(axis=1) > 0.85
                cap &= item.uv[:, :, 1].max(axis=1) < 0.14
                item.material[cap] = ""
            cover |= item.cover
            self.parts[kind] = item
        # Remove the covered faces from the character, not just the render.
        # Clothes have an independent shell. Keep a one-face band under cuffs.
        material = np.full(len(faces), "StudentF" if fitting.female else "StudentM", dtype="<U28")
        material[cover[faces].all(axis=1)] = ""
        # Make a narrow seam allowance inside the sleeve. Sharp elbow
        # flexion can otherwise expose a pinprick of arm at the shoulder.
        arm = weights()[:, [JOINTS.index("arm." + side) for side in SIDES]].sum(axis=1)
        armpit = (self.v[:, 2] > 0.393 * fitting.height / 1.78) & (arm > 0.06)
        material[armpit[faces].all(axis=1)] = ""
        self.parts["visible"] = Sewn(
            self.v, weights(), faces, uv, material, np.zeros(len(base), int), cover
        )
        if fitting.athletics and not fitting.female:
            from performance_wear import singlet

            singlet(self)
        self.combine()

    def local(self, v):
        return (v - self.pivot)[:, [0, 2, 1]] * self.ratio * (-1, 1, 1)

    def at(self, name, tail=False):
        return self.p[name + ("____tail" if tail else "____head")]

    def fit(self, folder, name):
        i, w, off, scale, f, uv, cover, lab = garment(folder, name)
        scales = np.ones(3)
        for tag, (a, b, d) in scale.items():
            k = "xyz".index(tag)
            scales[k] = abs(self.raw[a, k] - self.raw[b, k]) / d
        rest = self.local(np.einsum("ij,ijk->ik", w, self.raw[i]) + off * scales)
        wt = np.einsum("ij,ijk->ik", w, weights()[i])
        wt = wt.clip(0, 1)
        wt /= wt.sum(axis=1, keepdims=True)
        return Sewn(rest, wt, f, uv, np.full(len(f), name, dtype="<U28"), lab, cover.copy())

    def dress(self, part):
        fit = self.fitting
        x, y, z = part.pos.T
        # Classify connected cloth shells by the height they span, not UV
        # chart layouts. This keeps jacket piping and cuffs attached.
        upper = np.zeros(len(z), bool)
        for j in np.unique(part.component):
            mask = part.component == j
            upper[mask] = z[mask].mean() > 0.09
        top = upper[part.faces[:, 0]]
        assert top.any() and (~top).any()
        part.material[:] = np.where(top, fit.top, fit.bottom)
        if fit.athletics:
            # Keep the full T-shirt. Shorten the trouser shell at the thigh
            # and ease the lower edge away from the quadriceps.
            cutoff = -0.214 * fit.height / 1.78
            z0 = z[part.faces].mean(axis=1)
            part.material[~top & (z0 < cutoff)] = ""
            face = part.faces[(part.material != "") & ~top]
            edges = np.stack((face.ravel(), np.roll(face, 1, axis=1).ravel()), axis=1)
            pair, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
            rim = np.unique(pair[count == 1].ravel())
            hem = rim[z[rim] < -0.1]
            assert len(hem) >= 12
            z[hem] = cutoff + 0.015 * np.abs(x[hem]) / 0.19
            part.cover[self.v[:, 2] < cutoff + 0.047] = False
            lower = (~upper) & (z < -0.044)
            y[lower] = 0.006 + (y[lower] - 0.006) * 1.078
            x[lower] *= 1.026
            centre = part.pos[part.faces].mean(1)
            side = (abs(centre[:, 0]) > 0.169) & (abs(centre[:, 1]) < 0.044)
            part.material[(part.material != "") & ~top & side] = fit.trim
            # Keep a continuous dyed front and back. Link accent panels to
            # the UV coordinates on the garment rather than face centroids.
            part.material[top] = "Kit" + fit.top
        # Thin real undulations remain locked to the fabric when skinned.
        phase = 61 * z + 9 * x + 1.1 * np.sin(24 * x + 6 * y)
        y += np.where(upper, 0.0019, 0.00091) * np.sin(phase) * (0.61 + 0.37 * np.cos(41 * x + 33 * y))

    def shoes(self, part):
        x, y, z = part.pos.T
        for k in np.unique(part.component):
            mask = part.component == k
            sock = np.ptp(z[mask]) > 0.135
            side = "R" if x[mask].mean() > 0 else "L"
            if sock:
                sockpoly = mask[part.faces[:, 0]]
                part.material[sockpoly] = "Milk" if self.fitting.athletics else self.fitting.bottom
                if not self.fitting.athletics:
                    # Ankle socks sit inside the trouser, below its hem.
                    p = self.at("foot." + side)
                    z[mask] = np.minimum(
                        z[mask], p[2] + 0.006 + 0.285 * np.maximum(z[mask] - p[2] - 0.006, 0)
                    )
                    x[mask] = p[0] + 0.831 * (x[mask] - p[0])
                    y[mask] = p[1] + 0.806 * (y[mask] - p[1])
                blend = np.clip((z[mask] - self.at("foot." + side)[2] - 0.006) / 0.064, 0, 1)[:, None]
                part.wt[mask] = (1 - blend) * onehot(mask.sum(), "shoe." + side) + blend * onehot(
                    mask.sum(), "shin." + side
                )
            else:
                part.wt[mask] = onehot(mask.sum(), "shoe." + side)
                part.material[mask[part.faces[:, 0]]] = self.fitting.shoe
        self.sole = {}
        for side, sign in zip(SIDES, (-1, 1)):
            mask = (part.wt[:, JOINTS.index("shoe." + side)] > 0.999) & (sign * x > 0)
            self.sole[side] = part.pos[mask] - self.at("foot." + side)

    def combine(self):
        self.spans = {}
        coords, wt, f, t, m = [], [], [], [], []
        k = 0
        for tag, part in self.parts.items():
            p, w, faces, uv, material = part.trim()
            coords.append(p)
            wt.append(w)
            f.append(faces + k)
            t.append(uv)
            m.append(material)
            self.spans[tag] = slice(k, k + len(p))
            k += len(p)
        self.coords = np.concatenate(coords)
        self.wt = np.concatenate(wt)
        self.faces = np.concatenate(f)
        self.uv = np.concatenate(t)
        self.material = np.concatenate(m)
        assert abs(self.wt.sum(axis=1) - 1).max() < 1e-5
        assert np.isfinite(self.coords).all()
