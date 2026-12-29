"""Connect the private building ledger to explicit tags in the 76 meshes."""

import csv
import re
import unicodedata
from pathlib import Path

from ledger_notes import BASIS, basis

LEDGER = Path(__file__).resolve().parents[1] / "data/metadata/buildings-xiasha76.csv"
PARTS = {
    "21 · 图书馆 | Library": "w502268388",
    "21a · 书库塔楼 | Stacks": "w502268388",
    "21b · 设备露台 | Rooftops": "w502268388",
    "22 · 体育馆 | Arena": "r7465404",
    # The stone plinth carries the ID. Brackets, tiled roof, local hill and
    # path are separate meshes in the same dedicated pavilion collection.
    "23 · 兰亭春晓 | Orchid pavilion": "w649459022",
}
# These collections are mixed. Only take the exact data-block names emitted
# by grandstand.build/chairs and xinzhi_ground.sign/hall_script.install.
NAMED = {
    "38 · 体育 | Athletics": {
        "西看台 · 红座、记时台及通道": "w547180569",
        "西看台 · 主席台与卷檐": "w547180569",
        "西看台 · seatRed": "w547180569",
        "西看台 · seatRose": "w547180569",
    },
    "30h · 信智楼 | Xinzhi": {
        "信智楼 · 东墙铭牌与校徽": "w700999811",
        **{
            f"四教 · 手书 {n:02} {ch}": "w700999811"
            for n, ch in enumerate("前沿科学技术研究中心", 1)
        },
    },
}
COLLECTIONS = PARTS.keys() | NAMED.keys()
ALIASES = {
    "w649459022": "兰亭春晓",
    "w512993535": "信义楼北廊",
    "w512993536": "信义楼南廊",
    "w547180569": "西看台 田径场",
    "w700999811": "前沿科学技术研究中心",
}
KINDS = {
    "link": "连桥",
    "shelter": "亭榭",
    "service": "服务用房",
    "dorm": "宿舍",
}
NUMERALS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]


def compact(text):
    return "".join(unicodedata.normalize("NFKC", text).lower().split())


def title(row):
    name = row["label"].removeprefix("杭州电子科技大学")
    if name:
        return name
    return f"{KINDS[row['building_type']]} · 未具名 {row['osm']}"


def records(path=LEDGER):
    with path.open(encoding="utf-8-sig", newline="") as src:
        campus = [row for row in csv.DictReader(src) if row["lod"] == "campus"]
    result = {row["osm"]: row for row in campus}
    if (
        len(campus) != 94
        or len(result) != 94
        or not set(PARTS.values()) <= result.keys()
    ):
        raise ValueError("第 76 版校内建筑清单不完整")
    for key, row in result.items():
        row["title"] = title(row)
        row["reason"] = BASIS[basis(row)][0]
        row["query"] = compact(
            " ".join(
                (key, row["label"], row["title"], row["parcel"], row["building_type"])
            )
        )
        row["query"] += compact(ALIASES.get(key, ""))
    return result


def matches(rows, query):
    """Match a compound name or ID. 1教 and 宿舍2 must not also find 11教 and 21."""
    words = [compact(w) for w in query.split()]
    term = "".join(words)
    room = re.fullmatch(r"(?:宿舍(\d+)|(\d+)号?宿舍)([南北]?)", term)
    school = re.fullmatch(r"第?(\d+|[一二三四五六七八九十]+)教(?:学楼|研楼)?", term)
    if room:
        dorm = "宿舍" + (room[1] or room[2]) + (room[3] or "[南北]?")
        return [k for k, r in rows.items() if re.fullmatch(dorm, r["label"])]
    if school:
        n = school[1]
        if n in NUMERALS:
            n = str(NUMERALS.index(n) + 1)
        return [
            k
            for k, r in rows.items()
            if re.search(rf"(?<!\d){n}教", compact(r["label"]))
        ]
    if term in rows:
        return [term]
    return [
        k
        for k, r in rows.items()
        if term in r["query"] or all(w in r["query"] for w in words)
    ]


def identify(obj, rows, collection_ids):
    """Each tagged bridge keeps its own ID even if a host is also present."""
    source = obj.get("osm")
    if source:
        if source not in rows:
            return None
        return source, "main" if obj.get("building_type") else "tag"
    host = obj.get("host")
    if host in rows:
        return host, "linked"
    uid = collection_ids.get(obj.name)
    return (uid, "linked") if uid else None


def collection_uid(obj, name):
    if name in PARTS:
        return PARTS[name]
    if name in NAMED and obj.type == "MESH":
        return NAMED[name].get(obj.data.name)
    return None


def groups(objects, rows, collections):
    """Never borrow nearby objects by distance, prefix or bounding box."""
    groups = {uid: {"main": [], "tag": [], "linked": []} for uid in rows}
    parts = {}
    for name in COLLECTIONS:
        for obj in collections.get(name, ()):
            uid = collection_uid(obj, name)
            if not uid:
                continue
            if parts.setdefault(obj.name, uid) != uid:
                raise ValueError("同一对象属于多个建筑集合，请先检查分组")
    for obj in objects:
        if obj.type != "MESH":
            continue
        match = identify(obj, rows, parts)
        if match:
            uid, category = match
            groups[uid][category].append(obj)
    return groups
