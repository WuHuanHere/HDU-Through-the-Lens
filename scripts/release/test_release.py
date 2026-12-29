"""Small offline checks. No workstation data, external downloads or Blender needed."""

import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import public_views, restore, workspace
else:
    import public_views
    import restore
    import workspace

if sys.version_info >= (3, 14):
    if __package__:
        from . import portable_blend as blend
    else:
        import portable_blend as blend

DATA = b"example media with no personal information"


class Response(io.BytesIO):
    def __init__(self, offset=0):
        super().__init__(DATA[offset:])
        self.status = 206 if offset else 200
        self.headers = {"Content-Length": str(len(DATA) - offset)}
        if offset:
            self.headers["Content-Range"] = (
                f"bytes {offset}-{len(DATA) - 1}/{len(DATA)}"
            )


class Source:
    def __init__(self, ignore_range=False):
        self.ignore_range = ignore_range
        self.offsets = []

    def open(self, req, timeout):
        offset = int(req.headers.get("Range", "bytes=0-").split("=")[1].strip("-"))
        self.offsets.append(offset)
        return Response(0 if self.ignore_range else offset)


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.r = {
            "path": "output/test/样片.mp4",
            "tag": "hdu76-cinema",
            "asset": "item.mp4",
            "group": "cinema",
            "bytes": len(DATA),
            "sha256": hashlib.sha256(DATA).hexdigest(),
        }
        self.dest = self.base / self.r["path"]
        self.dest.parent.mkdir(parents=True)

    def manifest(self, rows):
        p = self.base / "manifest.json"
        p.write_text(json.dumps({"repo": restore.REPO, "version": 1, "files": rows}))
        return restore.load(p)

    def test_manifest(self):
        self.assertEqual(self.manifest([self.r]), [self.r])
        with self.assertRaises(ValueError):
            self.manifest([self.r, self.r])
        for key, bad in [
            ("path", "../../elsewhere.mp4"),
            ("path", "output/../elsewhere.mp4"),
            ("path", "output/path:stream.mp4"),
            ("path", "output/path\\other.mp4"),
            ("path", "renders/shot.mp4"),
            ("asset", "evil?x.mp4"),
            ("tag", "//external"),
            ("asset", "item.zip"),
            ("sha256", "f" * 63),
            ("bytes", -1),
            ("bytes", True),
        ]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                self.manifest([{**self.r, key: bad}])

    def test_profiles_only_when_complete(self):
        for key, names in restore.PROFILES.items():
            with self.subTest(key=key):
                rows = [{"asset": name} for name in names]
                self.assertIn(key, restore.available_profiles(rows))
                self.assertNotIn(key, restore.available_profiles(rows[1:]))
                self.assertNotIn(key, restore.available_profiles([*rows, rows[0]]))

    def test_daybreak_scopes(self):
        for key in ("daybreak", "daybreak-edit", "daybreak-stage"):
            self.assertIn("daybreak-credits.txt", restore.PROFILES[key])
        related = set(restore.PROFILES["daybreak"] + restore.PROFILES["daybreak-edit"])
        self.assertEqual(len(related), 7)
        self.assertIn("xiasha76-cut-daybreak.blend", related)
        self.assertNotIn("xiasha76-daybreak-b.blend", related)
        self.assertFalse(any("frames" in f or f.endswith(".zip") for f in related))

    def test_only_reviewed_screening_pack(self):
        with self.checkout():
            archive = Path("output/HDU-Daybreak-76.zip")
            archive.write_bytes(DATA)
            Path("output/internal-copy.zip").write_bytes(DATA)
            self.assertEqual(list(workspace.files()), [("放映包", archive)])
            page, _ = workspace.content()
            self.assertIn(archive.as_posix(), page)
            self.assertNotIn("internal-copy", page)

    def test_model_previews_only(self):
        names = set()
        for path, version, camera, light in public_views.inputs():
            self.assertFalse(Path(path).stem.isnumeric())
            self.assertFalse(Path(path).is_absolute())
            self.assertNotIn("..", Path(path).parts)
            self.assertNotIn("edit", Path(path).parts)
            dest = public_views.output_name(version, camera, light)
            self.assertEqual(dest.parent, public_views.REVIEW)
            self.assertNotIn(dest, names)
            names.add(dest)
        self.assertEqual(len(names), 68)

    @contextmanager
    def checkout(self):
        original = Path.cwd()
        try:
            os.chdir(self.base)
            yield
        finally:
            os.chdir(original)

    def test_partial_checkout(self):
        with self.checkout():
            Path("README.md").write_text("HDU", encoding="utf-8")
            workspace.update(html_only=True)
            workspace.update(check=True, html_only=True)
            index = workspace.HOME / "index.html"
            before = index.read_text(encoding="utf-8")
            self.assertNotIn('class="play"', before)
            self.assertNotIn("@COVER@", before)
            self.assertNotIn("03　原生 4K 单镜", before)
            movie = Path(workspace.MOVIE)
            movie.parent.mkdir(parents=True)
            movie.write_bytes(DATA)
            with self.assertRaises(ValueError):
                workspace.update(check=True, html_only=True)
            workspace.update(html_only=True)
            after = index.read_text(encoding="utf-8")
            self.assertIn(workspace.MOVIE, after)
            self.assertNotIn(workspace.DAY, after)
            index.write_text("User-edited file", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                workspace.update(html_only=True)

    def test_restart(self):
        for ignore_range in (True, False):
            src = Source(ignore_range)
            restore.partial(self.dest, self.r).write_bytes(DATA[:5])
            self.assertEqual(restore.restore(self.base, self.r, src), "完成")
            self.assertEqual(self.dest.read_bytes(), DATA)
            self.assertEqual(restore.restore(self.base, self.r, src), "已有")
            self.assertEqual(src.offsets, [5])
            self.dest.unlink()

    def test_never_replace(self):
        self.dest.write_bytes(b"local changes")
        with self.assertRaises(FileExistsError):
            restore.restore(self.base, self.r, Source())
        self.assertEqual(self.dest.read_bytes(), b"local changes")

    def test_integrity(self):
        with self.assertRaises(ValueError):
            restore.restore(self.base, {**self.r, "sha256": "0" * 64}, Source())
        self.assertFalse(self.dest.exists())

    @unittest.skipIf(
        os.name == "nt", "unprivileged Windows filesystems may forbid symlinks"
    )
    def test_reject_links(self):
        other = self.base / "other"
        other.write_bytes(DATA)
        self.dest.symlink_to(other)
        with self.assertRaises(ValueError):
            restore.restore(self.base, self.r, Source())
        self.dest.unlink()
        tmp = restore.partial(self.dest, self.r)
        tmp.symlink_to(other)
        with self.assertRaises(ValueError):
            restore.restore(self.base, self.r, Source())
        tmp.unlink()
        os.link(other, tmp)
        with self.assertRaises(ValueError):
            restore.restore(self.base, self.r, Source())
        self.assertEqual(other.read_bytes(), DATA)

    @unittest.skipUnless(sys.version_info >= (3, 14), "seekable Zstandard support")
    def test_paths(self):
        home = b"/home/" + b"sample"
        root = home + b"/project"
        for name in (
            home,
            root + b"/output/xiasha76-wind/",
            root + b"/audio/through-02/",
        ):
            raw = b"\x10\0\0" + name + b"\0other"
            out, paths = blend.relocate(raw, root, home)
            self.assertEqual(len(out), len(raw))
            self.assertEqual(len(paths), 1)
            self.assertNotIn(home, out)
            self.assertTrue(out.endswith(b"\0other"))
        for bad in (
            b"prefix" + home + b"\0",
            b"\0\0" + root + b"/references/a\0",
            b"\0\0" + root + b"/audio/through-02/../../other\0",
            b"\0\0" + root + b"/scratch/v65keep/assets/cache/something\0",
            b"\0\0" + root + b"/scratch/v38keep/audio/through-01/personal.wav\0",
            b"\0\0" + home,
        ):
            with self.assertRaises(ValueError):
                blend.relocate(bad, root, home)

    @unittest.skipUnless(sys.version_info >= (3, 14), "seekable Zstandard support")
    def test_matching_historical_recording(self):
        with (
            self.checkout(),
            patch.dict(blend.REVIEWED_AUDIO, {"01": hashlib.sha256(DATA).hexdigest()}),
        ):
            home = b"/home/" + b"sample"
            root = home + b"/project"
            new = Path("audio/through-01/master.wav")
            old = Path("scratch/v38keep") / new
            for p in (old, new):
                p.parent.mkdir(parents=True)
                p.write_bytes(DATA)
            source = Path("scenes/xiasha38-explore.blend")
            for suffix in (old.as_posix(), old.parent.as_posix() + "/"):
                raw = b"\0\0" + root + b"/" + suffix.encode() + b"\0other"
                out, paths = blend.relocate(raw, root, home, source=source)
                self.assertEqual(paths, ["//../" + suffix.split("/", 2)[2]])
                self.assertTrue(out.endswith(b"\0other"))
                self.assertEqual(len(raw), len(out))
                self.assertNotIn(b"scratch", out)
                with self.assertRaises(ValueError):
                    blend.relocate(
                        raw, root, home, source=Path("xiasha39-explore.blend")
                    )
            old.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                blend.relocate(raw, root, home, source=source)
            if os.name != "nt":
                old.unlink()
                old.symlink_to(new.resolve())
                blend.relocate(raw, root, home, source=source)
                old.unlink()
                other = Path("other.wav")
                other.write_bytes(DATA)
                old.symlink_to(other.resolve())
                with self.assertRaises(ValueError):
                    blend.relocate(raw, root, home, source=source)

    @unittest.skipUnless(sys.version_info >= (3, 14), "seekable Zstandard support")
    def test_layout(self):
        frames = [blend.zstd.compress(data) for data in (DATA, DATA)]
        layout = [(len(f), len(DATA)) for f in frames]
        stream = io.BytesIO(b"".join(frames) + blend.encode_table(layout))
        self.assertEqual(blend.read_table(stream), layout)
        with self.assertRaises(ValueError):
            blend.read_table(io.BytesIO(stream.read()[:-1]))


if __name__ == "__main__":
    unittest.main()
