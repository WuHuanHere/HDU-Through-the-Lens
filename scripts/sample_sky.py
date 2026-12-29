"""Check a few native frames without launching a second production render.

A saved production has priority, even if it is still in progress. For a new
revision the optional --render argument runs a finite, isolated trial only.
Camera timing is the 96 s campus_edit timeline. Revisit points after a recut.
"""

import argparse
import fcntl
import hashlib
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from pixel_desk import planned
from produce_sky import ROOT, digest

OVERRIDES = {10: 34, 15: 34, 17: 34, 18: 36, 20: 36, 21: 36}
PRESETS = ("quick", "focus", "edit", "motion")


def arguments(revision, ranges):
    if not re.fullmatch(r"xiasha[0-9]+", revision) or int(revision[6:]) < 72:
        raise ValueError("requires a locked xiasha72 or later campus_edit master")
    parts = [f"{a}:{b}" for a, b in ranges]
    if not parts or parts != [f"{a}:{b}" for a, b in planned("quick", parts)]:
        raise ValueError(
            "split ranges at cuts and merge adjacent frames before sampling"
        )
    scene = Path("scenes", revision + ".blend")
    tag = hashlib.sha256((digest(scene) + " " + " ".join(parts)).encode()).hexdigest()[
        :16
    ]
    trial = Path("scratch", f"{revision}-native-{tag}")
    if trial.is_symlink() or trial.resolve().parent != ROOT / "scratch":
        raise ValueError(trial)
    py = sys.executable
    command = [
        py,
        "scripts/worker_memory.py",
        py,
        "-u",
        "scripts/produce_sky.py",
        revision,
        "--width",
        "3840",
        "--samples",
        "32",
        "--out",
        str(trial),
        "--device",
        "OPTIX",
        "--denoise-device",
        "GPU",
        "--tile-size",
        "4096",
        "--oidn-300",
        "--shot-samples",
        *(f"{k}={v}" for k, v in OVERRIDES.items()),
        "--threads",
        "4",
        "--batch",
        "12",
        "--ram",
        "9900M",
        "--swap",
        "5000M",
        "--trial",
        *parts,
    ]
    return trial, command


@contextmanager
def reserve(lock):
    """Same advisory lock as the local batch runner. Don't queue another GPU job."""
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+") as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("已有制作任务在运行，等完成后再试拍。") from None
        for path in Path("renders").glob("*-sky-*/.lock"):
            with path.open("rb") as other:
                try:
                    fcntl.flock(other.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise SystemExit(f"正在写入 {path.parent}，未启动试拍。") from None
        yield


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("--preset", choices=PRESETS, default="quick")
    p.add_argument("--at", nargs="+", metavar="FRAME[:LAST]")
    p.add_argument(
        "--render",
        action="store_true",
        help="allow a separate native trial for a new revision",
    )
    args = p.parse_args()
    if Path.cwd() != ROOT:
        p.error("run from the project root")
    try:
        ranges = list(planned(args.preset, args.at or []))
        trial, command = arguments(args.revision, ranges)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    count = sum(b - a + 1 for a, b in ranges)
    print(f"{count} 张，{len(ranges)} 段，3840 × 2160，32–36 采样。", flush=True)
    raw = Path("renders", args.revision + "-sky-3840")
    view = [sys.executable, "scripts/pixel_desk.py", "--preset", args.preset]
    if args.at:
        view.extend(["--at", *args.at])
    if (raw / "source.json").exists():
        if not (raw / "frames.json").is_file():
            p.error("正式序列尚无可用登记，未启动重复试拍。")
        print("只读正式序列", raw, flush=True)
        view.insert(2, str(raw))
        post = Path("renders", args.revision + "-post-3840")
        if post.is_dir():
            view.extend(["--post", str(post)])
    else:
        if args.render:
            if not __debug__ or os.getenv("PYTHONOPTIMIZE"):
                p.error("trial verification requires Python assertions")
            with reserve(Path("scratch/stone69/job.lock")):
                if (raw / "source.json").exists():
                    p.error("正式序列已经建立，请重试读取。")
                subprocess.run(command, check=True)
        elif not (trial / "frames.json").is_file():
            print("未启动渲染。加 --render 后将在独立目录试拍", trial)
            print(" ".join(command[command.index("--trial") + 1 :]))
            return
        view.insert(2, str(trial))
    subprocess.run(view, check=True)


if __name__ == "__main__":
    main()
