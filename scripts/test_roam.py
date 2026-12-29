"""Small, synthetic regression cases for the offline model. No Blender needed."""

import base64
import contextlib
import hashlib
import io
import os
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np
from roam import mesh_packet, surface_shaders
from roam_floor import Floor, lookup, read_layer
from roam_leaves import avenue, folded, hedge, willow
from roam_model import (
    chips,
    index,
    lobes,
    palette,
    planar,
    prisms,
    reorder,
    split_litter,
    truss_components,
    unplanar,
)
from roam_profile import Silhouette, camera, scores
from roam_sun import CUT, RES, WIDTH, X0, X1, Y0, Light, read_light
from roam_surfaces import SIDE, check, combine, compress, slopes
from venation import BLADE, fork

EYE = np.eye(3, 4, dtype="f")[None]
SLOTS = [{"name": "concrete"}, {"name": "lake"}, {"name": "sunleaf"}]
LEAF = np.array([False, False, True])
EXTENT = (0, 0, 16, 10, 10)


class CloseView(unittest.TestCase):
    def test_eye_relative_normals_in_all_visible_passes(self):
        before = Path("docs/roam_shader.js").read_text()
        self.assertEqual(surface_shaders(73), before)
        source = surface_shaders(74)
        self.assertIn("eyeRay=world-eye;", source)
        self.assertEqual(source.count("dFdx(eyeRay)"), 3)
        self.assertEqual(source.count("dFdy(eyeRay)"), 3)
        self.assertNotIn("dFdy(world)", source)
        self.assertIn("gl_Position=clip*vec4(world,1.);", source)
        with self.assertRaises(AssertionError):
            surface_shaders(72)

    def test_very_near_glass(self):
        # Simulated interpolation on a flat pane, 537 m north. Even
        # 32-bit floats at this scale cannot resolve a 27 um gradient.
        uv = np.arange(1, 513, dtype=np.float64)
        y = 537.5 + uv * 0.000027
        coarse = np.diff(y.astype("f"))
        local = np.diff((y - 537.2).astype("f"))
        self.assertGreater(np.ptp(coarse), 0.00005)
        self.assertLess(np.max(np.abs(local - 0.000027)), 1e-7)


def quad(x, y, x2, y2, z=0, slot=0):
    return (
        np.array([[x, y, z], [x2, y, z], [x2, y2, z], [x, y2, z]], "f"),
        np.array([[0, 1, 2], [0, 2, 3]], "i4"),
        np.full(2, slot, "u2"),
    )


class MaterialLayers(unittest.TestCase):
    def test_periodic_height_and_axis_orientation(self):
        heights = np.zeros((8, 8), dtype="u1")
        np.testing.assert_array_equal(slopes(heights, 1, 0.1), 128)
        heights[0, :] = 255
        normal = slopes(heights, 1, 0.1)
        np.testing.assert_array_equal(normal[..., 0], 128)
        # Texture axes point up and right. Derivatives wrap across the seam.
        self.assertTrue((normal[-1, :, 1] < 128).all())
        self.assertTrue((normal[1, :, 1] > 128).all())
        self.assertEqual(int(normal[-1, 0, 1]) + int(normal[1, 0, 1]), 255)
        swapped = slopes(heights.T, 1, 0.1)
        np.testing.assert_array_equal(swapped, normal.transpose(1, 0, 2)[..., ::-1])
        self.assertLess(slopes(heights, 2, 0.1)[1, 0, 1], normal[1, 0, 1])

    def test_tint_roughness_and_receding_mip(self):
        y = np.arange(256, dtype="u1").reshape(16, 16)
        r = np.rot90(y)
        offsets = (y % 5).astype(int) - 2
        tilted = np.stack([138 + offsets, 118 - offsets], axis=-1).astype("u1")
        rgba = combine(y, tilted, r)
        self.assertEqual(rgba.dtype, np.uint8)
        np.testing.assert_array_equal(rgba[..., 3], r)
        np.testing.assert_allclose(rgba.mean(axis=(0, 1))[:3], 128, atol=0.05)
        np.testing.assert_array_equal(rgba[..., 1], 128 + offsets)
        np.testing.assert_array_equal(rgba[..., 2], 128 - offsets)
        self.assertGreater(rgba[..., 0].std(), 29)
        flat = combine(np.full_like(y, 8), tilted, r)
        np.testing.assert_array_equal(flat[..., 0], 128)
        with self.assertRaises(AssertionError):
            combine(y, tilted + 32, r)

    def test_channel_order_hash_and_deflate_boundaries(self):
        layer = np.empty((SIDE, SIDE, 4), "u1")
        layer[:] = [117, 139, 131, 220]
        layer[0, -1] = [30, 126, 127, 201]
        packet, sha = compress(layer)
        np.testing.assert_array_equal(check(packet, sha), layer.transpose(2, 0, 1))
        layer[0, -1, 3] += 1
        other, wrong = compress(layer)
        raw = base64.b64decode(packet)
        for text, signed in (
            (packet, wrong),
            (other, sha),
            (base64.b64encode(raw[:-1]), sha),
            (base64.b64encode(raw + raw), sha),
            (base64.b64encode(zlib.compress(bytes(layer.size + 1))), sha),
        ):
            with self.assertRaises(AssertionError):
                check(text, signed)


