"""Local reference retrieval diagnostic for the saved campus. Never fetch or publish images.

Use the same 74 distinct photo files (some are detail crops) for each edition.
Query each of 86 aligned test renders for its exact reference. Separately try
14 new lines of sight against predeclared groups, using no camera pose, text
label, file name or target identity in the ranking. The images are not a
held-out data set and this is not a human recognition or realism score.
"""

import argparse
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np
import PIL
import scipy
from observatory import names, reference_path
from place_vit import MODEL_SHA, forward, pixels, tensors
from studies import models

# Reverse camera targets, following reverse.py and the existing study groups.
# Exclude Flat (whole campus) and Stands (no registered track reference).
REVERSE = {
    "gateway": ("GateBack", "GateSide", "LakeEast"),
    "library": ("LibraryBack", "LibrarySide"),
    "forum": ("DingNW", "DingEast", "Alley"),
    "arena": ("GymBack", "GymSide"),
    "east_labs": ("East", "Faculties"),
    "residence": ("Wenyi", "DormHigh"),
}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def evaluate(model, editions):
    weights = tensors(model)

    def extract(file):
        features = forward(pixels(file), weights)
        assert features.shape == (257, 384) and np.isfinite(features).all()
        return features / np.linalg.norm(features, axis=1, keepdims=True)

    def catalogue(edition):
        groups = models(edition)
        cams = {k: c for group in groups.values() for k, c in group["cameras"].items()}
        assert len(cams) == len(names) == 86 and set(cams) == set(names)
        return groups, cams

    groups, cams = catalogue(72)
    photos = {}
    origin = {}
    signature = hashlib.sha256()
    for key in sorted(cams):
        path = reference_path(cams[key])
        sha = digest(path)
        if sha not in photos:
            signature.update(bytes.fromhex(sha))
            photos[sha] = {"image": path, "ids": []}
        origin[key] = list(photos).index(sha)
        photos[sha]["ids"].append(key)

    labels = [p["ids"] for p in photos.values()]
    assert len(photos) == 74 and len({c["reference"] for c in cams.values()}) == 73
    print("REFERENCE GALLERY", len(photos), flush=True)
    gallery = np.stack([extract(p["image"]) for p in photos.values()])
    # Flattening the unit local vectors gives the mean cosine of the same
    # patch position. Unlike the class-token comparison this assumes alignment.
    global_vectors = np.ascontiguousarray(gallery[:, 0])
    patch_vectors = np.ascontiguousarray(gallery[:, 1:].reshape(len(gallery), -1))
    del gallery
    targets = {name: group for group, keys in REVERSE.items() for name in keys}

    def lookup(scores, correct):
        ordered = np.argsort(-scores, kind="stable").tolist()
        rank = next(i for i, k in enumerate(ordered, 1) if k in correct)
        return {
            "rank": rank,
            "best": labels[ordered[0]],
            "cosine": round(float(scores[ordered[0]]), 6),
            "target_cosine": round(float(scores[ordered[rank - 1]]), 6),
        }

    def describe(queries, key):
        rows = [q[key] for q in queries.values()]
        ranks = [row["rank"] for row in rows]
        return {
            "n": len(rows),
            "first": ranks.count(1),
            "first5": sum(k <= 5 for k in ranks),
            "median_rank": statistics.median(ranks),
            "mean_reciprocal_rank": round(statistics.mean(1 / k for k in ranks), 6),
            "median_cosine": round(
                statistics.median(row["target_cosine"] for row in rows), 6
            ),
        }

    result = {
        "model": "facebook/dinov2-small@ed25f3a31f01632728cabb09d1542f84ab7b0056",
        "weights_sha256": MODEL_SHA,
        "preprocessing": "RGB, shortest side 256, bicubic, centre 224, ImageNet mean/std. No fitting.",
        "versions": {
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "pillow": PIL.__version__,
        },
        "scripts": {
            k: digest(Path(__file__).with_name(k + ".py"))
            for k in ("place_check", "place_vit")
        },
        "reference_file_count": len(photos),
        "reference_ledger_count": len({c["reference"] for c in cams.values()}),
        "reference_labels": labels,
        "gallery_sha256": signature.hexdigest(),
        "protocol": "One query per render. Rank distinct photo files by cosine of the class token. For registered views also rank by the mean cosine of corresponding 16x16 patches.",
        "limits": "Reference photographs informed the geometry and calibrated crops. Related sources, repeated views, signs and backgrounds can help matches. A centre crop can miss the landmark. The score is not a blind recognition test, a realism score or a survey.",
        "editions": {},
    }
    for edition in editions:
        assert catalogue(edition) == (groups, cams)
        folder = Path(f"renders/xiasha{edition}")
        registered = {}
        reverse = {}
        for name in sorted(cams):
            path = folder / "registration" / (name + ".png")
            v = extract(path)
            subject = {origin[name]}
            registered[name] = {
                "sha256": digest(path),
                "cls": lookup(global_vectors @ v[0], subject),
                "grid": lookup((patch_vectors @ v[1:].ravel()) / 256, subject),
            }
        print(
            edition,
            "registered",
            describe(registered, "cls"),
            describe(registered, "grid"),
            flush=True,
        )
        for name, group in targets.items():
            possible = {origin[k] for k in groups[group]["cameras"]}
            path = folder / "reverse" / (name + ".png")
            v = extract(path)
            reverse[name] = {
                "sha256": digest(path),
                "group": group,
                "references": len(possible),
                "cls": lookup(global_vectors @ v[0], possible),
            }
        print(edition, "other angles", describe(reverse, "cls"), flush=True)
        result["editions"][str(edition)] = {
            "summary": {
                "cls": describe(registered, "cls"),
                "grid": describe(registered, "grid"),
                "other_angles": describe(reverse, "cls"),
            },
            "registered": registered,
            "other_angles": reverse,
        }
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument(
        "--compare65", action="store_true", help="also score the original 65 render set"
    )
    args = ap.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = evaluate(args.model, [65, 72] if args.compare65 else [72])
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=1, allow_nan=False)
        out.write("\n")
