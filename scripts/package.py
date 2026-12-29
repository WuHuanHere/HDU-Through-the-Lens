"""Whitelisted non-geographic release, separate local working archive, integrity manifest."""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
output = Path("output")
output.mkdir(exist_ok=True)


def digest(p):
    with open(p, "rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def write(name, entries):
    dst = output / (name + ".zip")
    if dst.exists():
        raise FileExistsError(dst)
    tmp = dst.with_suffix(".zip.tmp")
    manifest = []
    with ZipFile(tmp, "w", allowZip64=True) as z:
        for member, item in sorted(entries.items()):
            src = Path(item)
            if not src.is_file() or src.is_symlink():
                raise FileNotFoundError(src)
            assert not member.startswith("/") and ".." not in Path(member).parts
            method = (
                ZIP_STORED
                if src.suffix in (".blend", ".mp4", ".png", ".jpg", ".hdr", ".zip")
                else ZIP_DEFLATED
            )
            z.write(
                src, member, compress_type=method, compresslevel=4 if method != ZIP_STORED else None
            )
            manifest.append(f"{digest(src)}  {member}")
        z.writestr("SHA256SUMS", "\n".join(manifest) + "\n")
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(entries) + 1
    tmp.replace(dst)
    print(name, len(entries), dst.stat().st_size, digest(dst))


def kitfiles():
    files = [
        "assets/library/Courtyard-03.blend",
        "assets/library/blender_assets.cats.txt",
        "data/metadata/surfaces.json",
        "LICENSE",
    ]
    files += [
        "scripts/" + name + ".py"
        for name in "components mesh facade botany furniture shaders library score surfaces".split()
    ]
    catalog = json.loads(Path("data/metadata/surfaces.json").read_text())
    for item in catalog.values():
        for spec in item.values():
            p = Path("assets/cache") / Path(spec["url"]).name
            assert not p.is_symlink() and p.suffix in (".jpg", ".hdr")
            assert hashlib.md5(p.read_bytes()).hexdigest() == spec["md5"]
            files.append(str(p))
    files += ["audio/through-01/" + stem + ".wav" for stem in ("ambience", "music", "premix", "master")]
    return {f: f for f in files}


def kit():
    entries = kitfiles()
    entries["README.md"] = "docs/COURTYARD.md"
    entries["requirements.txt"] = "docs/kit-requirements.txt"
    entries["Preview.png"] = "renders/kit3-0001.png"
    write("Courtyard-03", entries)


def publicfiles():
    entries = kitfiles()
    entries.update(
        {
            "README.md": "docs/PUBLIC.md",
            "requirements.txt": "docs/kit-requirements.txt",
            ".gitignore": "docs/public.gitignore",
            ".gitattributes": "docs/public.gitattributes",
            "scripts/kit_verify.py": "scripts/kit_verify.py",
            "Preview.png": "renders/kit3-0001.png",
        }
    )
    return entries


def verify_public(folder):
    # The public repository has its own root commit. Nothing from the local
    # Git history or a live scene may be added implicitly, even on a later run.
    folder = Path(folder).resolve()
    entries = publicfiles()
    keys = set(
        subprocess.check_output(["git", "ls-files", "-z"], text=True, cwd=folder)
        .rstrip("\0")
        .split("\0")
    )
    assert keys == set(entries) | {"SHA256SUMS"}, keys ^ set(entries)
    for name, source in entries.items():
        p = folder / name
        assert not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(folder), name
        if name.endswith(".blend"):
            raw = subprocess.check_output(["zstd", "-qdc", str(p)])
            assert not any(
                v in raw
                for v in (str(ROOT).encode(), b"/home/", b"/Users/", b"/.codex/", b"identification.npz")
            ), name
        else:
            assert p.read_bytes() == Path(source).read_bytes(), name
    print("PUBLIC ALLOWLIST OK", len(keys))


def full(v, latest):
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\x00")
    entries = {k: k for k in tracked if k}
    assert not any(k.startswith(("references/", "data/raw/", "scratch/", ".git/")) for k in entries)
    entries.update(kitfiles())
    if int(latest.removeprefix("xiasha")) >= 14:
        mark = "assets/cache/local/identification.npz"
        entries[mark] = mark
    for item in [
        "scenes/" + v + ".blend",
        "scenes/" + v + "-explore.blend",
        "scenes/white01.blend",
        f"output/HDU-review-{v}.html",
        f"output/HDU Through the Lens - {v} - 1920.mp4",
        f"output/HDU Through the Lens - {v} - cover.png",
        f"renders/{v}/cover-4k/CoverLow.png",
        "renders/kit3-0001.png",
        f"scratch/{v}.npz",
        f"scratch/{v}-walk.json",
    ]:
        entries[item] = item
    for version in (v, latest):
        for suffix in ("", "-explore"):
            key = f"scenes/{version}{suffix}.blend"
            entries[key] = key
        for name in [
            f"output/HDU-review-{version}.html",
            f"scratch/{version}.npz",
            f"scratch/{version}-walk.json",
            f"scratch/{version}-west-walk.json",
            f"scratch/{version}-west-camera.json",
        ]:
            entries[name] = name
        for asset in Path("renders", version).rglob("*.png"):
            entries[str(asset)] = str(asset)
    write("HDU-" + latest + "-local", entries)


def local_inputs(v):
    """Frozen reconstruction inputs. This list must never flow into publicfiles()."""
    from finish_maps import paths, validate
    from sky_maps import entries as skies
    from sky_maps import validate as validate_sky

    assert re.fullmatch("xiasha[0-9]+", v) and int(v[6:]) >= 65
    entries = kitfiles()
    for path, item in paths():
        assert validate(path.read_bytes(), item), path
        entries[str(path)] = str(path)
    for _, p, item in skies():
        assert validate_sky(p.read_bytes(), item), p
        name = str(p.relative_to(ROOT))
        entries[name] = name
    score = Path("audio/through-02/score.json")
    entries[str(score)] = str(score)
    hashes = json.loads(score.read_text())["sha256"]
    assert set(hashes) == {"felt", "strings", "hall", "ambience", "foley", "premix", "master"}
    for name, expected in hashes.items():
        wav = score.parent / (name + ".wav")
        assert digest(wav) == expected, wav
        entries[str(wav)] = str(wav)
    for name in [
        "assets/cache/local/identification.npz",
        f"scratch/{v}.npz",
        f"scratch/{v}-walk.json",
        f"scratch/{v}-west-walk.json",
        f"scratch/{v}-west-camera.json",
        f"scenes/{v}.blend",
        f"scenes/{v}-explore.blend",
        "scenes/white01.blend",
        "renders/kit3-0001.png",
    ]:
        entries[name] = name
    for label in ("streetmask", "runoff", "kiln", "veins", "chips"):
        name = f"assets/cache/{v}-{label}.png"
        entries[name] = name
    return entries


def campus(v):
    """Local working copy with 4K master, offline book and locked frame index."""
    from verify_stage import check

    entries = local_inputs(v)
    tracked = subprocess.check_output(["git", "ls-files", "-z"], text=True).rstrip("\0").split("\0")
    for path in tracked:
        assert path.startswith(
            (
                "data/processed/",
                "data/metadata/",
                "docs/",
                "scripts/",
                "assets/props/",
                "assets/library/",
            )
        ) or path in {
            ".gitignore",
            "AGENTS.md",
            "LICENSE",
            "LICENSES.md",
            "PROJECT_STATE.md",
            "README.md",
            "SOURCES.md",
            "TODO.md",
            "requirements.txt",
        }, path
        if path.startswith("assets/library/"):
            assert path == "assets/library/blender_assets.cats.txt"
        entries[path] = path
    check(v)
    for pixels in (3840, 1920):
        meta = json.loads(Path(f"data/metadata/film-{v}-{pixels}.json").read_text())
        path = Path(meta["video"])
        assert path == output / f"HDU Through the Lens - {v} - {pixels}.mp4"
        assert digest(path) == meta["sha256"] and meta["decoded"] == 1536
        entries[str(path)] = str(path)
    for name in ("cover.png",):
        p = f"output/HDU Through the Lens - {v} - {name}"
        entries[p] = p
    book = f"output/HDU-review-{v}.html"
    assert "../references/" not in Path(book).read_text()
    entries[book] = book
    study = f"output/HDU-materials-{v}.html"
    entries[study] = study
    # Copy only the provenance of the 4K frames, never install a partial
    # frame cache that might break a clean resumption on another machine.
    origin = json.loads(Path(f"data/metadata/{v}-conform-3840.json").read_text())
    source = Path(origin["source"])
    assert source.parent == Path("renders") and source.name.startswith(v + "-feature-3840-s")
    for name in ("source.json", "frames.json"):
        entries[f"output/provenance/{source.name}/{name}"] = str(source / name)
    for pic in Path("renders", v).rglob("*.png"):
        # Only generated diagnostics from this scene. No desktop images.
        if "viewport" not in pic.parts:
            entries[str(pic)] = str(pic)
    write("HDU-" + v + "-local", entries)


def verify_archive(archive):
    """Verify local ZIPs and prefixed Courtyard git archives without extracting."""
    with ZipFile(archive) as z:
        files = z.namelist()
        assert len(files) == len(set(files)), "duplicate archive member"
        prefix = "" if "SHA256SUMS" in files else "HDU-Through-the-Lens/"
        lines = z.read(prefix + "SHA256SUMS").decode().splitlines()
        paths = set()
        for line in lines:
            expected, name = line.split("  ", 1)
            members = Path(name).parts
            assert members and not Path(name).is_absolute() and ".." not in members
            assert Path(name).as_posix() == name and "\\" not in name and ":" not in name
            assert members[0] not in ("references", ".git", ".geo", ".venv")
            assert members[:2] != ("data", "raw")
            assert name not in paths and name != "SHA256SUMS"
            paths.add(name)
            with z.open(prefix + name) as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, name
        permitted = {prefix + p for p in paths | {"SHA256SUMS"}}
        if prefix:
            assert paths == set(publicfiles()), "unexpected public kit member"
            parents = {
                str(q) + "/" for f in permitted for q in Path(f).parents if q.parts
            }
            permitted.update(parents)
        assert set(files) == permitted, set(files) ^ permitted
        for entry in z.infolist():
            assert (entry.external_attr >> 16) & 0o170000 != 0o120000
            assert not entry.is_dir() or entry.file_size == 0
    print("ARCHIVE VERIFIED", archive, len(paths), digest(archive))


def record(v):
    items = sorted(
        set(
            [
                *output.glob("*.zip"),
                *output.glob("*.mp4"),
                *output.glob("*.png"),
                *output.glob("*.html"),
                *output.glob("*.bundle"),
                *Path("scenes").glob("*.blend"),
                *Path("assets/library").glob("*.blend"),
                *Path("audio/through-01").glob("*.wav"),
                *Path("audio/through-02").glob("*.wav"),
            ]
        )
    )
    (output / "SHA256SUMS").write_text("".join(digest(p) + "  " + str(p) + "\n" for p in items))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "kit":
        kit()
    elif mode == "public":
        verify_public(sys.argv[2])
    elif mode == "campus":
        campus(sys.argv[2])
    elif mode == "verify":
        verify_archive(sys.argv[2])
    elif mode == "local":
        full(sys.argv[2], sys.argv[3])
    elif mode == "hash":
        record(sys.argv[2])
    else:
        raise ValueError(mode)