class Raster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.lib = Path(cls.temp.name, "raster.so")
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-std=c++17",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O3",
                "-fPIC",
                "-shared",
                "scripts/roam_floor.cpp",
                "scripts/roam_sun.cpp",
                "scripts/roam_profile.cpp",
                "-o",
                cls.lib,
            ],
            check=True,
        )

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.floor = Floor(SLOTS, EXTENT, self.lib)

    def cover(self, part, group="04 Walk", pose=EYE):
        self.floor.batch(*part, group, "", pose, LEAF)

    def read(self):
        with contextlib.redirect_stdout(io.StringIO()):
            _, mask = self.floor.finish(self.path)
        actual = read_layer(self.path, "floor", EXTENT)
        np.testing.assert_array_equal(actual[2], mask)
        return mask

    def test_water_stays_below_bridge_and_steps(self):
        self.cover(quad(0, 0, 13, 10, 0))
        self.cover(quad(5, 0, 8, 10, -0.326, 1))
        self.cover(quad(5, 4, 8, 6, 0.25))
        self.cover(quad(8, 4, 9, 6, 0.42))
        self.cover(quad(9, 4, 10, 6, 0.59))
        self.cover(quad(9, 4, 10, 6, 3), "High roof")
        self.cover(quad(6, 4, 7, 6, 0.86, 2), "Leaves")
        grid = self.read()
        self.assertEqual(
            list(grid[50, 20:141:10]), [0, 0, 0, 25, 25, 25, 42, 59, 0, 0, 0, 253, 253]
        )
        self.assertTrue((grid[20, 50:80] == 254).all())

    def test_tall_wall_continuous_but_overhang_free(self):
        self.cover(quad(0, 0, 16, 10))
        v, t, m = quad(2, 3, 14, 3)
        v[2:, 2] = 6
        self.cover((v, t, m), "Wall")
        self.cover(quad(1, 6, 15, 8, 2.25), "Porch")
        mask = self.read()
        self.assertTrue((mask[30, 20:141] == 255).all())
        self.assertTrue((mask[70, 20:141] == 0).all())

    def test_tall_wall_diagonal_reversed_and_translated(self):
        self.cover(quad(0, 0, 16, 10))
        v, t, m = quad(-10, -10, 10, -10)
        v[[1, 2], 1] = 10
        v[2:, 2] = 14
        move = EYE.copy()
        move[0, 0, 3] = 3
        self.cover((v, t[::-1, ::-1], m), "Wall", move)
        grid = self.read()
        self.assertTrue(all(grid[k, k + 30] == 255 for k in range(1, 99)))
        self.assertEqual(grid[40, 85], 0)

    def test_bad_shapes_and_indices_rejected_before_native_code(self):
        v, t, m = quad(0, 0, 10, 8, 0.1)
        for item in (
            (v[:, :2], t, m),
            (v, t + 1, m),
            (v, t - 1, m),
            (v, t, m + 8),
            (v, t.astype("f"), m),
            (v, t, m[:1]),
            (v * 1e10, t, m),
            (v + np.nan, t, m),
        ):
            with self.assertRaises(ValueError):
                self.cover(item)
        for trans in (EYE[:, :, :3], EYE[0], EYE + np.nan, EYE * 1e5):
            with self.assertRaises(ValueError):
                self.cover((v, t, m), pose=trans)
        self.cover((v, t, m))
        self.read()
        with self.assertRaises(RuntimeError):
            self.cover((v, t, m))

    def test_walk_layer_bounds_and_trailing_bytes(self):
        self.cover(quad(0, 0, 16, 10, 0.1))
        self.read()
        layer = read_layer(self.path, "floor", EXTENT)
        with self.assertRaises(AssertionError):
            lookup(np.array([[-0.001, 2]]), layer, layer)
        path = self.path / "floor.txt"
        path.write_bytes(
            base64.b64encode(base64.b64decode(path.read_bytes()) + b"extra")
        )
        with self.assertRaises(AssertionError):
            read_layer(self.path, "floor", EXTENT)

    def test_leaf_projection_double_sided_clip_and_area(self):
        silhouette = Silhouette(self.lib)
        v, t, _ = quad(-2.1, 2.3, 6.1, 14.2)
        reference = np.zeros((8, 8), dtype="u1")
        reference[2:, :6] = 1
        for tri in (t, t[::-1, ::-1], np.tile(t, (3, 1))):
            actual = silhouette.mask(v[:, :2], tri, 8)
            np.testing.assert_array_equal(actual, reference)
        np.testing.assert_array_equal(silhouette.mask(v @ camera(0, 0), t, 8), 0)
        for pts, faces in (
            (v, t),
            (v[:, :2], t + 1),
            (v[:, :2], t - 1),
            (v[:, :2] + np.inf, t),
        ):
            with self.assertRaises(ValueError):
                silhouette.mask(pts, faces, 8)
        np.testing.assert_allclose(
            camera(37, -12).T @ camera(37, -12), np.eye(2), atol=1e-6
        )
        self.assertEqual(
            scores(np.array([8, 2, 0]), np.array([4, 2, 5])),
            {"iou_percent": 40.0, "lost_percent": 40.0, "added_percent": 50.0},
        )

    def test_sun_projection_and_nearest_surface(self):
        # (x,y,2) projects to (x-1.5,y), on either side of the atlas seam.
        ray = [0.6, 0, 0.8]
        light = Light(ray, self.lib)
        v, t, m = quad(1.5, 0, 21.5, 20, 2)
        pose = np.repeat(EYE, 2, axis=0)
        pose[:, 0, 3] = [X0, X1]
        pose[:, 1, 3] = Y0
        light.batch(v, t, m, pose, LEAF)
        light.batch(*quad(0.75, 0, 20.75, 20, 1), pose, LEAF)
        light.batch(*quad(0, 0, 40, 40, 0.2), pose, LEAF)
        # Reversed winding, and a triangle on the other side of the boundary.
        light.batch(v, t[:, ::-1], m, pose, LEAF)
        width = int(20 * RES)
        for a, b in ((0, CUT), (CUT, WIDTH)):
            self.assertTrue((light.map[:width, a : a + width] == 512).all())
            self.assertEqual(np.count_nonzero(light.map[:, a:b]), width**2)
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = light.finish(self.path)
        self.assertEqual(read_light(self.path, ray)[0], receipt)
        with self.assertRaises(AssertionError):
            read_light(self.path, [0, 0, 1])

    def test_sun_slope_and_skipped_faces(self):
        light = Light([0, 0, 1], self.lib)
        v, t, m = quad(0, 0, 4, 4, 1)
        v[[1, 2], 2] = 5
        light.batch(v, t, m, EYE, LEAF)
        row, col = round(-Y0 * RES), round(-X0 * RES)
        wanted = np.rint((1 + (np.arange(10) + 0.5) / RES) * 256)
        np.testing.assert_array_equal(
            light.map[row : row + 10, col : col + 10], np.tile(wanted, (10, 1))
        )
        light.batch(*quad(900, 0, 950, 150, 1), EYE, LEAF)
        self.assertEqual(light.faces, 2)
        with self.assertRaises(ValueError):
            Light([0.45, 0.36, 0], self.lib)


