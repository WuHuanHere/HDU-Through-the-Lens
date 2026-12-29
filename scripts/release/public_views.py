"""Build the public screening and comparison pages in a separate staging tree.

Only the named, non-sequence Cycles checks below are eligible for small JPEG
previews. Verify their embedded scene, camera and render tags first. A copy
of the source pages in a public checkout is not a new production input.
Run with Pillow and FFmpeg from the project root.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = Path("docs/release/views")
BACK = [
    "GateBack",
    "GateSide",
    "LakeEast",
    "LibraryBack",
    "LibrarySide",
    "DingNW",
    "DingEast",
    "Alley",
    "GymBack",
    "GymSide",
    "Faculties",
    "East",
    "Wenyi",
    "DormHigh",
]
VINE = [
    "VineNorthEast",
    "VineEast",
    "VineInside",
    "VineSouth",
    "VinePlatform",
    "VineScript",
]
LIBRARY = ["Library25", "Library26", "StacksFront", "LabsStudy", "ParapetStudy"]
SURFACES = [
    "RoadLight",
    "AsphaltEdge",
    "AsphaltChip",
    "RoadHead",
    "GroveSouth",
    "GroveBank",
    "GroveHigh",
]
PAGES = (
    "docs/LANDMARKS-76.html",
    "output/HDU-Through-the-Lens.html",
    "output/HDU-materials-xiasha65.html",
    "output/HDU-arbor-xiasha73.html",
    "output/HDU-library-xiasha74.html",
    "output/HDU-axis-xiasha76.html",
    "output/HDU-pixels-xiasha72-original-motion.html",
    *(
        f"output/compare-65-68/{name}.html"
        for name in ("index", "xiasha72", "xiasha74", "xiasha76")
    ),
)


def inputs():
    for i, key in enumerate(SURFACES):
        for version in (62, 65):
            for phase in ("sun", "after") if i < 4 else ("sun",):
                yield (
                    f"xiasha{version}/surface/{phase}/{key}.png",
                    version,
                    key,
                    "-" + phase,
                )
    for key in BACK:
        yield f"xiasha76/reverse/{key}.png", 76, key, ""
    for key in LIBRARY:
        for version in (73, 74):
            yield f"xiasha{version}/registration/{key}.png", version, key, ""
    for key in ("VineGate", "VineRows"):
        for version in (72, 73):
            yield f"xiasha{version}/sky-watch/details/{key}.png", version, key, ""
    for key in VINE:
        for season in ("bare", "cloud", "dapple"):
            yield (
                f"xiasha73-vine-2048-s96/{key}-{season}/view.png",
                73,
                key,
                "-" + season,
            )


def output_name(version, key, suffix):
    return REVIEW / f"{version}-{key}{suffix}.jpg"


def preview(source, version, camera):
    from PIL import Image

    if source.resolve() != source or not source.is_file():
        raise ValueError(source.name)
    with Image.open(source) as pic:
        tags = pic.info
        if (
            pic.format != "PNG"
            or pic.mode not in {"RGB", "RGBA"}
            or Path(tags["File"]).name
            not in {f"xiasha{version}.blend", f"xiasha{version}-explore.blend"}
            or tags["Camera"] != camera
            or not tags["Scene"].startswith("HDU")
            or not tags["cycles.ViewLayer.samples"].isdigit()
            or int(tags["Frame"]) >= 1000
            or max(pic.size) > 2500
        ):
            raise ValueError(f"Unexpected study image {camera}")
        width, height = pic.size
        pic.verify()
    # Same single-frame Lanczos / MJPEG pipeline as sky_book, with no metadata.
    scale = min(0.88, 1440 / max(width, height))
    size = tuple(round(n * scale / 2) * 2 for n in (width, height))
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            source,
            "-filter_threads",
            "1",
            "-vf",
            f"scale={size[0]}:{size[1]}:flags=lanczos",
            "-map_metadata",
            "-1",
            "-frames:v",
            "1",
            "-c:v",
            "mjpeg",
            "-threads",
            "1",
            "-q:v",
            "3",
            "-f",
            "image2pipe",
            "-",
        ]
    )
    if (
        not data.startswith(b"\xff\xd8")
        or not data.endswith(b"\xff\xd9")
        or any(
            token in data
            for token in (
                b"Exif\0",
                b"/home/",
                b"/Users/",
                b".blend",
                b".heic",
                b"IMG2026",
            )
        )
    ):
        raise ValueError(f"Unexpected metadata in {camera}")
    return data, size


def replace_one(text, pattern, new):
    text, count = re.subn(pattern, lambda _: new, text, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"Template changed at {pattern!r}")
    return text


def axis(t):
    # Keep model camera movement, frame seeking and landmark labels. The
    # production SVG includes the full site and road network. Omit that layer.
    t = replace_one(t, r'<g id="campus">.*?<g id="names"></g>', '<g id="names"></g>')
    t = t.replace("三维模型平面，镜头位置与朝向", "镜头轨迹与朝向").replace(
        "查看地图", "查看轨迹"
    )
    t = t.replace("地图源自", "模型参考").replace(
        "模型平面仅供查阅工程。", "轨迹按模型尺度显示。"
    )
    t = t.replace(
        "</style>",
        """#mapArea{background-color:#edf0e6;background-image:radial-gradient(#c5cfc2 1px,transparent 1px);background-size:15px 15px}
