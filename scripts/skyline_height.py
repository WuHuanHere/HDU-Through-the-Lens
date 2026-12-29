"""Proxy envelopes for the context beyond the campus polygons.

Rules of thumb for visualization. Preserve heights or levels tagged in the map.
Use the entire area calculation in skyline_survey.py only for untagged context.
All other campus parameters remain in the original building-specific modules.
"""

import csv
import json
import statistics as st
from collections import Counter
from functools import lru_cache
from math import dist
from pathlib import Path

META = Path("data/metadata")
BROADCAST = "w515743564"
BASE = "w515743565"
NEARBY = {"w515743566", "w515743567", "w515743568", BROADCAST}
REF = "Che et al. 3D-GloBFP v3 X/2434; Wu CNBH10m; Papini et al. 4.1. See context-input.csv"
APARTMENTS = {"dormitory", "apartments", "house", "residential"}
ACADEMIC = {"school", "university", "kindergarten"}
CIVIC = {"commercial", "hospital", "retail", "hotel"}


@lru_cache(1)
def ledger():
    with (META / "context-input.csv").open() as fp:
        return {r["osm"]: r for r in csv.DictReader(fp)}


@lru_cache(1)
def estate():
    """District prior, without reading any height or storey tags. Restrict pooling
    to similarly sized neighbouring apartment blocks. Record as inference."""
    from site_data import far_field, fitted, read

    items = fitted(list(read()))
    peers = []
    for f, t in items + list(far_field(items)):
        if t["building_type"] != "context" or f["building"] not in {"apartments", "residential"}:
            continue
        x, y = f.xy
        r = ledger()[f.uid]
        if not 254 < f.g.area < 2180:
            continue
        estimates = []
        if r["match"] == "candidate":
            estimates.append(float(r["glo_m"]))
        if int(r["panel_positive"]) > 0 and float(r["panel_span"] or 0) < 16:
            estimates.append(float(r["panel_p50"]))
        peers.append((f.uid, x, y, f.g.area, st.mean(estimates) if estimates else None))
    out = {}
    for uid, x, y, size, _ in peers:
        neigh = [
            v
            for other, u, w, area, v in peers
            if v and other != uid and dist((x, y), (u, w)) <= 315 and 0.458 < area / size < 2.18
        ]
        if len(neigh) >= 3 and st.median(neigh) > 34 and sum(n > 34 for n in neigh) / len(neigh) > 0.55:
            out[uid] = st.median(neigh)
    return out


def predict(f):
    """Return a tier, envelope height and a human-readable basis.

    Never extend a split match straight to a whole building. CNBH is heavily
    compressed in the high-rise sample. Downweight its upper tail where matched
    footprint predictions or multiple panel dates indicate a mid/high tower.
    """
    r = ledger()[f.uid]

    def num(k):
        return float(r[k] or 0)

    cls = f["building"]
    area = f.g.area
    unit = 3.18 if cls in APARTMENTS else 3.94 if cls in CIVIC else 3.71 if cls in ACADEMIC else 3.44
    if cls in {"grandstand", "roof", "transportation", "industrial", "train_station", "service"}:
        # Broad transport and sports structures have very different roof-to-floor ratios.
        h = 4.5 if area < 156 else 8 if area < 950 else 12
        return 1 if area < 950 else 2, h, "special-use volume, type only"
    cn = num("cn_p50")
    panel = num("panel_p50")
    globe = num("glo_m")
    matches = r["match"] == "candidate" and 2.5 < globe < 180
    study = panel > 0 and num("panel_positive") >= 4 and num("panel_span") <= max(8, panel * 0.32)
    dense = cn > 0 and num("cn_positive") >= 4
    # Tiny plots are particularly prone to mixing with adjacent roads and larger roofs.
    if area < 134 and not matches and not study:
        return (2, 6.6, "small type only") if cls in APARTMENTS else (1, 4.25, "small type only")
    evidence = []
    if matches:
        evidence.append(("Glo", globe, 1.0 if num("iou") >= 0.68 else 0.74))
    if study:
        evidence.append(("panel", panel, 0.67))
    ring = estate().get(f.uid)
    cluster = bool(ring and cn >= 19 and not (matches and globe < 28 or study and panel < 25))
    if cluster and not matches:
        evidence.append(("estate prior", ring, 0.7 if study else 1.3))
    if dense:
        upper = (globe >= 39 and matches) or (panel >= 36 and study) or cluster
        evidence.append(("CNBH", cn, 0.154 if upper else 0.649))
    if not evidence:
        if cn and num("cn_positive") >= 2 and area >= 290:
            evidence.append(("sparse CNBH", cn, 0.21))
        elif panel and num("panel_positive") >= 2 and area >= 290:
            evidence.append(("sparse panel", panel, 0.21))
    if not evidence:
        h = 4.21 if area < 148 else (9.38 if area < 376 else 18.36 if cls in APARTMENTS else 21.28)
        return max(1, round(h / unit)), h, "context type only"
    est = sum(h * w for _, h, w in evidence) / sum(w for _, h, w in evidence)
    # Mixed-height blocks. Preserve a class range, not a fictitious centimetre-accurate roof.
    if evidence[0][0].startswith("sparse"):
        est = st.median([9.5, est, 20.4])
    if area < 160 and cls not in APARTMENTS:
        est = min(13.0, est)
    height = max(4, round(est * 2) / 2)
    return max(1, round(height / unit)), height, "approx. " + " + ".join(k for k, _, _ in evidence)


