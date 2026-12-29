"""Check the offline questionnaire against the independently recorded camera groups."""

import hashlib
import json
import unittest
from pathlib import Path

from place_check import REVERSE

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/LANDMARKS-76.html"


def recorded(name):
    return json.loads((ROOT / f"data/metadata/xiasha76-{name}.json").read_text())


class Landmarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = DOC.read_text()
        cls.entries = json.loads(
            html.split('<script id="places" type="application/json">')[1].split(
                "</script>"
            )[0]
        )

    def test_six_predeclared_groups(self):
        expected = {name: group for group, keys in REVERSE.items() for name in keys}
        self.assertEqual(len(self.entries), 14)
        self.assertEqual(len(REVERSE), 6)
        self.assertEqual({row[0]: row[1] for row in self.entries}, expected)
        self.assertEqual(len(expected), len(self.entries))

    def test_links_and_same_render(self):
        views = recorded("retrieval")["editions"]["76"]["other_angles"]
        presets = recorded("web")["presets"]
        images = recorded("gallery")["images"]
        self.assertEqual(set(views), {row[0] for row in self.entries})
        for name, group, title, description, camera, walk in self.entries:
            with self.subTest(view=name):
                item = views[name]
                self.assertEqual(item["group"], group)
                self.assertTrue(title and description)
                self.assertIn(walk, presets)
                self.assertIn(f"renders/xiasha76/registration/{camera}.png", images)
                path = f"renders/xiasha76/reverse/{name}.png"
                self.assertEqual(images[path], item["sha256"])
                if (ROOT / path).exists():
                    self.assertEqual(
                        hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
                        images[path],
                    )


if __name__ == "__main__":
    unittest.main()