</style>""",
    )
    t, count = re.subn(r' data-root="\.\./renders/xiasha76-[^"]+/"', "", t)
    if count != 6:
        raise ValueError("Expected the six mastered shots")
    t = replace_one(t, r'<button [^>]*id="scopeSwitch"[^>]*>.*?</button>', "")
    t = replace_one(t, r"  // Native inspection.*?  const scope =", "  const scope =")
    t = replace_one(t, r"  const fullCache =.*?;\n", "")
    t = replace_one(
        t, r"    const original = fullCache.*?    const local =", "    const local ="
    )
    t = replace_one(
        t,
        r"    const url = raw \?.*?    \$\('scopeFrame'\)",
        "    const url = take.src, kind = '4K 视频帧';\n    $('scopeFrame')",
    )
    t = replace_one(
        t,
        r"    \$\('scopeSwitch'\).disabled.*?    for \(const pin",
        "    for (const pin",
    )
    t = replace_one(t, r"    if \(raw\) \{.*?    const fresh =", "    const fresh =")
    t = replace_one(t, r"  \$\('scopeSwitch'\).addEventListener.*?\n", "")
    for a, b in (
        ("root:a.dataset.root, ", ""),
        ("raw = false, ", ""),
        ("n, wantPng", "n"),
        ("raw ? url : url+", "url+"),
        ("raw ? '打开 PNG ↗' : ", ""),
        ("raw ? '可切换至同帧 4K 视频。' : ", ""),
        (
            "(raw ? '时域处理前，原光比' : '已做时域处理，原光比')",
            "'已做时域处理，原光比'",
        ),
        ("fullCache ? '原图选帧' : '随包原图'", "'4K 选帧'"),
        (
            "current,fullCache || native.get(shot.code)?.pins.includes(current)",
            "current",
        ),
        ("readNative(frame,true)", "readNative(frame)"),
        ("magnify(n, png)", "magnify(n)"),
        ("readNative(n,png)", "readNative(n)"),
        ("at+i,raw", "at+i"),
        ("scan.valueAsNumber,raw", "scan.valueAsNumber"),
        ("b.dataset.original),true", "b.dataset.original)"),
        ("查看对应原图", "查看相应的 4K 视频帧"),
        ("帧原图", "帧的 4K 画面"),
        ("原图 F", "4K · F"),
    ):
        t = t.replace(a, b)
    if any(
        s in t
        for s in (
            "scopeSwitch",
            "take.root",
            "fullCache",
            "PNG 原图",
            'class="road"',
            'class="roof"',
        )
    ):
        raise ValueError("Unexpected local screening layer")
    return t


def arbor(t, images):
    # Publish only the model. Do not carry the private camera poses, photo
    # references, survey diagram or model overlay into the release page.
    data = json.loads(re.search(r"const data=(.+);", t)[1])
    if data["local"] or set(data["items"]) != set("ABCDEF"):
        raise ValueError("Need the model-only arbor page")
    clean = {}
    links = []
    for key, item in data["items"].items():
        camera = item["id"]
        if camera not in VINE or set(item["images"]) != {"bare", "cloud", "dapple"}:
            raise ValueError(key)
        view = {k: item[k] for k in ("id", "title", "short", "note", "lens")}
        view["position"] = "模型观察机位　/　" + camera
        view["images"] = {}
        for mode, ref in item["images"].items():
            name, size = images[ref]
            if name != output_name(73, camera, "-" + mode):
                raise ValueError(ref)
            view["images"][mode] = name.as_posix()
            view["width"], view["height"] = size
        clean[key] = view
        links.append(
            f'<a href="#{key}"><img loading="lazy" alt="" src="../{view["images"]["dapple"]}"><span>{key}　{escape(view["short"])}</span></a>'
        )
    payload = json.dumps(
        {
            "local": False,
            "items": clean,
            "lights": {
                k: v
                for k, v in data["lights"].items()
                if k in ("bare", "cloud", "dapple")
            },
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    if "<" in payload:
        raise ValueError("Invalid camera caption")
    t = replace_one(t, r"const data=[^\n]+;", "const data=" + payload + ";")
    t = replace_one(
        t,
        r'<svg id="plan".*?</figcaption>',
        '<div class="angles">'
        + "".join(links)
        + "</div><figcaption>六个模型视角 · 点击切换对照。© OpenStreetMap contributors · ODbL 1.0</figcaption>",
    )
    t = replace_one(t, r"  document.querySelectorAll\('\[data-loc\]'\).*?\n  \}\);", "")
    t = replace_one(t, r"document.querySelectorAll\('\[data-loc\]'\).*?\n\}\);", "")
    return t.replace(
        "</style>",
        """.angles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.angles img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;margin-bottom:4px}