class Leaves(unittest.TestCase):
    @staticmethod
    def shoots():
        # Two separate twigs, alternating quad diagonals from the source.
        coords, faces = fork()
        verts = np.zeros((12 * 42 + 8, 3), "f")
        triangles, tones = [], []
        for twig in range(2):
            for j in range(6):
                for side in range(2):
                    a = (twig * 6 + j) * 42 + side * 17 + twig * 8
                    for i, (x, y) in enumerate(coords):
                        verts[a + i] = (
                            10 * twig + (side - 0.5) * y,
                            j + x * 0.1,
                            y * 0.1,
                        )
                    for f in faces:
                        if len(f) == 3:
                            triangles.append(a + np.array(f))
                        else:
                            q = np.roll(f, j % 2)
                            triangles.extend(a + q[[[0, 1, 2], [2, 3, 0]]])
                    tones.extend([2 + twig] * 20)
        return verts, np.asarray(triangles, "u4"), np.array(tones, "u2")

    @staticmethod
    def pendant():
        # Source shoulders are appended separately. Each twig has 18 pairs.
        verts = np.zeros((36 * (14 + 8), 3), "f")
        triangles, tones = [], []
        for k in range(36):
            branch, j = divmod(k, 18)
            for side in range(2):
                a = 14 * k + 4 * side
                b = 14 * 36 + 8 * k + 4 * side
                ids = np.r_[a : a + 4, b : b + 4]
                verts[ids, 0] = branch * 10
                verts[ids, 2] = 4 - j * 0.15
                verts[ids[1:], 0] += (side - 0.5) * 0.13
                verts[ids[2], 2] -= 0.14
                triangles.extend(ids[BLADE])
                tones.extend([branch + 4] * 6)
        return verts, np.array(triangles, "u4"), np.array(tones, "u2")

    def test_leaf_palette_keeps_opaque_blades_and_cluster_tints_separate(self):
        samples = [dict(p, rgb=[0.104, 0.278, 0.036]) for p in SLOTS]
        samples.append({"name": "custom", "leaf": True, "rgb": [0.19, 0.21, 0.16]})
        rgba, mapping = palette(samples)
        colors = np.reshape(rgba, (-1, 4))
        self.assertEqual(mapping.tolist(), [0, 1, 4, 5])
        self.assertEqual(colors[:, 3].tolist(), [6, 2, 4, 4, 15, 15])
        np.testing.assert_array_equal(colors[2:4, :3], colors[4:, :3])

    def test_six_pairs_per_side_branch_with_independent_material(self):
        v, t, m = self.shoots()
        self.assertIsNone(folded(v, t, m, 2))
        for level, n in enumerate((96, 48, 8)):
            p, faces, ink = folded(v, t, m, level, row=True)
            self.assertTrue(set(map(tuple, p)) <= set(map(tuple, v)))
            self.assertEqual(faces.shape, (n, 3))
            np.testing.assert_array_equal(ink, np.repeat([2, 3], n // 2))
            self.assertTrue((p[faces[ink == 2], 0] < 1).all())
            self.assertTrue((p[faces[ink == 3], 0] > 9).all())

    def test_invalid_quads_tints_and_missing_pairs_rejected(self):
        v, t, m = self.shoots()
        for i in (0, 1, 9, 10, 16, 19):
            wrong = t.copy()
            wrong[i, 0] = wrong[i, 1]
            with self.assertRaises(AssertionError):
                folded(v, wrong, m, 0)
        reshuffled = t.copy()
        reshuffled[1:3] = [[1, 1, 5], [2, 4, 5]]
        with self.assertRaises(AssertionError):
            folded(v, reshuffled, m, 0)
        with self.assertRaises(AssertionError):
            folded(v, t[40:-40], m[40:-40], 2, row=True)
        with self.assertRaises(AssertionError):
            folded(v, t, np.roll(m, 1), 1)
        with self.assertRaises(AssertionError):
            folded(v, t[40:280], m[40:280], 2, row=True)
        with self.assertRaises(AssertionError):
            folded(v, t, m, 1, mat=True)
        v[17, 0] += 0.03
        with self.assertRaises(AssertionError):
            folded(v, t, m, 2, row=True)

    def test_hanging_pairs_share_root_but_never_span_separate_stems(self):
        v, t, m = self.pendant()
        for level, n in enumerate((144, 12, 4)):
            p, faces, ink = willow(v, t, m, level)
            self.assertEqual(faces.shape, (n, 3))
            np.testing.assert_array_equal(ink, np.repeat([4, 5], n // 2))
            self.assertTrue((p[faces[ink == 4], 0] < 1).all())
            self.assertTrue((p[faces[ink == 5], 0] > 9).all())
        for a, b in ((t[12:228], m[12:228]), (t[:-1], m[:-1]), (t, np.roll(m, 1))):
            with self.assertRaises(AssertionError):
                willow(v, a, b, 1)
        v[42:50, 2] += 2.0
        with self.assertRaises(AssertionError):
            willow(v, t, m, 2)

    def test_fan_and_folded_shoulders_do_not_change_branch_color(self):
        fan = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])
        t = np.r_[fan, fan + 8]
        v = np.arange(39, dtype="f").reshape(-1, 3)
        m = np.repeat([2, 3], 3)
        p, cuts, colors = avenue(v, t, m, "Ginkgo 0")
        self.assertEqual(colors.tolist(), [2, 2, 3, 3])
        self.assertIsNone(avenue(v, t, m, "Tree line 1"))
        np.testing.assert_array_equal(p[cuts[0]], v[[0, 1, 3]])
        wrong = t.copy()
        wrong[1, 0] = 1
        for faces, ink in ((wrong, m), (t[:-1], m[:-1]), (t, np.roll(m, 1))):
            with self.assertRaises(AssertionError):
                avenue(v, faces, ink, "Ginkgo 1")
        v, t, m = self.pendant()
        shade = avenue(v, t, m, "Tree 2")
        self.assertEqual(len(shade[1]), 144)
        np.testing.assert_array_equal(shade[2], np.repeat([4, 5], 72))

    def test_interleaved_leaf_veins(self):
        v, t, _ = self.shoots()
        rib = np.array([[[0, 2, 3], [0, 3, 1]]]) + np.arange(17, 27, 2)[:, None, None]
        faces = np.vstack((t[:20], rib.reshape(-1, 3), t[:20] + 29))
        ink = np.repeat([2, 4, 3], [20, 10, 20])
        _, cuts, colors = hedge(v, faces, ink)
        self.assertEqual(cuts.shape, (4, 3))
        self.assertEqual(colors.tolist(), [2, 2, 3, 3])
        faces[24, 0] = 0
        with self.assertRaises(AssertionError):
            hedge(v, faces, ink)


class Mesh(unittest.TestCase):
    def test_far_crown_uses_leaves_without_filling_the_fork(self):
        # Two separate branches and an empty gap around the trunk.
        rng = np.random.default_rng(101)
        vertices = rng.normal(0, 0.18, (2400, 3)).astype("f")
        vertices[:1200, 0] -= 4
        vertices[1200:, 0] += 4
        triangles = np.arange(len(vertices), dtype="u4").reshape(-1, 3)
        paint = np.repeat([3, 8], 400).astype("u2")
        v, t, m = lobes(vertices, triangles, paint, np.random.default_rng(36))
        self.assertTrue(set(map(tuple, v)) <= set(map(tuple, vertices)))
        self.assertEqual(set(m), {3, 8})
        self.assertTrue((v[t[m == 3], 0] < -3).all())
        self.assertTrue((v[t[m == 8], 0] > 3).all())
        for a, b in zip(
            (v, t, m),
            lobes(vertices, triangles, paint, np.random.default_rng(36)),
            strict=True,
        ):
            np.testing.assert_array_equal(a, b)

    def test_corner_material_seams_survive_indexing(self):
        v, t, m = quad(-18, 0, 8, 42, 0.2)
        m[1] = 1
        verts, ind, base, step = index(v, t, m, [0.001] * 3)
        verts, ind = reorder(verts, ind)
        self.assertEqual(len(verts), 6)
        np.testing.assert_array_equal(verts[ind, 3], np.repeat(m[:, None], 3, axis=1))
        np.testing.assert_allclose(verts[ind, :3] * step + base, v[t], atol=0.00051)

    def test_planes_and_complete_mesh_packet(self):
        rng = np.random.default_rng(17)
        for n in (19, 65535, 65536):
            v = rng.integers(0, 65536, (n, 4), dtype="<u2")
            v[:, 3] %= 3
            t = rng.integers(0, n, (9, 3), dtype="<u2" if n < 65536 else "<u4")
            raw = planar(v) + planar(t)
            for mat, offset in ((v, 0), (t, v.nbytes)):
                check, end = unplanar(raw, offset, *mat.shape, mat.dtype)
                self.assertEqual(end, offset + mat.nbytes)
                np.testing.assert_array_equal(check, mat)
            pose = EYE.tobytes()
            raw += bytes((-len(raw)) % 4) + pose
            sha = hashlib.sha256(v.tobytes() + t.tobytes() + pose).hexdigest()
            row = [n, [9, 6, 4, 1, 0], 1, [0] * 3, [0.1] * 3, [2] * 3, 4, -1]
            pkt = base64.b64encode(zlib.compress(raw))
            count = mesh_packet(pkt, [len(raw), [row], sha], 3)
            self.assertEqual(count["vertices"], n)
            for size, key, slots in (
                (len(raw) - 1, sha, 3),
                (len(raw), sha, 1),
                (len(raw), "00", 3),
            ):
                with self.assertRaises(AssertionError):
                    mesh_packet(pkt, [size, [row], key], slots)

    def test_all_rod_ends_and_bad_material(self):
        t = prisms(7, 12)
        v = np.zeros((12 * 14, 3))
        m = np.arange(12).repeat(24)
        first, width, palette = truss_components(v, t, m)
        self.assertEqual((width == 14).sum(), 12)
        np.testing.assert_array_equal(first, 14 * np.arange(12))
        np.testing.assert_array_equal(palette, np.arange(12))
        m[-1] = 13
        with self.assertRaises(AssertionError):
            truss_components(v, t, m)

    def test_detached_litter_only(self):
        leaves = np.repeat(np.array([[3.0, 4.0, 6.0]]), 14, axis=0)
        leaves[0, 2] = 0.07
        triangles = np.repeat(np.arange(14)[:, None], 3, axis=1)
        self.assertEqual(split_litter(leaves, triangles, 0).sum(), 1)
        leaves[2, 2] = 0.4
        self.assertFalse(split_litter(leaves, triangles, 0).any())
        rows = [dict(p, rgb=[0.12, 0.15, 0.15]) for p in SLOTS]
        self.assertEqual(chips(rows)[3::4], [6, 2, 4])


if __name__ == "__main__":
    unittest.main()
