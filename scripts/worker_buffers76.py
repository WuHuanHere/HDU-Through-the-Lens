"""Optional file-backed large render allocations on this Linux workstation.

Exact-source reproduction of the two local, process-scoped changes from
the F57759 comparison. No installation or elevated privileges. This path
is for the pinned system Blender/oneTBB build only. Use normal Blender to
open the delivered scenes, edit, walk through campus or render elsewhere.
"""

import argparse
import concurrent.futures
import ctypes as c
import fcntl
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "scripts/worker76"
VERSION = "2023.3.0"
ARCHIVE = f"oneTBB-{VERSION}.tar.gz"
PROOF = ROOT / "data/metadata/xiasha76-buffer-trial.json"
STORE = ROOT / "scratch" / f"buffers-{VERSION}-76"
LIB = "arena/libtbbmalloc.so.2"
BUDGET = 7960


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def references():
    pin = json.loads(PROOF.read_bytes())["disk_test"]
    for part in ("heap.cpp", "arena.py"):
        template = HERE / (part + ".in")
        assert template.resolve() == template and sha(template) == pin[part]
    return pin


def check(base):
    refs = references()
    assert (
        base.is_dir() and base.resolve() == base and base.stat().st_uid == os.getuid()
    )
    assert not base.stat().st_mode & 0o077
    for k in ("heap.cpp", "arena.py", LIB):
        path = base / k
        assert path.resolve() == path and sha(path) == refs[k], path
    print("VERIFIED WORKER", refs[LIB], flush=True)


def edit(src, old, new):
    text = src.read_text()
    assert text.count(old) == 1
    src.write_text(text.replace(old, new))


def build(archive):
    # Use only the previously reviewed tarball, supplied as a local file.
    assert archive.is_file() and sha(archive) == references()[ARCHIVE]
    if STORE.exists():
        check(STORE)
        return
    with tempfile.TemporaryDirectory(dir=STORE.parent, prefix="tbb-build76-") as temp:
        home = Path(temp)
        dest = home / "result"
        dest.mkdir(mode=0o700)
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(home, filter="data")
        source = home / f"oneTBB-{VERSION}"
        for k in ("heap.cpp", "arena.py"):
            shutil.copyfile(HERE / (k + ".in"), dest / k)
        folder = dest / "scoped"
        folder.mkdir()
        for key in ("src", "include"):
            shutil.copytree(source / key, folder / key)
        code = folder / "src/tbbmalloc"
        edit(
            code / "tbbmalloc_internal.h",
            "#define BACKEND_HAS_MREMAP __linux__",
            "// HDU: reallocations use the upstream copy path for fixed length regions.\n"
            "#define BACKEND_HAS_MREMAP 0",
        )
        fn = "void* getRawMemory (size_t size, PageType pageType) {"
        edit(
            code / "backend.cpp",
            fn,
            "// HDU: Normal allocations can use the opt-in scratch backing store.\n"
            'extern "C" void *campus_block(size_t);\n' + fn + "\n"
            "    if (pageType == REGULAR) {\n"
            "        if (void *p = campus_block(size)) return p;\n"
            "    }",
        )
        export = "src/tbbmalloc/def/lin64-tbbmalloc.def"
        edit(
            folder / export,
            "scalable_calloc;",
            "/* HDU: Explicit opt-in and accounting. */\n"
            "campus_heap_begin;\ncampus_heap_stats;\nscalable_calloc;",
        )
        files = [
            f"src/tbbmalloc/{n}.cpp"
            for n in ("backend", "backref", "frontend", "large_objects", "tbbmalloc")
        ]
        files += ["src/tbb/itt_notify.cpp", "../heap.cpp"]
        flags = [
            "g++",
            "-c",
            "-std=c++17",
            "-fPIC",
            "-O3",
            "-DNDEBUG",
            "-Wall",
            "-fno-rtti",
            "-fno-exceptions",
            "-flifetime-dse=1",
            "-fcf-protection=full",
            "-fstack-clash-protection",
            "-D_GLIBCXX_NO_ASSERTIONS",
            "-Wp,-U_GLIBCXX_ASSERTIONS",
            "-D__TBBMALLOC_BUILD",
            "-D__TBB_USE_ITT_NOTIFY",
            "-Iinclude",
            "-pthread",
        ]
        subprocess.run([*flags, *files], check=True, cwd=folder)
        (dest / "arena").mkdir(mode=0o700)
        subprocess.run(
            [
                "gcc",
                "-shared",
                "-Wl,-z,defs",
                "-Wl,-soname,libtbbmalloc.so.2",
                "-Wl,--version-script=" + export,
                "-o",
                "../" + LIB,
                *(Path(f).stem + ".o" for f in files),
                "-pthread",
                "-ldl",
            ],
            check=True,
            cwd=folder,
        )
        # Only the library and our own two source templates survive this build.
        shutil.rmtree(folder)
        check(dest)
        dest.rename(STORE)


