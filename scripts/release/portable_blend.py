"""Make a separate Blender 5.x release copy of a known generated file.

Requires Python 3.14 and the SHA-256 of a reviewed project snapshot. Only
NUL-terminated fixed-width path fields in this project's seekable Zstandard
layout are eligible. Unknown paths or a different format stop the operation.
Work from the project root. Always open and check the result in Blender too.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import tempfile
from pathlib import Path, PurePosixPath

from compression import zstd

FOOTER = struct.Struct("<IBI")
PAIR = struct.Struct("<II")
MAGIC = 0x8F92EAB1
TABLE = 0x184D2A5E
PRIVATE = (
    b"/home/",
    b"/Users/",
    b"/.codex/",
    b"/references/",
    b"/data/raw/",
    b"codex-clipboard-",
    b"IMG2026",
    b".heic",
    b"BEGIN OPENSSH",
    b"github_pat_",
    b"Authorization: Bearer",
)
PREFIXES = ("assets/cache/", "assets/props/", "audio/through-", "output/xiasha")
MAX_BLOCK = 16 * 1024 * 1024
# The old exploration builds linked to a frozen copy of the same soundtrack.
# Only these two directory fields and the exact master file were verified.
FROZEN_AUDIO = re.compile(
    r"scratch/v([0-9]{2})keep/(audio/through-0[12]/(?:master[.]wav)?)"
)
REVIEWED_AUDIO = {
    "01": "4ccce0703b45744e67e1d9c96113632f96a6ac9a9a19dbd110d3265ea0926cd3",
    "02": "7938781cb7a88d7e5f6c5a3c1c18d778380592e29ce4afcd0e68bc68e805b1f2",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_table(stream):
    stream.seek(-FOOTER.size, os.SEEK_END)
    count, flag, magic = FOOTER.unpack(stream.read(FOOTER.size))
    if not 0 < count <= 100000 or flag or magic != MAGIC:
        raise ValueError("Expected seekable Zstandard without per-frame checksums")
    length = FOOTER.size + PAIR.size * count
    start = stream.seek(-length - PAIR.size, os.SEEK_END)
    if PAIR.unpack(stream.read(PAIR.size)) != (TABLE, length):
        raise ValueError("Invalid seek table")
    rows = [PAIR.unpack(stream.read(PAIR.size)) for _ in range(count)]
    if not all(0 < n <= MAX_BLOCK and 0 < m <= MAX_BLOCK for n, m in rows):
        raise ValueError("Unexpected block length")
    if sum(n for n, _ in rows) != start:
        raise ValueError("Compressed extent mismatch")
    stream.seek(0)
    return rows


def encode_table(rows):
    return (
        PAIR.pack(TABLE, FOOTER.size + PAIR.size * len(rows))
        + b"".join(PAIR.pack(*v) for v in rows)
        + FOOTER.pack(len(rows), 0, MAGIC)
    )


def relocate(block, root, home, *, source=None):
    data = None
    changed = []
    for m in re.finditer(rb"/home/|/Users/", block):
        offset = m.start()
        end = block.find(b"\0", offset, offset + 1024)
        if offset < 2 or block[offset - 2 : offset] != b"\0\0" or end < 0:
            raise ValueError("Unexpected or split path field")
        old = block[offset:end]
        if old == home:
            new = b"//"
        elif old.startswith(root + b"/"):
            value = old[len(root) + 1 :].decode("utf-8")
            match = FROZEN_AUDIO.fullmatch(value)
            if match:
                if source is None or source.name != f"xiasha{match[1]}-explore.blend":
                    raise ValueError("Frozen soundtrack belongs to another edition")
                value = check_frozen_audio(value, match[2])
            if (
                not value.startswith(PREFIXES)
                or any(t in value for t in ("..", "\\", ":", "//"))
                or not value.isprintable()
                or PurePosixPath(value).is_absolute()
            ):
                raise ValueError("Non-release project path")
            new = b"//../" + value.encode("utf-8")
        else:
            raise ValueError("Path outside the reviewed project")
        if len(new) > len(old):
            raise ValueError("New path exceeds original field width")
        if data is None:
            data = bytearray(block)
        data[offset:end] = new.ljust(len(old), b"\0")
        changed.append(new.decode("utf-8"))
    return (bytes(data) if data is not None else block), changed


def check_frozen_audio(value, target):
    """Allow a snapshot or the original build's link to the exact release path."""
    old = Path(value.removesuffix("master.wav")) / "master.wav"
    new = Path(target.removesuffix("master.wav")) / "master.wav"
    expected = REVIEWED_AUDIO[new.parent.name[-2:]]
    for path in ((new,) if old.resolve() == Path.cwd() / new else (old, new)):
        if (
            path.resolve() != Path.cwd() / path
            or not path.is_file()
            or digest(path) != expected
        ):
            raise ValueError(
                "Frozen and released soundtrack must match the approved recording"
            )
    return target


def portable(src, dst, expected):
    src, dst = Path(src), Path(dst)
    if (
        src.resolve() != Path.cwd() / src
        or src.is_symlink()
        or src.suffix != ".blend"
        or src.resolve().parent != Path.cwd() / "scenes"
        or dst.exists()
        or dst.is_symlink()
        or dst.suffix != ".blend"
        or dst.resolve().is_relative_to(Path.cwd() / "scenes")
    ):
        raise ValueError(
            "Use a source directly under scenes and a new release destination"
        )
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("Require a recorded SHA-256")
    root, home = os.fsencode(Path.cwd()), os.fsencode(Path.home())
    dst.parent.mkdir(parents=True, exist_ok=True)
    modified, fields, rows = 0, [], []
    source, output = hashlib.sha256(), hashlib.sha256()
    last = b""
    with (
        tempfile.NamedTemporaryFile(dir=dst.parent, suffix=".partial") as out,
        src.open("rb") as inp,
    ):
        layout = read_table(inp)
        for i, (n, size) in enumerate(layout):
            old = inp.read(n)
            source.update(old)
            raw = zstd.decompress(old)
            if len(raw) != size or i == 0 and not raw.startswith(b"BLENDER"):
                raise ValueError("Unexpected Blender block")
            block, updates = relocate(raw, root, home, source=src)
            if len(block) != size or any(
                marker in last + block[:96] or marker in block for marker in PRIVATE
            ):
                raise ValueError(f"Unresolved workstation data at block {i}")
            last = block[-96:]
            if updates:
                frame = zstd.compress(block, level=4)
                if zstd.decompress(frame) != block:
                    raise ValueError("Recompression mismatch")
                fields.extend(updates)
                modified += 1
            else:
                frame = old
            out.write(frame)
            output.update(frame)
            rows.append((len(frame), size))
        source.update(inp.read())
        if source.hexdigest() != expected or not fields:
            raise ValueError("No matching signed source or path fields")
        table = encode_table(rows)
        out.write(table)
        output.update(table)
        out.flush()
        os.fsync(out.fileno())
        temp = Path(out.name)
        with temp.open("rb") as verify:
            if read_table(verify) != rows or digest(temp) != output.hexdigest():
                raise ValueError("Invalid output table or disk digest")
        # Hard linking fails on collision. The production input is never opened for writing.
        os.link(temp, dst)
    return {
        "path": src.as_posix(),
        "original": expected,
        "sha256": output.hexdigest(),
        "bytes": dst.stat().st_size,
        "changed_blocks": modified,
        "blocks": len(rows),
        "paths": fields,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--sha256", required=True)
    args = cli.parse_args()
    print(
        json.dumps(
            portable(args.source, args.destination, args.sha256), ensure_ascii=False
        )
    )