.angles a{font-size:.86rem;text-decoration:none}.angles a:hover{text-decoration:underline}
@media(max-width:540px){.angles{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>""",
    )


def materials(template, images):
    sys.path.insert(0, str(ROOT / "scripts"))
    from material_book import VIEWS, VIEWS_USED

    info = json.loads((ROOT / "data/metadata/xiasha65-materials.json").read_bytes())
    if [v[0] for v in VIEWS_USED] != SURFACES or len(info["images"]) != 22:
        raise ValueError("Unexpected look development manifest")
    entries = []
    for i, (camera, title, caption) in enumerate(VIEWS_USED):
        view = {
            "camera": camera,
            "name": title,
            "caption": caption,
            "lens": VIEWS[camera][2],
            "height": VIEWS[camera][0][2],
        }
        for phase in ("sun", "after") if i < 4 else ("sun",):
            pair = []
            for version in (62, 65):
                src = f"renders/xiasha{version}/surface/{phase}/{camera}.png"
                if (
                    hashlib.sha256((ROOT / src).read_bytes()).hexdigest()
                    != info["images"][src]
                ):
                    raise ValueError(f"Unverified diagnostic image {camera}")
                pair.append("../" + images[src][0].as_posix())
            view[phase] = pair
        entries.append(view)
    counts = info["counts"]
    return (
        template.replace("@EDITION@", "65")
        .replace("@TREES@", str(counts["trees"]))
        .replace("@SHRUBS@", str(counts["shrubs"]))
        .replace("@TUFTS@", f"{counts['tufts']:,}")
        .replace(
            "@STUDIES@", json.dumps(entries, ensure_ascii=False, separators=(",", ":"))
        )
        .replace("原始 PNG 来自 Cycles", "预览图来自 Cycles 校验图，原尺寸")
        .replace("原始尺寸", "放大对照")
    )


def transform(name, t, images):
    if name.endswith("HDU-axis-xiasha76.html"):
        t = axis(t)
    elif name.endswith("HDU-materials-xiasha65.html"):
        t = materials(t, images)
    elif name.endswith("HDU-Through-the-Lens.html"):
        t = t.replace("HDU-review-xiasha73-draft.html#D15", "HDU-arbor-xiasha73.html#F")
        t = t.replace("整校试帧", "廊下机位").replace(
            "../docs/places.html", "../docs/LANDMARKS-76.html"
        )
        t = t.replace("认一认校园里的 12 个地方", "从 14 个方向辨认校园")
        t = t.replace("分镜与路线", "分镜手册")
    elif "compare-65-68/" in name:
        t = replace_one(
            t,
            r'<a href="\.\./\.\./renders/xiasha65-feature-3840-s32/49265\.png".*?</a>',
            "<span>从 F49265 开始</span>",
        )
        t = re.sub(r'"source":\s*"renders/xiasha(?:65|68)-[^"]+",\s*', "", t)
        t = t.replace("49265 原帧", "始于 F49265 的 4K 片段")
    elif name.endswith("LANDMARKS-76.html"):
        t = t.replace("../renders/xiasha76/reverse/", "release/views/76-").replace(
            '+".png"', '+".jpg"'
        )
        t = t.replace(
            '["同处实渲","HDU-review-xiasha76.html#cam-"+ref]',
            """["看片中机位","HDU-review-xiasha76.html#"+({gateway:"D01",library:"D11",forum:"D13",arena:"D16",east_labs:"D09",residence:"D14"})[entry.source[1]]]""",
        )
        t = t.replace(
            "图片均取自同一座三维校园。",
            "预览图均取自同一座三维校园。© OpenStreetMap contributors · ODbL 1.0。",
        )
    elif name.endswith("HDU-library-xiasha74.html"):
        t = t.replace("HDU-Through-the-Lens.html", "HDU-axis-xiasha76.html")
        t = t.replace("../data/metadata/xiasha74-library.json", "../docs/LIBRARY.md")
        t = t.replace("相机与渲染记录", "取景与建模说明").replace(
            "保留各自的低采样校验图", "展示两版低采样模型预览"
        )
        t = t.replace(
            'mode===2?"cam-"+row[0]',
            'mode===2?(/^(LabsStudy|ParapetStudy)$/.test(row[0])?"D09":"D11")',
        )
        t = t.replace("看配准记录", "看片中机位")
    elif name.endswith("HDU-arbor-xiasha73.html"):
        t = arbor(t, images)
    elif "HDU-pixels-" in name:
        info = json.loads(re.search(r'<script [^>]*id="data"[^>]*>(.+)</script>', t)[1])
        if info["version"] != "xiasha72" or info["start"] != 56001 or info["fps"] != 24:
            raise ValueError("Unexpected film clock")
        links = "".join(
            f'<button data-frame="{int(a["frames"][0])}"><b>{escape(a["name"])}</b> {escape(a["title"])}</button>'
            for a in info["shots"]
        )
        t = (
            Path(__file__)
            .with_name("pixels.html.in")
            .read_text(encoding="utf-8")
            .replace("@PIECES@", links)
        )
    else:
        raise ValueError(name)
    for src, (path, _) in images.items():
        t = t.replace("../" + src, "../" + path.as_posix())
    if any(
        key in t
        for key in (
            "renders/",
            "../data/",
            "references/",
            "HDU-inspect-",
            "file:///",
            "#cam-",
            'id="campus"',
            '"xyz":',
            '"forward":',
        )
    ):
        raise ValueError(f"Unexpected raw or internal reference in {name}")
    return t


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.resolve() != path or path.is_symlink():
        raise ValueError(path)
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(path)
        return
    with path.open("xb") as f:
        f.write(data)


def build(dest):
    if (
        dest.is_symlink()
        or dest.resolve() == ROOT
        or dest.resolve().is_relative_to(ROOT / "output")
    ):
        raise ValueError("Use a separate, empty staging directory")
    dest = dest.resolve()
    images = {}
    for rel, version, key, suffix in inputs():
        source = ROOT / "renders" / rel
        name = output_name(version, key, suffix)
        data, size = preview(source, version, key)
        write(dest / name, data)
        images["renders/" + rel] = name, size
    for name in PAGES:
        source = ROOT / ("docs/materials.html" if "HDU-materials-" in name else name)
        if source.resolve() != source:
            raise ValueError(name)
        page = transform(name, source.read_text(encoding="utf-8"), images)
        write(dest / name, page.encode("utf-8"))
        print(name, len(page))
    print(len(images), "model checks,", len(PAGES), "pages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
