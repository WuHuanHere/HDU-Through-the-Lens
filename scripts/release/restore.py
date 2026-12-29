"""Restore selected published assets without overwriting working files.

Run `python scripts/release/restore.py --list` from a checkout (Python 3.10+).
Downloads are anonymous, HTTPS-only, resumable, and SHA-256 verified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath

REPO = "WuHuanHere/HDU-Through-the-Lens"
ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/release/manifest.json"
LIMIT = 2**31
CHUNK = 1 << 20

# A profile selects exact release assets, with no implied downloads of
# historical scenes, frame caches or unrelated soundtrack auditions.
PROFILES = {
    "screen": (
        "campus-master.mp4",
        "campus-detail.mp4",
        "under-canopy.mp4",
        "xiasha76-1920.mp4",
        "four-seasons.mp4",
        "library-to-residence.mp4",
        "xiasha74-and-76.mp4",
        "xiasha74-street.mp4",
        "HDU-review-xiasha76.html",
        "HDU-walk-xiasha76.html",
        "xinyi-3840.mp4",
        "four-seasons-3840.mp4",
        "wenyi-3840.mp4",
        "vine-walk-3840.mp4",
        "sprint-3840.mp4",
        "yueya-lake-3840.mp4",
    ),
    "lake": (
        "xiasha65-F19-49265-4K.mp4",
        "xiasha65-clean.mp4",
        "xiasha68-clean.mp4",
        "xiasha76-1920.mp4",
        "yueya-lake-3840.mp4",
    ),
    "history": (
        "xiasha72-1920.mp4",
        "xiasha72-3840.mp4",
        "xiasha73-D15-3840.mp4",
        "xiasha74-1920.mp4",
        "D15-72-73.mp4",
        "HDU-360-xiasha72.html",
        "HDU-review-xiasha72.html",
        "HDU-review-xiasha74.html",
        "HDU-walk-xiasha73.html",
        "HDU-walk-xiasha74.html",
    ),
    "wind": (
        "wind.mp4",
        "wind-v04b.mp4",
        "wind.wav",
        "wind-mix.wav",
        "wind-foley.wav",
        "campus-master.mp4",
    ),
    "daybreak": (
        "daybreak.mp4",
        "daybreak-credits.txt",
        "daybreak-instrumental.wav",
        "daybreak-foley-B.wav",
        "daybreak-mix-B.wav",
        "HDU-daybreak-xiasha76.html",
    ),
    "master-edit": ("xiasha76-cut-master.blend", "campus-master.mp4"),
    "wind-edit": ("xiasha76-cut-wind.blend", "wind.mp4"),
    "daybreak-edit": (
        "xiasha76-cut-daybreak.blend",
        "daybreak.mp4",
        "daybreak-credits.txt",
    ),
    "daybreak-stage": ("xiasha76-daybreak-b.blend", "daybreak-credits.txt"),
}


def available_profiles(rows):
    counts = {}
    for row in rows:
        name = row["asset"]
        counts[name] = counts.get(name, 0) + 1
    return {
        profile: names
        for profile, names in PROFILES.items()
        if all(counts.get(n) == 1 for n in names)
    }


def url(row):
    return f"https://github.com/{REPO}/releases/download/{row['tag']}/{row['asset']}"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if (
            target.scheme != "https"
            or target.username
            or target.password
            or target.port not in (None, 443)
            or target.hostname
            not in {
                "github.com",
                "release-assets.githubusercontent.com",
                "objects.githubusercontent.com",
                "github-releases.githubusercontent.com",
            }
        ):
            raise ValueError("Unexpected release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load(path=MANIFEST):
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("version") != 1 or doc.get("repo") != REPO or not doc.get("files"):
        raise ValueError("Unsupported or empty manifest")
    paths, names = set(), set()
    for r in doc["files"]:
        key, obj = r["path"], r["asset"]
        p = PurePosixPath(key)
        if (
            not key.isprintable()
            or p.as_posix() != key
            or len(p.parts) < 2
            or p.parts[0] not in ("scenes", "output", "audio", "assets")
            or any(k.startswith(".") or k.endswith((" ", ".")) for k in p.parts)
            or re.search(r'[\\:*?"<>|]', key)
            or key.casefold() in paths
            or p.suffix
            not in (
                ".mp4",
                ".wav",
                ".mp3",
                ".png",
                ".html",
                ".blend",
                ".txt",
                ".jpg",
                ".zip",
            )
            or not re.fullmatch(r"[a-f0-9]{64}", r["sha256"])
            or type(r["bytes"]) is not int
            or not 0 < r["bytes"] < LIMIT
            or not re.fullmatch("[a-z0-9-]+", r["group"])
            or not re.fullmatch("hdu[a-z0-9-]+", r["tag"])
            or not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]*", obj)
            or PurePosixPath(obj).suffix != p.suffix
            or (r["tag"], obj) in names
        ):
            raise ValueError(f"Invalid asset entry: {key!r}")
        names.add((r["tag"], obj))
        paths.add(key.casefold())
    return doc["files"]


def destination(base, rel):
    dest = base.joinpath(*PurePosixPath(rel).parts)
    if dest.resolve() != dest or not dest.is_relative_to(base):
        raise ValueError(f"Unsafe path or link: {rel}")
    return dest


def matching(path, row):
    return (
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size == row["bytes"]
        and digest(path) == row["sha256"]
    )


def partial(dest, row):
    p = dest.with_name(f".{dest.name}.{row['sha256'][:16]}.part")
    if p.is_symlink():
        raise ValueError(f"Refusing symlink: {p.name}")
    if p.exists():
        s = p.stat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_size > row["bytes"]:
            raise ValueError(f"Invalid partial file: {p.name}")
    return p


def transfer(row, tmp, opener):
    length = row["bytes"]
    offset = tmp.stat().st_size if tmp.exists() else 0
    if offset == length:
        return
    headers = {"User-Agent": "HDU-Through-the-Lens/1", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    req = urllib.request.Request(url(row), headers=headers)
    with opener.open(req, timeout=90) as response:
        if response.status == 206:
            if (
                response.headers.get("Content-Range")
                != f"bytes {offset}-{length - 1}/{length}"
            ):
                raise ValueError("Unexpected response range")
        elif response.status == 200:
            offset = 0
        else:
            raise OSError(f"HTTP {response.status}")
        if (
            int(response.headers.get("Content-Length", length - offset))
            != length - offset
        ):
            raise OSError("Incorrect download length")
        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        with os.fdopen(os.open(tmp, flags, 0o600), "wb") as target:
            if os.fstat(target.fileno()).st_nlink != 1:
                raise ValueError("Unexpected hard link")
            target.seek(offset)
            target.truncate()
            while offset < length:
                data = response.read(min(CHUNK, length - offset))
                if not data:
                    raise OSError("Download interrupted")
                target.write(data)
                offset += len(data)
            if response.read(1):
                raise ValueError("Oversized response")
            target.flush()
            os.fsync(target.fileno())


def restore(base, r, opener):
    dest = destination(base, r["path"])
    if dest.exists():
        if matching(dest, r):
            return "已有"
        raise FileExistsError(f"保留已有文件。请改用干净的 --dest 目录  {dest}")
    dest.parent.mkdir(exist_ok=True, parents=True)
    tmp = partial(dest, r)
    if shutil.disk_usage(dest.parent).free < r["bytes"] - (
        tmp.stat().st_size if tmp.exists() else 0
    ):
        raise OSError("磁盘空间不足")
    for attempt in range(4):
        try:
            transfer(r, tmp, opener)
            break
        except (OSError, TimeoutError) as exc:
            if (
                attempt == 3
                or isinstance(exc, urllib.error.HTTPError)
                and exc.code in (401, 403, 404)
            ):
                raise
            time.sleep(2 ** (attempt + 1))
    if not matching(tmp, r):
        raise ValueError(f"SHA-256 校验失败。保留原文件，请检查临时文件  {tmp}")
    # Install only if the destination is still absent. Never replace a user file.
    try:
        os.link(tmp, dest)
    except FileExistsError:
        raise
    except OSError:
        with tmp.open("rb") as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out, CHUNK)
        if not matching(dest, r):
            raise OSError(f"复制后校验失败  {dest}")
    tmp.unlink()
    return "完成"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dest", type=Path, default=ROOT, help="目标工程目录")
    cli.add_argument("--group", action="append", default=[], help="选择一组，可重复")
    cli.add_argument(
        "--profile", action="append", default=[], help="按放映或编辑用途选择，可重复"
    )
    cli.add_argument(
        "--file", action="append", default=[], help="按完整相对路径或附件名选择，可重复"
    )
    cli.add_argument("--list", action="store_true", help="列出分组和大小")
    cli.add_argument("--all", action="store_true", help="选择所有版本，需较多磁盘空间")
    cli.add_argument("--check", action="store_true", help="仅检查已有文件，不联网")
    cli.add_argument("--dry-run", action="store_true", help="列出文件，不联网")
    opt = cli.parse_args()
    rows = load()
    groups = sorted({r["group"] for r in rows})
    profiles = available_profiles(rows)
    if opt.list or not (opt.all or opt.group or opt.file or opt.profile):
        if profiles:
            print("按用途选择  --profile")
            for name, files in profiles.items():
                size = sum(r["bytes"] for r in rows if r["asset"] in files)
                print(f"{name:<20} {len(files):3d} 项 {size / 2**20:9.1f} MiB")
        print("按类型选择  --group")
        for g in groups:
            group = [r for r in rows if r["group"] == g]
            print(
                f"{g:<20} {len(group):3d} 项 {sum(r['bytes'] for r in group) / 2**20:9.1f} MiB"
            )
        return
    if set(opt.group) - set(groups):
        cli.error("分组无效。请用 --list 查看可用分组")
    if set(opt.profile) - set(profiles):
        cli.error("当前清单没有此用途的完整附件。请用 --list 查看可用项")
    selected = {name for key in opt.profile for name in profiles[key]}
    for item in opt.file:
        if sum(item in (r["asset"], r["path"]) for r in rows) != 1:
            cli.error(f"请指定唯一文件路径  {item}")
    batch = [
        r
        for r in rows
        if opt.all
        or r["group"] in opt.group
        or r["asset"] in selected
        or r["path"] in opt.file
        or r["asset"] in opt.file
    ]
    print(
        f"{len(batch)} 项，合计 {sum(r['bytes'] for r in batch) / 2**20:.1f} MiB",
        flush=True,
    )
    base = opt.dest.expanduser().resolve()
    opener = urllib.request.build_opener(ReleaseRedirect())
    errors = 0
    for r in batch:
        try:
            if opt.dry_run:
                print(r["path"], url(r))
            elif opt.check:
                if not matching(destination(base, r["path"]), r):
                    raise ValueError("缺失或校验失败")
            else:
                print(restore(base, r, opener), r["path"], flush=True)
        except (OSError, ValueError) as exc:
            print(r["path"], str(exc), file=sys.stderr)
            errors += 1
    if errors:
        raise SystemExit(f"未完成 {errors} 项")
    if opt.check:
        print("SHA-256 全部通过")


if __name__ == "__main__":
    main()
