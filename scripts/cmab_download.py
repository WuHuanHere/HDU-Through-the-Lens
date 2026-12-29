"""Obtain a pinned, independently published CMAB city extract. Reject partial responses."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

dest = Path("data/raw/cmab")
repo = "DannHiroaki/China-Building-Footprints-CMAB-Mirror"
commit = "54a422e56d7a41fad2b9028710b58d717bead9cd"
stem = "processed_977_20220409_all"
record = Path("data/metadata/cmab-977.json")


def acquire(info):
    url = info["url"]
    path = dest / info["name"]
    tmp = path.with_suffix(path.suffix + ".part")
    for attempt in range(3):
        if path.exists():
            assert path.stat().st_size == info["bytes"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == info.get(
                "sha256", info.get("lfs_oid")
            )
            return info
        try:
            with requests.get(url, timeout=(20, 150), stream=True) as r:
                r.raise_for_status()
                if r.status_code != 200:
                    raise RuntimeError("Incomplete HTTP status")
                with tmp.open("wb") as output:
                    for chunk in r.iter_content(1024 * 1024):
                        output.write(chunk)
            assert tmp.stat().st_size == info["bytes"], tmp.stat()
            data = tmp.read_bytes()
            h = hashlib.sha256(data).hexdigest()
            if info.get("lfs_oid"):
                assert h == info["lfs_oid"]
            else:
                assert (
                    hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == info["git_oid"]
                )
            if "sha256" in info:
                assert info["sha256"] == h
            info["sha256"] = h
            tmp.rename(path)
            print("Verified", path.name, len(data), flush=True)
            return info
        except (requests.RequestException, RuntimeError, AssertionError) as e:
            print(path.name, "attempt", attempt + 1, str(e).split("?")[0][:96], flush=True)
            if attempt == 2:
                raise RuntimeError("unable to validate " + path.name) from None
            time.sleep(3 * (attempt + 1))


def main():
    dest.mkdir(parents=True, exist_ok=True)
    if record.exists():
        meta = json.loads(record.read_text())
    else:
        url = f"https://huggingface.co/api/datasets/{repo}/tree/{commit}/zhejiang"
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        rows = []
        for item in r.json():
            if not item["path"].startswith("zhejiang/" + stem + "."):
                continue
            rows.append(
                dict(
                    name=Path(item["path"]).name,
                    url=f"https://huggingface.co/datasets/{repo}/resolve/{commit}/" + item["path"],
                    bytes=item["size"],
                    lfs_oid=item.get("lfs", {}).get("oid"),
                    git_oid=item["oid"],
                )
            )
        assert len(rows) == 5
        meta = dict(
            dataset="CMAB · Zhejiang 977",
            mirror="https://huggingface.co/datasets/" + repo,
            revision=commit,
            listing=url,
            doi="10.6084/m9.figshare.27992417.v2",
            authors="Yecheng Zhang, Huimin Zhao, Ying Long",
            license="CC BY 4.0 per mirror",
            access="2026-12-13",
            files=rows,
        )
    with ThreadPoolExecutor(max_workers=2) as ex:
        meta["files"] = list(ex.map(acquire, meta["files"]))
    if not record.exists():
        record.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
