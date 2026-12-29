"""Finite Cycles render of the saved 96-second edit. Run from the project root.

A different camera, recipe or .blend requires a new directory. A batch is
rendered privately. Only complete, decoded RGB PNGs enter the sequence. On
restart, retained PNGs are verified by digest and all gaps are rendered again.
Default on Linux: a transient, memory-limited user scope per Blender process.
There is no timer, scheduled job or background retry after the program exits.
"""

import argparse
import contextlib
import fcntl
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from campus_edit import FIRST, FPS, LAST, edit
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "render",
    "weather",
    "daylight",
    "radiance",
    "clear_day",
    "seasons",
    "powder",
    "cinema",
    "film_finish",
    "shaders",
    "surface_classes",
    "sky_maps",
    "campus_assets",
    "phenology",
    "campus_edit",
    "flight_edit",
    "track_course",
]
SHOTS = list(edit())
SHUTDOWN = "Error: Not freed memory blocks: 2, total unfreed memory 0.000031 MB"


def utc():
    return datetime.now(UTC).isoformat(timespec="seconds")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, doc):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    tmp.replace(path)


def recipe(v, width, samples, overrides, backend, selected, denoise_device="CPU"):
    path = Path("scenes") / (v + ".blend")
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 71
    if width < 320 or width % 16 or samples < 1 or not path.is_file():
        raise ValueError((v, width, samples))
    shots = [
        {
            "name": s["name"],
            "light": s["weather"],
            "first": s["first"],
            "last": s["last"],
            "samples": overrides.get(k, samples),
        }
        for k, s in enumerate(SHOTS, 1)
    ]
    if any(k < 1 or k > len(shots) or n < 1 for k, n in overrides.items()):
        raise ValueError(overrides)
    return {
        "revision": v,
        "scene": str(path),
        "sha256": digest(path),
        "width": width,
        "height": width * 9 // 16,
        "fps": FPS,
        "backend": backend,
        "denoise_device": denoise_device,
        "worker_log_policy": "clean-exit-1",
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
        "scripts": {name: digest(f"scripts/{name}.py") for name in FILES},
        "shots": shots,
        "ranges": selected,
        "format": "RGB8 PNG",
        "shutter": 0.44,
        "denoise": "OIDN · HIGH · ACCURATE · RGB_ALBEDO_NORMAL",
        "seed": 70070,
        "sampling": "BLUE_NOISE",
    }


def split(spec, batch):
    for number, shot in enumerate(spec["shots"], 1):
        n = min(batch, 32 if shot["light"] == "seasons" else 96)
        for low, high in spec["ranges"]:
            last = min(high, shot["last"])
            for i in range(max(low, shot["first"]), last + 1, n):
                yield number, i, min(i + n - 1, last), shot["samples"]


def gaps(first, last, known):
    start = None
    for i in range(first, last + 2):
        if i > last or str(i) in known:
            if start is not None:
                yield start, i - 1
                start = None
        elif start is None:
            start = i


def inspect_png(path, spec):
    with Image.open(path) as im:
        if (
            im.format != "PNG"
            or im.mode != "RGB"
            or im.size != (spec["width"], spec["height"])
        ):
            raise ValueError(f"unexpected image {path}, {im.mode}, {im.size}")
        im.verify()
    with Image.open(path) as im:
        im.load()
        # The locked 21-shot edit has no black frames or fades to white.
        # A failed OIDN pass can still produce a valid, dithered 0..1 PNG.
        overview = im.resize((160, 90), Image.Resampling.BOX).convert("L")
        lo, hi = overview.getextrema()
        if hi - lo < 12:
            raise ValueError(f"flat render {path} ({lo}..{hi})")
    return digest(path)


