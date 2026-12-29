"""Reproduce the compact offline Daybreak B screening set from released assets.

Run in a clean checkout after restoring daybreak and daybreak-edit.
Only the approved portable edit and the exact release assets may enter.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from restore import digest

ROOT = Path("HDU-Daybreak-76")
MEDIA = Path("output/xiasha76-daybreak")
FILM = MEDIA / "HDU Through the Lens - 向光跑去.mp4"
BLEND = Path("scenes/xiasha76-cut-daybreak.blend")
DESK = Path("output/HDU-daybreak-xiasha76.html")
ARCHIVE = Path("output/HDU-Daybreak-76.zip")
# Pin both media and code so a changed HTML file or production blend is never
# taken from the user's worktree by accident.
ALLOWED = {
    FILM: "7ab41e93401bf1f2d1824013903334f4899daff07818f5bf0881a0658cb1ebb7",
    BLEND: "3e74860899247ccecd14517289333251090f20123f37e65cd9ad070e6d24b658",
    MEDIA
    / "向光跑去-演奏版.wav": "b0b405a5e88b131e9e0942f47b49fc6601b207037ffb86aa7cb34e3921b6a1be",
    MEDIA
    / "向光跑去-拟音-B.wav": "9bb917557e4f441e1da1ec4b720af401782e2bc92bf13d8b4262736ceb7c16d4",
    MEDIA
    / "向光跑去-放映混音-B.wav": "d7f0a3c11a255cf646b979ede5c6b3e33b8566f6da0d8df2a753f5ab0ac4db01",
    MEDIA
    / "CREDITS.txt": "15deac2d9698eb66d69b22556057838653097047d60b9dc4f5b68bd34dcb767f",
    DESK: "b170fa631eef78632c2482572e1440ac890150d5a881f6a29e351d90fae30e32",
}
README = """向光跑去  /  HDU Through the Lens
下沙校区  ·  第 76 版 B 机位  ·  96 秒  ·  22 镜  ·  1080p  ·  24 fps

请先完整解压，保留 output 和 scenes 两个目录的相对位置。

01  直接观看
双击 output 内的 HDU-daybreak-xiasha76.html。可离线播放。
也可直接用播放器打开 output/xiasha76-daybreak 下的 MP4。

02  沿着音乐看
选择分镜缩图，或用左右键逐帧移动。时间码依次显示分、秒、帧。
下方的波形是演奏版，竖线标示剪点。点击“分轨定位到画面”后可分别听
放映混音、演奏版和校园拟音。三条立体声 WAV 均为 48 kHz、24 位。
穿柱、蹬地、越肩对应剪辑帧 1238、1700、1730。
校内四季经过问鼎广场、三省问天和读书园，止于初雪中的图书馆。
藤廊七跨各占半秒。田径场入弯、起跑和越肩是一条连续航线。

03  再剪辑
使用 Blender 5.3.1 或兼容版本打开 scenes 中的 .blend。画面引用同包 MP4。
音乐和拟音已分别内嵌。移动或改名时请保留一份原件。
此包不含整校三维母版和逐帧 PNG。下载其他场景及公开源码请见
https://github.com/WuHuanHere/HDU-Through-the-Lens

04  署名及限制
这是以真实校园为参考的非官方三维重建。局部尺寸、立面、植被和人物为推断，
不用于实地导航或测绘。校名与标识权益归原权利人。请一并保留同版 CREDITS.txt。
原片署名中的私下研究描述记录制作阶段的用途。公开下载不授予商用或转授权。
来源和使用条件见项目中的 LICENSES.md、SOURCES.md 与 docs/DISTRIBUTION.md。
在本目录执行 sha256sum -c SHA256SUMS 可校验全部解压内容。
"""


def page():
    text = DESK.read_text(encoding="utf-8")
    # The compact set has no dependency on the main site or its production logs.
    for old, new in (
        (
            '<a href="../README.md">工程首页</a>',
            '<a href="../使用说明.txt">使用说明</a>',
        ),
        ('<a href="HDU-axis-xiasha76.html">逐光放映室</a>', ""),
        (
            '<a href="../docs/DAYBREAK-76.md">分镜与配乐</a>',
            '<a href="../使用说明.txt">使用说明</a>',
        ),
        (
            '<a href="../docs/EDITING-76.md">剪辑工程</a>',
            '<a href="../scenes/xiasha76-cut-daybreak.blend" download>剪辑工程</a>',
        ),
        (
            "请在项目根目录用 <code>python scripts/release/restore.py --profile daybreak</code> 恢复影片和分轨，再重新打开本页。",
            "请先完整解压放映包，保留全部文件和目录名称，再用支持 H.264 的浏览器打开本页。",
        ),
    ):
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)
    return text.encode("utf-8")


def info(p):
    entry = ZipInfo((ROOT / p).as_posix(), date_time=(2026, 12, 30, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    entry.compress_type = ZIP_STORED
    return entry


def build(path, portable):
    sources = {k: (portable if k == BLEND else k) for k in ALLOWED}
    for k, src in sources.items():
        if src.is_symlink() or not src.is_file() or digest(src) != ALLOWED[k]:
            raise ValueError(f"Need the exact release file {k}")
    generated = {Path("使用说明.txt"): README.encode("utf-8"), DESK: page()}
    hashes = {
        **ALLOWED,
        **{p: hashlib.sha256(v).hexdigest() for p, v in generated.items()},
    }
    table = "".join(f"{hashes[p]}  {p.as_posix()}\n" for p in sorted(hashes)).encode()
    with ZipFile(path, "x") as z:
        for dest in sorted(hashes):
            if dest in generated:
                z.writestr(info(dest), generated[dest])
            else:
                with sources[dest].open("rb") as src, z.open(info(dest), "w") as out:
                    shutil.copyfileobj(src, out, 1 << 20)
        z.writestr(info("SHA256SUMS"), table)
    with ZipFile(path) as z:
        if (
            z.read((ROOT / "SHA256SUMS").as_posix()) != table
            or len(z.infolist()) != len(hashes) + 1
        ):
            raise ValueError("Invalid archive index")
        for dest, h in hashes.items():
            with z.open(info(dest).filename) as stream:
                sha = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1 << 20), b""):
                    sha.update(chunk)
                if sha.hexdigest() != h:
                    raise ValueError(dest)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--portable", type=Path, default=BLEND)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    if ARCHIVE.is_symlink() or ARCHIVE.parent.resolve() != Path.cwd() / "output":
        raise ValueError(ARCHIVE)
    with tempfile.TemporaryDirectory(dir=ARCHIVE.parent) as d:
        candidate = Path(d) / ARCHIVE.name
        build(candidate, args.portable)
        if args.verify:
            if digest(candidate) != digest(ARCHIVE):
                raise ValueError("Different archive")
        else:
            os.link(candidate, ARCHIVE)
    print(ARCHIVE, ARCHIVE.stat().st_size, digest(ARCHIVE))


if __name__ == "__main__":
    main()
