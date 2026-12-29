"""Match the 4K screening copy to the finished film's motion diagnostic.

Use the existing 640x360 analysis grid on each decoded movie. The metric
excludes cut boundaries, disocclusion and failed flow estimates. Different
encodes may change which points survive, so include the measured coverage.
"""

import argparse
import json
import tempfile
from pathlib import Path

import final76
import span_cut76 as cut
from axis_uhd import META, doc
from campus_edit import FIRST
from produce_sky import ROOT, digest

HD = META / "xiasha76-master-stability.json"
REPORT = META / "xiasha76-span-motion.json"


def frame_reference(rows, k):
    first = cut.SHOTS[k]["first"]
    last = cut.SHOTS[k]["last"]
    record = rows["shots"][k]
    assert record["name"] == cut.SHOTS[k]["name"]
    assert record["frames"] == last - first + 1
    assert record["triples"] == last - first - 1
    peak = record["worst"]["frame"] + cut.START - 1
    assert first < peak < last
    return peak


def compare(motion):
    hd = doc(HD)
    assert hd["source"] == str(final76.VIDEO) and hd["frames"] == 2304
    assert hd["method"] == motion["method"]
    assert hd["wh"] == motion["wh"] == [640, 360]
    assert hd["trim_frames"] == motion["trim_frames"] == [0, 0]
    assert motion["source"] == str(cut.VIDEO) and motion["frames"] == cut.COUNT
    assert len(motion["shots"]) == len(cut.SHOTS)
    result = []
    for i, s in enumerate(cut.SHOTS):
        orig = hd["shots"][10 + i]
        new = motion["shots"][i]
        peak = frame_reference(motion, i)
        old_peak = FIRST - 1 + orig["worst"]["frame"]
        assert orig["name"] == new["name"] and s["first"] < old_peak < s["last"]
        assert orig["triples"] == new["triples"]
        result.append(
            {
                "shot": s["name"],
                "triples": new["triples"],
                "median_coverage_hd_4k": [r["median"]["coverage"] for r in (orig, new)],
                "median_p95_hd_4k": [r["median"]["p95"] for r in (orig, new)],
                "peak_hot_pct_hd_4k": [r["worst"]["hot"] for r in (orig, new)],
                "peak_frames_hd_4k": [old_peak, peak],
            }
        )
    assert sum(r["triples"] for r in result) == 968
    return result


def receipt(data):
    media = cut.media()
    assert media["reference_hd_sha256"] == digest(final76.VIDEO)
    return {
        "revision": "xiasha76",
        "video_sha256": media["sha256"],
        "source_hd_sha256": media["reference_hd_sha256"],
        "reference_sha256": digest(HD),
        "code": {
            name: digest(Path("scripts") / f"{name}.py")
            for name in ("temporal", "span_motion76")
        },
        "comparison": compare(data),
        "measurement": data,
    }


def measure():
    import cv2
    import temporal

    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory) / "clip.json"
        temporal.measure(
            temporal.read_clip(cut.VIDEO, 640),
            [(s["name"], s["last"] - s["first"] + 1) for s in cut.SHOTS],
            tmp,
            str(cut.VIDEO),
        )
        data = doc(tmp)
    result = receipt(data)
    result["opencv"] = cv2.__version__
    with REPORT.open("x") as out:
        json.dump(result, out, ensure_ascii=False, indent=1, allow_nan=False)
        out.write("\n")


def check():
    result = doc(REPORT)
    assert result["opencv"] and receipt(result["measurement"]).items() <= result.items()
    for row in result["comparison"]:
        print(
            row["shot"],
            row["median_p95_hd_4k"],
            row["peak_hot_pct_hd_4k"],
            row["peak_frames_hd_4k"],
        )
    return result


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python in the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    if parser.parse_args().measure:
        measure()
    check()