def telemetry(unit):
    report = {"time": utc()}
    if unit:
        cmd = [
            "systemctl",
            "--user",
            "show",
            unit,
            "-p",
            "MemoryCurrent",
            "-p",
            "MemoryPeak",
            "-p",
            "MemorySwapCurrent",
        ]
        lines = subprocess.run(
            cmd, capture_output=True, text=True, check=False
        ).stdout.splitlines()
        for line in lines:
            prop, value = line.split("=", 1)
            if value.isnumeric() and int(value) < 2**60:
                report[prop] = int(value)
    if shutil.which("nvidia-smi"):
        cmd = [
            "nvidia-smi",
            "--query-gpu=memory.used,temperature.gpu,utilization.gpu",
            "--format=csv,noheader,nounits",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0 and result.stdout.strip():
            vals = result.stdout.splitlines()[0].split(",")
            for key, value in zip(("vram_mib", "celsius", "gpu_percent"), vals):
                if value.strip().isdigit():
                    report[key] = int(value)
    return report


def render_batch(opts, spec, out, first, last, samples):
    stamp = f"{first}-{last}-{time.time_ns()}"
    stage = out / "batches" / stamp
    stage.mkdir(parents=True)
    log = stage / "blender.log"
    cmd = [
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        str(opts.threads),
        spec["scene"],
        "--python-exit-code",
        "1",
        "-P",
        "scripts/render.py",
        "--",
        "--locked",
        spec["revision"],
        "--width",
        str(spec["width"]),
        "--samples",
        str(samples),
        "--out",
        str(stage),
        "--device",
        spec["backend"],
        "--denoise-device",
        spec["denoise_device"],
        "--frames",
        str(first),
        str(last),
    ]
    if spec.get("tile_size"):
        cmd.extend(["--tile-size", str(spec["tile_size"])])
    if spec.get("compositor") == "CPU FULL":
        script = cmd.index("scripts/render.py")
        cmd[script:script] = ["scripts/host_composite.py", "-P"]
    if spec.get("oidn_budget"):
        from oidn_budget import environment

        cmd = environment(spec["oidn_budget"]) + cmd
    unit = None
    if not opts.direct:
        unit = "hdu-cycles-" + stamp + ".service"
        cmd = [
            "systemd-run",
            "--user",
            "--wait",
            "--pipe",
            "--collect",
            "--quiet",
            "--working-directory=" + str(ROOT),
            "--unit=" + unit,
            "--setenv=PATH=" + os.environ["PATH"],
            "--setenv=OPENBLAS_NUM_THREADS=1",
            "--setenv=OMP_NUM_THREADS=4",
            "--setenv=MALLOC_ARENA_MAX=3",
            "-p",
            "Nice=6",
            "-p",
            "MemoryMax=" + opts.ram,
            "-p",
            "MemorySwapMax=" + opts.swap,
            "-p",
            "LimitCORE=0",
            *cmd,
        ]
    t0 = time.monotonic()
    first_time = utc()
    print(first_time, "render", first, last, samples, "spp", stage, flush=True)
    peak = {}
    with log.open("wb") as sink, (stage / "telemetry.jsonl").open("w") as metrics:
        proc = subprocess.Popen(cmd, stdout=sink, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    proc.wait(timeout=12)
                    break
                except subprocess.TimeoutExpired:
                    with contextlib.suppress(OSError, ValueError):
                        snap = telemetry(unit)
                        snap["written"] = sum(
                            (stage / f"{j}.png").is_file()
                            for j in range(first, last + 1)
                        )
                        print(json.dumps(snap), file=metrics, flush=True)
                        for key, val in snap.items():
                            if isinstance(val, int):
                                peak[key] = max(peak.get(key, 0), val)
        except BaseException:
            if unit:
                subprocess.run(["systemctl", "--user", "stop", unit], check=False)
            else:
                proc.terminate()
            proc.wait()
            raise
    event = {
        "start": first_time,
        "end": utc(),
        "elapsed": round(time.monotonic() - t0, 3),
        "first": first,
        "last": last,
        "samples": samples,
        "exit": proc.returncode,
        "peaks": peak,
    }
    save(stage / "status.json", event)
    return stage, event


def render_errors(lines):
    """Identify Blender/Cycles errors, distinct from the observed exit diagnostic.

    Blender 5.3.1's static leak detector occasionally prints a 32-byte
    allocation report as the final line *after* Blender quit. It is preserved
    in the log. Only the exact known trailer on a clean exit is exempt.
    """
    if lines[-2:] == ["Blender quit", SHUTDOWN]:
        lines = lines[:-1]
    errors = re.compile(
        r"\|\s*ERROR\b|^Error:|Traceback \(most recent call last\)|"
        r"out of memory|OIDN error|error running denoiser|failed to denoise|CUDA error",
        re.IGNORECASE,
    )
    return [line for line in lines if errors.search(line)]


def clean_times(stage, spec):
    """A saved PNG does not prove OIDN succeeded.

    Cycles 5.3 may save an image, report a denoising failure in the log
    and raise only on the next render. Quarantine the entire failed attempt.
    Only use timestamps from a clean exit with the expected OIDN device.
    """
    event = json.loads((stage / "status.json").read_text())
    if event["exit"] != 0:
        return {}
    lines = (stage / "blender.log").read_text(errors="replace").splitlines()
    if "DENOISE " + spec["denoise_device"] not in lines:
        return {}
    if spec.get("compositor") == "CPU FULL" and (
        lines.count("COMPOSITOR CPU FULL") != event["last"] - event["first"] + 1
        or "Blender quit" not in lines
    ):
        return {}
    if spec.get("tile_size") and "TILE " + str(spec["tile_size"]) not in lines:
        return {}
    if spec.get("oidn_budget"):
        from oidn_budget import MARK

        # Three RT filters, one each for normal, albedo and beauty.
        if lines.count(MARK) < 3 or spec["denoise_device"] != "GPU":
            return {}
    if render_errors(lines):
        return {}
    elapsed = {}
    for line in lines:
        if line.startswith("RENDER "):
            path, seconds = line[7:].rsplit(" ", 1)
            key = Path(path).stem
            if key in elapsed or not float(seconds) > 0:
                return {}
            elapsed[key] = float(seconds)
    if set(elapsed) != {str(i) for i in range(event["first"], event["last"] + 1)}:
        return {}
    return elapsed


def load_records(out, spec, verify_only):
    path = out / "frames.json"
    known = json.loads(path.read_text()) if path.is_file() else {}
    allowed = {str(j) for a, b in spec["ranges"] for j in range(a, b + 1)}
    logs = {}
    for key, old in list(known.items()):
        if key not in allowed:
            raise ValueError("unexpected manifest row " + key)
        p = out / (key + ".png")
        batch = old["batch"]
        if not re.fullmatch(r"\d+-\d+-\d+", batch):
            raise ValueError("unexpected batch name")
        if batch not in logs:
            logs[batch] = clean_times(out / "batches" / batch, spec)
        intact = (
            p.is_file()
            and digest(p) == old["sha256"]
            and key in logs[batch]
            and logs[batch][key] == old["seconds"]
        )
        if intact and verify_only:
            inspect_png(p, spec)
        if not intact:
            print("missing or altered", p, flush=True)
            if verify_only:
                raise ValueError(p)
            del known[key]
    for png in out.glob("*.png"):
        if png.stem not in allowed:
            raise ValueError("foreign image " + str(png))
        if png.stem not in known:
            if verify_only:
                raise ValueError("unregistered image " + str(png))
            (out / "rejected").mkdir(exist_ok=True)
            png.replace(out / "rejected" / f"{png.stem}-{time.time_ns()}.png")
    if not verify_only:
        save(path, known)
    return known


def run(opts, out, spec):
    source = out / "source.json"
    if source.exists():
        if spec != json.loads(source.read_text()):
            raise ValueError(
                "scene, version or recipe changed. Keep this cache separate."
            )
    elif opts.verify or any(p.name != ".lock" for p in out.iterdir()):
        raise ValueError("missing provenance, cannot resume " + str(out))
    else:
        save(source, spec)
    records = load_records(out, spec, opts.verify)
    expected = sum(b - a + 1 for a, b in spec["ranges"])
    if opts.verify:
        if len(records) != expected:
            raise ValueError(f"{len(records)} of {expected} verified")
        print("VERIFIED", expected, out)
        return
    for _, a, b, n in split(spec, opts.batch):
        for first, last in gaps(a, b, records):
            failures = 0
            while first <= last:
                if shutil.disk_usage(out).free < 5 * 1024**3:
                    raise OSError("insufficient free space for next batch")
                # Active motion and the weather controller must still match
                # the exact original recipe on a long unattended take.
                if any(
                    digest(f"scripts/{k}.py") != h for k, h in spec["scripts"].items()
                ):
                    raise ValueError("script changed during render")
                if digest(spec["scene"]) != spec["sha256"]:
                    raise ValueError("scene changed during render")
                stop = min(first + max(1, opts.batch >> failures) - 1, last)
                stage, evt = render_batch(opts, spec, out, first, stop, n)
                elapsed = clean_times(stage, spec)
                if not elapsed:
                    print("rejected batch, inspect", stage / "blender.log", flush=True)
                count = 0
                for j in range(first, stop + 1):
                    p = stage / f"{j}.png"
                    if not p.is_file() or str(j) not in elapsed:
                        break
                    try:
                        signature = inspect_png(p, spec)
                    except (OSError, SyntaxError, ValueError) as e:
                        print("invalid", p, e, flush=True)
                        break
                    p.replace(out / p.name)
                    records[str(j)] = {
                        "sha256": signature,
                        "seconds": elapsed[str(j)],
                        "samples": n,
                        "batch": stage.name,
                    }
                    count += 1
                save(out / "frames.json", records)
                print(
                    utc(),
                    "accepted",
                    count,
                    f"{len(records)}/{expected}",
                    "exit",
                    evt["exit"],
                    flush=True,
                )
                first += count
                if first <= stop:
                    failures += 1
                    if failures > opts.retries:
                        raise RuntimeError("inspect " + str(stage / "blender.log"))
                if opts.first_batch:
                    if not count:
                        raise RuntimeError("inspect " + str(stage / "blender.log"))
                    print("PILOT BATCH", count, len(records), expected, flush=True)
                    return
    assert len(records) == expected
    print("DONE", out, len(records), digest(out / "frames.json"), flush=True)


def main():
    if ROOT != Path.cwd():
        raise SystemExit("run from project root")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--shot-samples", nargs="*", default=[], metavar="17=56")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--trial",
        nargs="+",
        metavar="57428:57432",
        help="partial ranges in scratch only",
    )
    p.add_argument("--batch", type=int, default=72)
    p.add_argument(
        "--device",
        choices=["CPU", "OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"],
        default="OPTIX",
    )
    p.add_argument("--threads", type=int, default=6)
    p.add_argument("--denoise-device", choices=["CPU", "GPU"], default="CPU")
    p.add_argument(
        "--tile-size", type=int, help="Cycles tile width and height in pixels"
    )
    p.add_argument(
        "--oidn-300",
        action="store_true",
        help="Use the optional local OIDN 2.5.1 build with a 300 MiB RT request",
    )
    p.add_argument("--ram", default="10500M")
    p.add_argument("--swap", default="7400M")
    p.add_argument(
        "--host-composite",
        action="store_true",
        help="Keep final compositing on the CPU at full precision from revision 73",
    )
    p.add_argument(
        "--retries",
        type=int,
        choices=range(4),
        default=3,
        help="How often to reattempt shorter parts of a rejected batch",
    )
    p.add_argument(
        "--first-batch",
        action="store_true",
        help="Stop after one accepted batch for inspection, retaining the full recipe",
    )
    p.add_argument(
        "--direct",
        action="store_true",
        help="do not create memory-limited systemd scopes",
    )
    p.add_argument(
        "--verify", action="store_true", help="only verify an already-complete sequence"
    )
    args = p.parse_args()
    if args.batch < 1 or args.threads < 1:
        p.error("positive batch and thread count required")
    if args.first_batch and args.verify:
        p.error("choose a pilot batch or verify the finished sequence")
    ranges = [[FIRST, LAST]]
    if args.trial:
        ranges = sorted([int(i) for i in part.split(":")] for part in args.trial)
        if not all(FIRST <= a <= b <= LAST for a, b in ranges):
            p.error("trial outside edit")
        if any(a[1] >= b[0] for a, b in itertools.pairwise(ranges)):
            p.error("overlapping trial ranges")
    base = ROOT / ("scratch" if args.trial else "renders")
    out = args.out.resolve()
    if out == base or not out.is_relative_to(base):
        p.error("output must be inside " + str(base))
    overrides = dict(
        tuple(int(i) for i in item.split("=")) for item in args.shot_samples
    )
    if args.device == "CPU" and args.denoise_device == "GPU":
        p.error("GPU denoising requires an active Cycles GPU")
    spec = recipe(
        args.revision,
        args.width,
        args.samples,
        overrides,
        args.device,
        ranges,
        args.denoise_device,
    )
    if args.tile_size is not None:
        if not 8 <= args.tile_size <= 8192:
            p.error("tile size must be between 8 and 8192")
        spec["tile_size"] = args.tile_size
    if args.host_composite:
        if int(args.revision[6:]) < 73:
            p.error("host compositing requires a separate output from revision 73")
        spec["compositor"] = "CPU FULL"
        for name in ("host_composite", "produce_sky"):
            spec["scripts"][name] = digest(f"scripts/{name}.py")
    if args.oidn_300:
        if args.denoise_device != "GPU" or args.device not in ("OPTIX", "CUDA"):
            p.error("--oidn-300 is tested with CUDA or OptiX and --denoise-device GPU")
        from oidn_budget import checked

        spec["oidn_budget"] = checked()
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".lock").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args, out, spec)


if __name__ == "__main__":
    main()
