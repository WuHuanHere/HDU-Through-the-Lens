"""Fast checks for the 4K excerpt, independent of the private frame cache."""

import hashlib
import tempfile
import unittest
from pathlib import Path

import daybreak_arc76 as arc
import daybreak_arc_cut76 as editor
import daybreak_arc_sources76 as inputs
from daybreak_arc_contract76 import (
    COUNT,
    CUES,
    CUTS,
    KEYS,
    PER_FRAME,
    START,
    WINDOW,
    layout,
)
from daybreak_edit76 import timeline
from daybreak_sources76 import sha


def receipt(t):
    first, last = inputs.extent(t)
    frames = [
        {"frame": j, "sha256": hashlib.sha256(str(j).encode()).hexdigest()}
        for j in range(first, last + 1)
    ]
    cache = {str(r["frame"]): r.copy() for r in frames}
    spec = {
        "shot": t.camera,
        "range": [first, last],
        "strength": 0.59,
        "flow_width": 1280,
        "code": [
            sha(Path("scripts") / (k + ".py")) for k in ("stabilize_light", "temporal")
        ],
        "source": [r["sha256"] for r in frames],
    }
    return {"input": spec, "frames": frames}, cache


class Passage(unittest.TestCase):
    def test_clocks(self):
        indices = []
        spans = []
        self.assertEqual([t.size for t in CUTS], [48, 192, 60, 84, 102, 234, 144])
        for row in layout():
            a, b = row["excerpt_1based"]
            self.assertEqual(row["edit_1based"], [a + START, b + START])
            self.assertEqual(
                row["audio_samples_half_open"],
                [(a - 1 + START) * PER_FRAME, (b + START) * PER_FRAME],
            )
            indices.extend(range(a, b + 1))
            spans.extend(range(row["stage"][0], row["stage"][1] + 1))
        self.assertEqual(indices, list(range(1, 865)))
        self.assertEqual(len(spans) - len(set(spans)), 30)
        self.assertEqual(WINDOW, (2210000, 3938000))

    def test_noninterchangeable(self):
        self.assertEqual(len({inputs.folder(t) for t in CUTS}), 7)
        self.assertEqual(inputs.folder(CUTS[3]).name, "xiasha76-daybreak-h15-3840")
        self.assertEqual(inputs.folder(CUTS[4]).name, "xiasha76-daybreak-w16-3840")
        self.assertEqual(CUTS[4].last, CUTS[5].first + 29)
        with self.assertRaises(ValueError):
            inputs.extent(timeline()[0])

    def test_seven_shot_grade(self):
        for t in CUTS:
            filt = arc.transform(t)
            self.assertIn("3840:2160", filt)
            self.assertNotIn("1920", filt)
            self.assertIn("bt709", filt)
            self.assertEqual("lutyuv" in filt, t.key == "H15")
            self.assertEqual("0.51*" in filt, t.key == "H15")

    def test_handles(self):
        self.assertEqual(KEYS[2], "D14")
        self.assertEqual(
            (
                CUTS[2].first - inputs.extent(CUTS[2])[0],
                inputs.extent(CUTS[2])[1] - CUTS[2].last,
            ),
            (3, 9),
        )
        self.assertEqual(inputs.extent(CUTS[5])[1] - CUTS[5].last, 6)
        for t in CUTS:
            data, rows = receipt(t)
            out = inputs.check_receipt(t, data, rows)
            self.assertEqual(
                out,
                hashlib.sha256(
                    b"".join(
                        bytes.fromhex(rows[str(i)]["sha256"])
                        for i in range(t.first, t.last + 1)
                    )
                ).hexdigest(),
            )

    def test_refuses_earlier_camera_and_shifted_frames(self):
        for key in ("H15", "W16"):
            t = CUTS[KEYS.index(key)]
            data, rows = receipt(t)
            data["input"]["shot"] = "D" + t.camera[1:]
            with self.assertRaises(AssertionError):
                inputs.check_receipt(t, data, rows)
            data, rows = receipt(t)
            data["frames"][4]["frame"] += 1
            with self.assertRaises(AssertionError):
                inputs.check_receipt(t, data, rows)
            data, rows = receipt(t)
            data["input"]["source"][6] = data["input"]["source"][7]
            with self.assertRaises(AssertionError):
                inputs.check_receipt(t, data, rows)

    def test_markers(self):
        points = set(editor.stops())
        self.assertTrue({0, COUNT - 1} <= points)
        for t in CUTS:
            self.assertTrue({t.start - START, t.stop - START - 1} <= points)
        self.assertTrue({133, 595, 625} <= set(editor.marks().values()))
        for name in ("穿柱", "蹬地", "越肩"):
            self.assertTrue({CUES[name] + i for i in (-2, -1, 0)} <= points)
        self.assertTrue(all(0 <= x < COUNT for x in points))

    def test_24bit_fades(self):
        channel = lambda x: x.to_bytes(3, "little", signed=True)
        frame = channel(8388607) + channel(-8388608)
        block = bytearray(frame * 20)
        arc.trim_edge(block, 5)
        arc.trim_edge(block, 7, True)
        self.assertEqual(block[:6], bytes(6))
        self.assertEqual(block[-6:], bytes(6))
        self.assertEqual(block[4 * 6 : -6 * 6], frame * 10)
        self.assertEqual(block[2 * 6 : 3 * 6], channel(4194304) + channel(-4194304))
        self.assertEqual(block[16 * 6 : 17 * 6], block[2 * 6 : 3 * 6])

    def test_quality_rejects_short_and_nonfinite_decodes(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "quality.log"
            p.write_text("n:1 All:0.99\nn:2 All:0.991\n")
            self.assertEqual(arc.error_rows(p, "All", 2), [0.99, 0.991])
            with self.assertRaises(AssertionError):
                arc.error_rows(p, "All", 3)
            for wrong in ("n:1 All:nan", "n:1 All:inf", "n:2 All:0.994"):
                p.write_text(wrong)
                with self.assertRaises(AssertionError):
                    arc.error_rows(p, "All", 1)


if __name__ == "__main__":
    unittest.main()
