"""Acquire only the Poly Haven CC0 maps in our frozen second surface manifest.

Offline builds use verified files in assets/cache/finishes. Material variants
in older scenes and the generic Courtyard library use surfaces.py instead.
"""

import concurrent.futures
import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

CATALOG = Path("data/metadata/finishes.json")
ROOT = Path("assets/cache/finishes")
AGENT = "HDU-Through-the-Lens/0.2 local art study"


def paths():
    for entry in json.loads(CATALOG.read_text())["surfaces"].values():
        for item in entry["maps"].values():
            url = urlsplit(item["url"])
            assert url.scheme == "https" and url.netloc == "dl.polyhaven.org"
            p = ROOT / Path(url.path).name
            assert p.suffix == ".jpg"
            yield p, item


def validate(data, item):
    return len(data) == item["size"] and hashlib.md5(data).hexdigest() == item["md5"]


def retrieve(pair):
    path, item = pair
    if path.exists():
        if validate(path.read_bytes(), item):
            return
        raise ValueError(f"Changed resource kept at {path}")
    if "--offline" in sys.argv:
        raise FileNotFoundError(path)
    from io import BytesIO

    import requests
    from PIL import Image

    for i in range(3):
        try:
            r = requests.get(item["url"], headers={"User-Agent": AGENT}, timeout=(20, 120))
            r.raise_for_status()
            data = r.content
            if not validate(data, item):
                raise ValueError("digest mismatch " + str(path))
            with Image.open(BytesIO(data)) as im:
                assert list(im.size) == item["pixels"]
                im.verify()
            tmp = path.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(path)
            print("OK", path, len(data), flush=True)
            return
        except (ValueError, requests.RequestException) as e:
            print(e, flush=True)
            if i == 2:
                raise
            time.sleep(2 ** (i + 1))


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    entries = list(paths())
    assert len(entries) == len({path for path, item in entries})
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(retrieve, entries))
    print("Verified", len(entries), sum(rec["size"] for _, rec in entries))