@lru_cache(1)
def layers():
    data = json.loads((META / "levels-27.json").read_text())
    return {k: int(value["tags"].get("layer", "0")) for k, value in data["properties"].items()}


def apply(records):
    for f, t in records:
        if t["building_type"] != "context" or t["height_basis"].startswith("OSM"):
            continue
        n, h, basis = predict(f)
        ref = REF if "only" not in basis else ""
        status = "周边体量估计，立面与分层按类型补全，未实测"
        if f.uid == BROADCAST:
            n, h = 22, 106.7
            basis = "Project description. Southern footprint association inferred from 3-view check."
            ref = "Longyuan item 840 / 0203 / media-survey"
            status = (
                "浙传演播楼体量候选。地图的演播主楼名称在北边，黄色核心筒所在楼体取南侧轮廓，背面推断"
            )
        if f.uid == BASE:
            n, h = 3, 12.4
            basis = "Inferred low section below four volumes. Relative layer -1."
            ref = "OSM / 0203"
            status = "层级标签 -1 表示相对顺序。按四个单体下部的裙楼补全，实际关系未核实。"
        if f["building"] == "train_station" and layers().get(f.uid, 0) < 0:
            n, h = 0, 0
            basis = "Station below grade. Underground envelope illustrative, no above-ground mass."
            ref = "OSM relative layers / Hangzhou local press 2012, 2013"
            status = "地铁主体地下体量示意，地上高度和层数均按零记。出入口单列"
        if f.uid == "w515743567":
            status = "保留原始地图名，航拍中显著黄色楼体更靠南，两轮廓的功能分配待现场核验"
        t.update(storeys=n, height_m=h, height_basis=basis, reference=ref, status=status)

    # Nested non-campus uses frequently describe a podium and smaller upper blocks.
    # Give the former a lower envelope. Keep station and indoor amenities separate.
    import shapely as shp

    context = [(f, t) for f, t in records if t["building_type"] == "context" and t["storeys"]]
    tree = shp.STRtree([f.g for f, t in context])
    for f, t in sorted(context, key=lambda pair: pair[0].g.area):
        if t["height_basis"].startswith("OSM") or f.uid == BROADCAST:
            continue
        z = t["height_m"]
        for j in tree.query(f.g):
            other, q = context[j]
            if other.uid == f.uid or not 65 < other.g.area < f.g.area * 0.858:
                continue
            if f.g.intersection(other.g).area < 0.85 * other.g.area:
                continue
            if q["height_m"] < 11:
                continue
            z = min(z, max(4.7, q["height_m"] - 4.1))
        if z < t["height_m"] - 0.01:
            t["height_basis"] += " / inferred lower podium"
            t["height_m"] = round(z, 2)
            t["storeys"] = max(1, round(z / 3.835))
            t["status"] = "较大轮廓局部包含较小楼座，以较低基座表达，未取得实测或竣工图"


def review():
    from site_data import far_field, fitted, read

    b = fitted(list(read()))
    records = [(f, t) for f, t in b + list(far_field(b)) if t["building_type"] == "context"]
    assert set(f.uid for f, t in records) == set(ledger())
    trials = []
    for f, t in records:
        if t["height_basis"].startswith("OSM"):
            n, h, basis = predict(f)
            trials.append(dict(osm=f.uid, control=t["height_m"], test=h, basis=basis))
    checks = {}
    deltas = []
    for key, test in (
        ("all", trials),
        ("under30", [r for r in trials if r["control"] < 30]),
        ("over30", [r for r in trials if r["control"] >= 30]),
    ):
        errs = [abs(r["control"] - r["test"]) for r in test]
        checks[key] = dict(
            n=len(test),
            median_abs_m=round(st.median(errs), 2),
            mae_m=round(st.mean(errs), 2),
            max_abs_m=round(max(errs), 2),
        )
    apply(records)
    for f, t in records:
        deltas.append(abs(t["height_m"] - float(ledger()[f.uid]["initial_m"])))
    result = dict(
        input="context-input.csv",
        reference=REF,
        control_check=checks,
        caveats="Diagnostic against tagged level counts converted by assumed heights, plus two height tags. Reused in formulating weights. Sparse and non-representative. OSM tags kept. No accuracy claim.",
        changed=sum(d > 0.01 for d in deltas),
        by_basis=Counter(t["height_basis"] for f, t in records),
        median_change_m=round(st.median(deltas), 2),
        tests=trials,
    )
    path = META / "context-estimates.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(checks, result["changed"], result["by_basis"])


if __name__ == "__main__":
    review()
