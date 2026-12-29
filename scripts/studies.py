"""Choose the camera studies that correspond to a particular saved scene."""

import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "data/metadata"


def models(edition):
    data = json.loads((root / "registration.json").read_text())
    if edition >= 23:
        data.update(json.loads((root / "registration-23.json").read_text()))
    if edition >= 24:
        data.update(json.loads((root / "registration-24.json").read_text()))
    if edition >= 25:
        data.update(json.loads((root / "registration-25.json").read_text()))
    if edition >= 31:
        data.update(json.loads((root / "registration-31.json").read_text()))
    if edition >= 32:
        data.update(json.loads((root / "registration-32.json").read_text()))
    if edition >= 34:
        data.update(json.loads((root / "registration-34.json").read_text()))
    if edition >= 35:
        data.update(json.loads((root / "registration-35.json").read_text()))
    if edition >= 36:
        data.update(json.loads((root / "registration-36.json").read_text()))
    if edition >= 37:
        data.update(json.loads((root / "registration-37.json").read_text()))
    if edition >= 39:
        data.update(json.loads((root / "registration-39.json").read_text()))
    if edition >= 44:
        data.update(json.loads((root / "registration-44.json").read_text()))
    if edition >= 61:
        data.update(json.loads((root / "registration-61.json").read_text()))
    if edition >= 58:
        data.update(json.loads((root / "registration-58.json").read_text()))
    if edition >= 55:
        data.update(json.loads((root / "registration-55.json").read_text()))
    if edition >= 52:
        data.update(json.loads((root / "registration-52.json").read_text()))
    if edition >= 50:
        data.update(json.loads((root / "registration-50.json").read_text()))
    if edition >= 48:
        data.update(json.loads((root / "registration-48.json").read_text()))
    return {k: v for k, v in data.items() if edition >= v.get("since", 12)}
