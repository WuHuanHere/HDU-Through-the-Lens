"""Optional, local build of the Open Image Denoise 2.5.1 API for a small GPU.

The Arch Blender executable dynamically links OIDN. Build only the upstream
public API target against the matching installed core, requesting smaller
internal RT tiles on filter creation. No change to the core, weights, Blender
executable or system libraries. Only explicit render workers use this build.
See docs/PRODUCTION.md for portability and the vanilla Blender alternative.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

VERSION = "2.5.1"
URL = f"https://codeload.github.com/RenderKit/oidn/tar.gz/refs/tags/v{VERSION}"
ARCHIVE = "b8e129690e34608429b21361e9a56dabfb99ef848c1d602bd78d583577ca8d29"
UPSTREAM = "373d962cf62a94e4f2bcd1be97ca095bb1280539e54287bbacfd3185bc72cd7c"
BASE = Path("scratch") / ("oidn-" + VERSION + "-rt300")
LIB = "libOpenImageDenoise.so.2"
CORE = Path("/usr/lib") / ("libOpenImageDenoise_core.so." + VERSION)
CUDA = CORE.with_name("libOpenImageDenoise_device_cuda.so." + VERSION)
CONFIG = Path("/usr/include/OpenImageDenoise/config.h")
MARK = "HDU OIDN RT 300 MB"
CHANGE = r"""
      // HDU Through the Lens, 2026-12-17. Limit RT tile working memory.
      if (std::strcmp(type, "RT") == 0) {
        filter->setInt("maxMemoryMB", 300);
        std::fprintf(stderr, "HDU OIDN RT 300 MB\n");
      }"""


def digest(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def profile(directory=BASE):
    return {
        "upstream": URL,
        "license": "Apache-2.0",
        "archive_sha256": ARCHIVE,
        "version": VERSION,
        "maxMemoryMB": 300,
        "api_sha256": digest(directory / "api.cpp"),
        "lib_sha256": digest(directory / "lib" / LIB),
        "core_sha256": digest(CORE),
        "device_cuda_sha256": digest(CUDA),
        "config_sha256": digest(CONFIG),
        "builder_sha256": digest(__file__),
    }


def checked():
    p = BASE / "lib"
    if (
        p.is_symlink()
        or BASE.is_symlink()
        or (p / LIB).is_symlink()
        or set(p.iterdir()) != {p / LIB}
    ):
        raise ValueError("unexpected local OIDN build directory")
    manifest = profile()
    if json.loads((BASE / "profile.json").read_text()) != manifest:
        raise ValueError("local OIDN build or system dependencies changed")
    return manifest


def environment(expected):
    if not expected or expected != checked():
        raise ValueError("unexpected OIDN build")
    return ["env", f"LD_LIBRARY_PATH={(BASE / 'lib').resolve()}"]


def build(archive):
    if digest(archive) != ARCHIVE:
        raise ValueError("OIDN source SHA-256 mismatch")
    if '#define OIDN_VERSION_STRING "2.5.1"' not in CONFIG.read_text():
        raise ValueError("requires matching system OIDN 2.5.1 headers and libraries")
    if BASE.exists():
        print("EXISTING BUILD", checked())
        return
    with tempfile.TemporaryDirectory(dir=BASE.parent) as temp:
        work = Path(temp).resolve()
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(work, filter="data")
        upstream = work / ("oidn-" + VERSION)
        src = upstream / "api/api.cpp"
        key = "Ref<Filter> filter = device->newFilter(type);"
        if digest(src) != UPSTREAM or src.read_text().count(key) != 1:
            raise ValueError("unexpected OIDN API version")
        out = work / "build"
        (out / "lib").mkdir(parents=True)
        (out / "api.cpp").write_text(src.read_text().replace(key, key + CHANGE))
        shutil.copyfile(upstream / "LICENSE.txt", out / "LICENSE.txt")
        subprocess.run(
            [
                "g++",
                "-O2",
                "-std=c++17",
                "-DNDEBUG",
                "-DOpenImageDenoise_EXPORTS",
                "-fvisibility=hidden",
                "-fPIC",
                "-I.",
                "-I/usr",
                "-I/usr/include/OpenImageDenoise",
                "-shared",
                "-Wl,-z,defs",
                "-Wl,-soname," + LIB,
                str(out / "api.cpp"),
                "-l:" + CORE.name,
                "-o",
                str(out / "lib" / LIB),
            ],
            cwd=upstream,
            check=True,
        )
        env = dict(os.environ, LD_LIBRARY_PATH=str(out / "lib"))
        links = subprocess.check_output(
            ["ldd", shutil.which("blender")], env=env, text=True
        )
        if str(out / "lib" / LIB) not in links or str(CORE) not in links:
            raise RuntimeError("this Blender build does not use the expected OIDN")
        (out / "profile.json").write_text(json.dumps(profile(out), indent=2) + "\n")
        out.rename(BASE)
    print("LOCAL BUILD", checked())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    options = ap.add_mutually_exclusive_group(required=True)
    options.add_argument("--archive", type=Path)
    options.add_argument("--fetch", action="store_true")
    options.add_argument("--check", action="store_true")
    opt = ap.parse_args()
    BASE.parent.mkdir(exist_ok=True)
    if opt.check:
        print(json.dumps(checked(), indent=2))
    elif opt.archive:
        build(opt.archive)
    else:
        with tempfile.TemporaryDirectory(dir=BASE.parent) as temp:
            tar = Path(temp) / "source.tar.gz"
            with urllib.request.urlopen(URL, timeout=40) as r, tar.open("wb") as f:
                shutil.copyfileobj(r, f)
            build(tar)
