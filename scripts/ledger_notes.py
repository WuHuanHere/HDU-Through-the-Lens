"""Classify the recorded height basis for the existing, private campus ledger.

The keys are presentation links to relevant study views, not evidence that
every camera constrains a particular dimension, nor a confidence ranking.
"""

from collections import Counter
from html import escape

BASIS = {
    "photo": (
        "照片与形态",
        "按立面、檐口、屋顶或同组视角判断。楼栋背面和室内通常约束较少。",
    ),
    "type": ("同类估算", "参考同类用途、邻栋或楼层节奏。局部照片不能确定整栋高度。"),
    "levels": ("地图楼层", "依据 OSM 的层数乘估计层高，屋顶和构架另计。"),
    "group": (
        "楼群与外部估值",
        "结合邻近楼群、影像或公开高度估值。高度产品可能把多幢楼合在一起。",
    ),
    "plan": ("规划资料", "按计划层数与假设层高表达，施工进度和最终形态待核对。"),
}
# These records are grouped by how their nominal height was chosen. Do not
# infer a class merely because an external product is cited in a footnote.
GROUPS = {
    *(f"w{i}" for i in range(502268396, 502268400)),  # East group, main wings
    "w512991374",  # Wenyi 32
    "w512993538",  # North common wing
    "w514960926",  # Low wing in the east group
    "w547180569",  # West stand
    *(f"w{i}" for i in range(515985992, 515985998)),
}
VIEWS = {
    "r7465404": "Arena26 Arena07",
    "w362975664": "XinboStudy WellStudy WingStudy",
    "w514960909": "XinboStudy WellStudy",
    "w502268384": "XLDoorStudy XinliStudy FinStudy ArcStudy ReturnStudy SlotStudy DishStudy SlabStudy GableStudy FrontageStudy SweepStudy NorthHallStudy LanternStudy",
    "w502268385": "XinrenStudy SpanStudy NorthStudy PoolStudy BladeStudy AnnexStudy",
    "w502268386": "XinyiStudy ShellStudy WestCourtStudy PlateStudy SolarStudy PairStudy GatewallStudy ChimneyStudy XinyiEastStudy",
    "w502268387": "SixStudy ArcadeStudy SixRoofStudy SixFinStudy SixSideStudy",
    "w514960907": "SixStudy SixRoofStudy",
    "w514960908": "SixStudy SixRoofStudy",
    "w502268388": "Library25 Library26 Library15 StacksFront StacksEast StacksRear",
    "w502268389": "CoachStudy FacultyStudy",
    "w502268394": "PostStudy ClinicStudy NorthRack ClinicFront",
    "w502268395": "FanStudy RampStudy PorticoStudy",
    "w512991374": "Wenyi32 Wenyi25",
    "w512991381": "PlumStudy",
    "w512991385": "Wenyi2 Wenyi25",
    "w512991387": "Wenyi4S Wenyi25",
    "w512991392": "DiningStudy",
    "r9743568": "SunflowerStudy XinzhiStudy ScreenStudy PortalStudy TrussStudy SkewStudy BrassStudy FourthWingStudy FinRoofStudy RustStudy BayStudy",
    "w700999811": "XinzhiStudy TrussStudy FourthWingStudy RustStudy",
    **dict.fromkeys(
        (
            "w502268396",
            "w502268397",
            "w502268398",
            "w502268399",
            "w512993538",
            "w514960926",
        ),
        "LabsStudy StairStudy ParapetStudy",
    ),
}


def basis(row):
    key, text = row["osm"], row["height_basis"]
    if text == "typology estimate":
        return "type"
    if text.startswith("OSM levels"):
        return "levels"
    if text.startswith("13 planned storeys"):
        return "plan"
    if key in GROUPS:
        return "group"
    assert text
    return "photo"


def key_for(row):
    return VIEWS.get(row["osm"], "").split()


def annotation(row, names):
    key = basis(row)
    kind, note = BASIS[key]
    cameras = key_for(row)
    assert set(cameras) <= names.keys()
    values = {
        "kind": key,
        "basis": kind,
        "meaning": note,
        "views": " ".join(cameras),
        "ledger": row["height_basis"],
        "reference": row["reference"],
        "correction": row["correction"],
        "geometry": row["model_input_m2"],
        "source": row["source_m2"],
    }
    return " ".join(f'data-{k}="{escape(v, quote=True)}"' for k, v in values.items())


def legend(ledger, edition):
    bins = Counter(basis(r) for r in ledger.values())
    if edition == 72:
        assert bins == {"photo": 26, "type": 50, "levels": 2, "group": 14, "plan": 2}
        assert VIEWS.keys() <= ledger.keys() and GROUPS <= ledger.keys()
        assert GROUPS == {k for k, row in ledger.items() if "GloBFP" in row["reference"]}
    return "".join(
        f'<span class="basis-{key}">{escape(label)} · {bins[key]}</span>'
        for key, (label, _) in BASIS.items()
        if bins[key]
    )
