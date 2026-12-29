"""Compare the 72, 73, 74 and optional 76 studies with the same retrieval test.

Generation requires locally licensed photographs and the pinned safetensors.
Verification needs only the published numeric results and the model renders.
The ranking can flag mismatched views. It cannot establish human recognition.
"""

import argparse
import json
import statistics
from pathlib import Path

from place_check import MODEL_SHA, REVERSE, digest, evaluate
from studies import models

META = Path("data/metadata")
REPORT = META / "xiasha74-retrieval.json"  # also read by the archived 74 packager
EDITIONS = (72, 73, 74)


def read(path):
    return json.loads(path.read_text())


def check_row(group, feature, summary):
    rows = [entry[feature] for entry in group.values()]
    ranks = [row["rank"] for row in rows]
    assert all(1 <= rank <= 74 for rank in ranks)
    assert all(-1 <= row["target_cosine"] <= row["cosine"] <= 1 for row in rows)
    assert summary == {
        "n": len(rows),
        "first": ranks.count(1),
        "first5": sum(k <= 5 for k in ranks),
        "median_rank": statistics.median(ranks),
        "mean_reciprocal_rank": round(statistics.mean(1 / k for k in ranks), 6),
        "median_cosine": round(statistics.median(r["target_cosine"] for r in rows), 6),
    }


def verify(data, editions=EDITIONS, *, current_only=False):
    base = read(META / "xiasha72-retrieval.json")
    for key in (
        "scripts",
        "model",
        "weights_sha256",
        "preprocessing",
        "gallery_sha256",
        "reference_labels",
        "protocol",
        "reference_file_count",
        "reference_ledger_count",
    ):
        assert data[key] == base[key], key
    assert data["weights_sha256"] == MODEL_SHA
    for key, sig in data["scripts"].items():
        assert digest(Path("scripts", key + ".py")) == sig
    assert set(data["editions"]) == {str(i) for i in editions}
    rev = {k: group for group, keys in REVERSE.items() for k in keys}
    if current_only:
        # The private 76 delivery carries the stored numeric results of the
        # older editions. Their source PNGs live in their own archives.
        assert editions == (*EDITIONS, 76)
        history = read(REPORT)
        assert set(history["editions"]) == {"72", "73", "74"}
    for edition in editions:
        v = f"xiasha{edition}"
        selected = data["editions"][str(edition)]
        reg = selected["registered"]
        reverse = selected["other_angles"]
        expected = {k for g in models(edition).values() for k in g["cameras"]}
        assert set(reg) == expected and len(reg) == 86
        assert {k: row["group"] for k, row in reverse.items()} == rev
        assert len(reverse) == 14
        for folder, views in (("registration", reg), ("reverse", reverse)):
            for key, row in views.items():
                if current_only and edition in EDITIONS:
                    group = "registered" if folder == "registration" else "other_angles"
                    before = history["editions"][str(edition)][group][key]
                    assert before["sha256"] == row["sha256"]
                    for feature in (
                        ("grid", "cls") if group == "registered" else ("cls",)
                    ):
                        for field in ("best", "rank"):
                            assert row[feature][field] == before[feature][field]
                else:
                    p = Path("renders", v, folder, key + ".png")
                    assert not p.is_symlink() and digest(p) == row["sha256"], p
        for feature in ("grid", "cls"):
            check_row(reg, feature, selected["summary"][feature])
        check_row(reverse, "cls", selected["summary"]["other_angles"])
        print(v, selected["summary"], flush=True)

    # Different BLAS versions can change the last digits of a cosine. Keep
    # query and reference bytes fixed and check the old rankings explicitly.
    for key, features in (("registered", ("cls", "grid")), ("other_angles", ("cls",))):
        for k, old in base["editions"]["72"][key].items():
            new = data["editions"]["72"][key][k]
            assert old["sha256"] == new["sha256"]
            for feature in features:
                for field in ("rank", "best"):
                    assert new[feature][field] == old[feature][field], (k, feature)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", type=int, choices=(74, 76), default=74)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--model", type=Path)
    group.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    report = META / f"xiasha{opts.edition}-retrieval.json"
    series = (*EDITIONS, 76) if opts.edition == 76 else EDITIONS
    if opts.check:
        verify(read(report), series)
    else:
        if report.exists():
            raise FileExistsError(report)
        result = evaluate(opts.model, series)
        verify(result, series)
        with report.open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, indent=1, allow_nan=False)
            out.write("\n")
