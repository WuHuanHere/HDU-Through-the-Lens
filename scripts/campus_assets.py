"""Verify the versioned CC0 character and tree inputs. Fetch missing files on request.

For MakeHuman's system pack read only the selected local headers and their
payloads, with HTTP range and hash checks. An existing ZIP is also supported.
No archive-provided path is used as an extraction destination.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/metadata/campus-assets.json"
CACHE = ROOT / "assets/cache"


def manifest():
    data = json.loads(CATALOG.read_text())
    assert data["license"] == "CC0-1.0"
    return data["files"]


def validate(data, record):
    if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError("Unexpected file size or content: " + record["url"])
    if "md5" in record and hashlib.md5(data).hexdigest() != record["md5"]:
        raise ValueError("Poly Haven MD5 did not match")
    if record.get("zip") and zlib.crc32(data) != record["zip"]["crc"]:
        raise ValueError("Member CRC did not match")


def read(session, record, local=None):
    z = record.get("zip")
    if local and z:
        return local.read(z["member"])
    headers = {"Accept-Encoding": "identity"}
    expected = record["bytes"]
    if z:
        start = z["header"]
        expected = min(384 + len(z["member"]) + z["compressed_bytes"], z["pack_bytes"] - start)
        span = f"{start}-{start + expected - 1}"
        headers["Range"] = "bytes=" + span
    with session.get(record["url"], headers=headers, stream=True, timeout=(12, 75)) as response:
        response.raise_for_status()
        if z and (
            response.status_code != 206
            or response.headers.get("Content-Range") != "bytes " + span + "/" + str(z["pack_bytes"])
        ):
            raise IOError("Range or pack size changed. Supply the matching ZIP via --archive.")
        data = response.raw.read(expected + 1)
    if not z:
        return data
    if data[:4] != b"PK\x03\x04" or len(data) != expected:
        raise ValueError("ZIP header missing")
    n, m = struct.unpack("<HH", data[26:30])
    if (
        data[30 : 30 + n] != z["member"].encode()
        or struct.unpack("<H", data[8:10])[0] != z["compression"]
    ):
        raise ValueError("Member location changed")
    offset = 30 + n + m
    raw = data[offset : offset + z["compressed_bytes"]]
    if z["compression"] == zipfile.ZIP_STORED:
        return raw
    if z["compression"] != zipfile.ZIP_DEFLATED:
        raise ValueError("Unsupported compression")
    inflater = zlib.decompressobj(-15)
    result = inflater.decompress(raw, record["bytes"] + 1)
    if not inflater.eof:
        raise ValueError("Truncated or oversized stream")
    return result


def main():
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    from contextlib import ExitStack

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--fetch", action="store_true", help="Download absent files, never overwrite modifications."
    )
    p.add_argument("--archive", type=Path, help="Optional local makehuman_system_assets_cc0.zip")
    p.add_argument("--folder", type=Path, default=CACHE)
    p.add_argument("--only", nargs="+", help="Specific manifest paths for a partial cache test.")
    args = p.parse_args()
    with ExitStack() as stack:
        s = stack.enter_context(requests.Session())
        s.headers.update({"User-Agent": "HDU-Through-the-Lens/1.0 (independent architectural study)"})
        s.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(total=3, backoff_factor=1, status_forcelist=(429, 502, 503, 504))
            ),
        )
        archive = stack.enter_context(zipfile.ZipFile(args.archive)) if args.archive else None
        rows = manifest()
        count = 0
        for name in args.only or rows:
            row = rows[name]
            path = args.folder / name
            if not path.resolve().is_relative_to(args.folder.resolve()):
                raise ValueError("Unexpected cache path")
            if not path.is_file() and args.fetch:
                data = read(s, row, archive)
                validate(data, row)
                path.parent.mkdir(exist_ok=True, parents=True)
                with tempfile.TemporaryDirectory(dir=path.parent) as stage:
                    temp = Path(stage) / "validated"
                    temp.write_bytes(data)
                    path.hardlink_to(temp)
                print("FETCHED", name, flush=True)
            validate(path.read_bytes(), row)
            count += 1
    print("CC0 inputs checked", count)


if __name__ == "__main__":
    main()
