"""Explicit, private Wind delivery. Neither edition needs a production cache.

The local package can be inspected without PNGs. The frame package works
without a campus scene or film. They share the hashed EDL and soundtrack.
No reference media, generation state or private tool identifiers are copied.
"""

from pathlib import Path

import wind_cut76 as cut
from frame_edit import ROOT, sha
from wind_edit76 import FILM, FRESH, SCENE, SCORE, SHA, TOTAL, timeline
from wind_sources76 import GAINS, META, POST, doc


def report(kind):
    return META / f"xiasha76-wind-{kind}.json"


def checked(p, expected=None):
    assert not p.is_absolute() and ".." not in p.parts and not p.is_symlink(), p
    assert p.is_file() and p.resolve(strict=True) == ROOT / p and p.stat().st_size, p
    if expected is not None:
        assert sha(p) == expected, p
    return p


def common(frames):
    decisions = cut.media(frames, deep=frames)
    assert decisions["base_sha256"] == SHA
    assert decisions["new_frames"] == 486 and decisions["reused_frames"] == 1818
    assert len(decisions["shots"]) == len(timeline()) == 21
    assert [row["shadow_gain"] for row in decisions["shots"]] == [
        GAINS.get(t.number) for t in timeline()
    ]
    record = doc(cut.report(frames))
    assert record["frames"] == TOTAL and record["shots"] == 21
    assert record["blend"] == str(cut.blend(frames))
    assert record["edl_sha256"] == sha(cut.DECISIONS)
    assert [row["edit_frame"] for row in record["samples"]] == [
        i + 1 for i in cut.stops()
    ]
    files = {
        cut.DECISIONS,
        cut.SOUND,
        cut.TRAVEL,
        cut.ART,
        cut.report(frames),
        checked(cut.blend(frames), record["blend_sha256"]),
    }
    assert record["stems"] == {k: h for k, _, h in cut.sound_inputs()}
    for key, path, h in cut.sound_inputs():
        files.add(checked(path, h))
    return files


def frame_files():
    files = common(True)
    files.update(
        Path("scripts") / f"{m}.py"
        for m in ("wind_edit76", "wind_sources76", "wind_cut76", "wind_bundle76")
    )
    for t, row in zip(timeline(), doc(cut.DECISIONS)["shots"], strict=True):
        if t.number not in FRESH:
            continue
        receipt = POST / f"{t.first}-{t.last}.json"
        assert row["receipt"] == str(receipt)
        files.add(checked(receipt, row["receipt_sha256"]))
        files.update(POST / f"{n}.png" for n in range(t.first, t.last + 1))
    assert sum(f.suffix == ".png" for f in files) == 486
    return {checked(f) for f in files}


def local_files():
    import wind_desk76 as desk
    from wind_foley76 import credit_text
    from wind_reel76 import FIRST_LOOK

    files = common(False)
    desk.verify()
    files.update((desk.REC, desk.PAGE, SCENE, FILM, SCORE.with_suffix(".mp3")))
    files.update(report(k) for k in ("opening", "print", "review", "motion"))
    release, review, motion, teaser = [
        doc(report(k)) for k in ("print", "review", "motion", "opening")
    ]
    assert release["edl_sha256"] == sha(cut.DECISIONS)
    assert release["scene_sha256"] == sha(SCENE)
    assert release["sha256"] == review["sha256"] == motion["sha256"] == sha(FILM)
    assert review["motion_sha256"] == sha(report("motion"))
    assert review["motion_triples"] == 2262 and review["median_ssim"] > 0.96
    assert release["audio"]["max_offset_samples"] == 0
    assert cut.ART.read_text() == credit_text()
    assert teaser["file"] == str(FIRST_LOOK) and teaser["frames"] == 480
    assert teaser["mix_sha256"] == release["mix_sha256"]
    files.add(checked(FIRST_LOOK, teaser["sha256"]))
    for row in doc(cut.SOUND)["audio"]:
        file = Path(row["file"])
        assert file in (SCORE, cut.MIX, cut.FX)
        files.add(checked(file, row["sha256"]))
    assert not any(p.suffix in (".dat", ".png") for p in files)
    return {checked(f) for f in files}, set(doc(desk.REC)["deps"])


if __name__ == "__main__":
    import argparse

    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", action="store_true")
    opts = parser.parse_args()
    if opts.frames:
        items = frame_files()
    else:
        items, deps = local_files()
        for key in deps:
            checked(Path(key))
    print("WIND DELIVERY VERIFIED", len(items), sum(p.stat().st_size for p in items))