def test(base):
    check(base)
    lib = c.CDLL(str(base / LIB), use_errno=True)
    ptr, sz = c.c_void_p, c.c_size_t

    def typed(name, ret, *args):
        fn = getattr(lib, name)
        fn.argtypes = list(args)
        fn.restype = ret
        return fn

    begin = typed("campus_heap_begin", c.c_int, c.c_int, sz, sz)
    stat = typed("campus_heap_stats", sz, c.c_int)
    alloc = typed("scalable_malloc", ptr, sz)
    resize = typed("scalable_realloc", ptr, ptr, sz)
    release = typed("scalable_free", None, ptr)

    def probe(i):
        n = (i + 1) * 200021
        p = alloc(n)
        assert p
        c.memset(p, i, n)
        q = resize(p, n * 3 + 128)
        assert q and c.string_at(q, n) == bytes([i]) * n
        reduced = resize(q, n // 3)
        assert reduced and c.string_at(reduced, n // 3) == bytes([i]) * (n // 3)
        release(reduced)

    with tempfile.TemporaryDirectory(dir=base) as tmp:
        fd = os.open(tmp, os.O_TMPFILE | os.O_RDWR | os.O_CLOEXEC, 0o600)
        try:
            os.ftruncate(fd, 1 << 30)
            assert begin(fd, 1 << 30, 65536) == 0 and begin(fd, 1 << 30, 65536) == -1
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(probe, range(17)))
            assert not os.listdir(tmp)
            x = [stat(i) for i in range(4)]
            assert 0 < x[1] <= x[0] and x[2] == 0 and x[3] + x[1] == 1 << 30
            print("BUFFER CONTENTS INTACT", x)
        finally:
            os.close(fd)


def resume(numbers):
    import native_resume
    import span_render76 as span
    import span_study76 as trial

    assert numbers and set(numbers) <= set(span.PILOT)
    options = SimpleNamespace(
        threads=4,
        ram="8100M",
        swap="4750M",
        direct=False,
        batch=1,
        verify=False,
        first_batch=False,
        retries=0,
    )
    for n in numbers:
        out = span.folder(n).resolve(strict=True)
        assert out == ROOT / span.folder(n)
        spec = span.recipe(n)
        with (out / ".lock").open("a+") as guard, span.axis_uhd.cpu_logs(span.core):
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            old = span.validate(n, spec, out)
            trial.check(n, old)
            total = sum(b - a + 1 for a, b in spec["ranges"])
            print("SIGNED INPUTS", n, len(old), total, flush=True)
            if len(old) < total:
                assert (
                    shutil.disk_usage(out).free
                    >= 24 * 2**30 + (total - len(old)) * 24 * 2**20
                )
                native_resume.render_missing(options, out, spec)
            full = span.validate(n, spec, out, complete=True)
            assert full.items() >= old.items()
            trial.check(n, full)
            print("COMPLETE", n, len(full), sha(out / "frames.json"), flush=True)


def launch(task, args):
    check(STORE)
    budget = 12288 if task == "daybreak-uhd" else BUDGET
    program = Path(shutil.which("blender") or "missing").resolve(strict=True)
    assert program == Path("/usr/bin/blender")
    assert os.sysconf("SC_PAGESIZE") == 4096
    if shutil.disk_usage(STORE).free < 24 * 2**30:
        raise OSError("Check free space before allocating render buffers")
    with (
        (STORE / ".lock").open("a+") as guard,
        tempfile.TemporaryDirectory(dir=STORE, prefix="worker-") as work,
    ):
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        tmp = Path(work) / "tmp"
        tmp.mkdir(mode=0o700)
        q = lambda x: shlex.quote(str(x))
        shim = Path(work) / "blender"
        shim.write_text(f"""#!/bin/bash
set -eu
if [[ "${{1:-}}" == -b && "${{2:-}}" == --factory-startup && "${{3:-}}" == -t ]]; then
    export TMPDIR={q(tmp)} HDU_HEAP_BUDGET={budget} LD_LIBRARY_PATH={q(STORE / "arena")}${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}
    exec {q(program)} "${{@:1:4}}" --python-exit-code 1 -P {q(STORE / "arena.py")} "${{@:5}}"
fi
exec {q(program)} "$@"
""")
        shim.chmod(0o700)
        env = dict(
            os.environ,
            PATH=work + os.pathsep + os.environ["PATH"],
            PYTHONPATH=str(ROOT / "scripts"),
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="2",
            MALLOC_ARENA_MAX="2",
            PYTHONNOUSERSITE="1",
        )
        child = [sys.executable, "-P", "-u"]
        if task == "span":
            child.extend(["scripts/worker_buffers76.py", "_resume"])
        elif task == "smoke":
            assert not args
            child = [
                "blender",
                "-b",
                "--factory-startup",
                "-t",
                "2",
                "--python-expr",
                "import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)",
            ]
        else:
            child.append(
                "scripts/"
                + {
                    "wind": "wind_capture76",
                    "native": "wind_uhd76",
                    "daybreak": "daybreak_capture76",
                    "daybreak-uhd": "daybreak_uhd76",
                }[task]
                + ".py"
            )
        subprocess.run(
            [sys.executable, "scripts/worker_memory.py", *child, *args],
            env=env,
            check=True,
        )


def main():
    if not __debug__ or Path.cwd() != ROOT or not sys.platform.startswith("linux"):
        raise SystemExit("Requires Linux at the project root with assertions")
    os.umask(0o077)
    STORE.parent.mkdir(exist_ok=True)
    assert STORE.parent.resolve() == STORE.parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "task",
        choices=(
            "build",
            "test",
            "smoke",
            "wind",
            "native",
            "daybreak",
            "daybreak-uhd",
            "span",
            "_resume",
        ),
    )
    cli.add_argument("args", nargs=argparse.REMAINDER)
    opt = cli.parse_args()
    if opt.task == "build":
        assert len(opt.args) == 1
        build(Path(opt.args[0]))
    elif opt.task == "test":
        assert not opt.args
        test(STORE)
    elif opt.task == "_resume":
        # Only enter the CPU resume through both of the scoped Blender launchers.
        assert Path(shutil.which("blender")).parent.name.startswith("allocator-")
        resume([int(i) for i in opt.args])
    else:
        launch(opt.task, opt.args)


if __name__ == "__main__":
    main()
