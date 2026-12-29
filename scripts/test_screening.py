"""Offline editorial links, exact cuts and separation of private sources."""

import json
import re
import unittest
from pathlib import Path

from campus_edit import FIRST, FPS, edit
from package_arbor import MEDIA, permitted
from roam import PLACES
from screening import PRIVATE_ONLY, Links, offline_links, source


class LocalCinema(unittest.TestCase):
    def test_recognition_set_draws_only_from_the_paired_73_views(self):
        path = Path("docs/places.html")
        doc = path.read_text()
        self.assertIn("../docs/places.html", source(False))
        targets = re.findall(r'data-view="([^"]+)"', doc)
        self.assertEqual(len(set(targets)), 12)
        self.assertLessEqual(set(targets), set(PLACES) | {"frame-57206"})
        links = Links(path)
        links.feed(doc)
        links.close()
        images = links.paths.difference(
            {"output/HDU-Through-the-Lens.html", "LICENSES.md"}
        )
        self.assertEqual(len(images), 24)
        log = json.loads(Path("data/metadata/xiasha73-gallery.json").read_text())
        self.assertLess(images, set(log["images"]))
        self.assertTrue(all("registration/" not in p for p in images))
        for token in (
            "fetch(",
            "XMLHttpRequest",
            "localStorage",
            "sessionStorage",
            "references/",
        ):
            self.assertNotIn(token, doc)

    def test_cuts(self):
        title = source(False)
        shots = list(edit())
        self.assertEqual(len(shots), 21)
        self.assertEqual(title.count('data-time="'), 8)
        for n, shot in enumerate(shots, 1):
            offset, sub = divmod(shot["first"] - FIRST, FPS)
            self.assertFalse(sub)
            self.assertIn(f'value="D{n:02d}" data-sec="{offset}"', title)
        self.assertIn('data-time="48"', title)
        self.assertIn('data-time="59"', title)
        self.assertIn('data-time="66"', title)
        self.assertNotIn("references/", title)
        self.assertNotIn("/home/", title)
        for key in ("ArrivalWalk", "east", "west", "Lake", "VineInside", "StepsWalk"):
            self.assertIn(f'href="HDU-walk-xiasha74.html#{key}"', title)
        self.assertIn('href="HDU-360-xiasha72.html"', title)
        self.assertIn('href="HDU-walk-xiasha74.html#frame-56001"', title)
        self.assertIn('href="HDU-walk-xiasha73.html#duo-57417"', title)
        self.assertTrue(permitted("output/HDU-walk-xiasha73.html"))
        self.assertTrue(permitted("output/HDU-walk-xiasha74.html"))
        self.assertTrue(permitted("data/metadata/xiasha73-web.json"))

    def test_separation(self):
        versions = source(False), source(True)
        linked = []
        for local, page in enumerate(versions):
            for name in PRIVATE_ONLY:
                self.assertEqual(name in page, bool(local))
            links = Links()
            links.feed(page)
            links.close()
            linked.append(links.paths)
            self.assertEqual(len([p for p in links.paths if p.endswith(".mp4")]), 5)
        self.assertLess(linked[0], linked[1])
        self.assertEqual(len(linked[1] - linked[0]), len(PRIVATE_ONLY))
        for path in linked[1] - linked[0]:
            self.assertFalse(permitted(path), path)
        for path in linked[0]:
            self.assertTrue(permitted(path), path)
        for path in (
            "output/HDU-field-xiasha73.html",
            "output/HDU-inspect-xiasha73-draft.html",
            "output/HDU-Through-the-Lens-private.html",
            "output/compare-65-68/xiasha72.html",
            "output/HDU-walk-xiasha73-private.html",
            "scripts/raster.so",
            "scripts/raster.DLL",
            "scenes/../../data/processed/sub",
            "references/A.jpg",
            "data/raw/extra.txt",
            "assets/cache/photo.HEIC",
            "output/clip.MOV",
            "/tmp/unwanted.txt",
        ):
            self.assertFalse(permitted(path), path)

    def test_targets(self):
        available = {"scenes/73.blend", "output/spring scene.mp4"}
        html = """<a href="../scenes/73.blend">编辑</a>
            <video src="spring%20scene.mp4#t=1"></video>
            <a href="https://example.org/cite">出处</a>
            <img src="data:image/jpeg;base64,AA">
            <svg><use href="#pin"></use></svg>"""
        name = Path("output/view.html")
        self.assertEqual(offline_links(name, html, available), sorted(available))
        with self.assertRaises(ValueError):
            offline_links(name, html, {"scenes/73.blend"})
        for dep in (
            "/tmp/local",
            "%2fetc%2fimage",
            "../../private",
            "..%2f..%2fpath",
            "C%3a/example",
            "https://example.org/image",
            "file:///photo.jpg",
            "//example.org/file",
        ):
            with self.subTest(dep=dep), self.assertRaises(AssertionError):
                offline_links(name, '<img src="' + dep + '">', available)

    def test_closed_media_set(self):
        for path in MEDIA:
            self.assertTrue(permitted(path.as_posix()), path)
        self.assertEqual(sum(p.suffix == ".mp4" for p in MEDIA), 5)
        self.assertEqual(sum(p.suffix == ".html" for p in MEDIA), 9)
        self.assertEqual(sum(p.suffix == ".png" for p in MEDIA), 17)
        for path in (
            "output/xiasha73-arbor/provenance/person.jpg",
            "output/xiasha74-sky/HDU Through the Lens - xiasha74 - 3840.mp4",
            "output/xiasha74-sky/provenance/field.json",
            "output/xiasha74-library/StudySouth-sun.png\n",
            "output/xiasha74-library/IMG00000000000000.png",
            "output/xiasha72-sky/extra.html",
            "output/xiasha72-sky//cover.png",
            "docs/raw/film.mp4",
        ):
            self.assertFalse(permitted(path), path)


if __name__ == "__main__":
    unittest.main()
