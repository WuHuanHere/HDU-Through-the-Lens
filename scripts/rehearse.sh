#!/usr/bin/env bash
# Clean-room, offline build. No access needed to a school photo or the raw GIS archives.
set -euo pipefail
cd "$(dirname "$0")/.."
orig=$PWD
PY=$(realpath --no-symlinks "${PY:-.geo/bin/python}")
export PY
v="${1:-xiasha08}"
mkdir -p scratch
testdir=$(mktemp -d "$orig/scratch/rehearsal-XXXXXX")
mkdir -p "$testdir"/{assets,data,docs}
cp -r scripts "$testdir"/
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && ((10#${BASH_REMATCH[1]}>=65));then
 # Stage the exact dependencies. No previous PNG masks, NPZ, movies,
 # camera tracks, generated diagnostics or unrelated texture sets.
 # For 70+ carry only the checked 96 s sound mix and its stems, never
 # a re-distributed copy of the original third-party recording.
 PYTHONPATH=scripts "$PY" - "$testdir" "$v" <<'INPUTS'
import shutil,sys
from pathlib import Path
from package import kitfiles, ROOT
from finish_maps import paths
from sky_maps import entries
tmp=Path(sys.argv[1])
v=sys.argv[2]
files=[Path(p) for p in kitfiles() if p.startswith("assets/cache/")]
files.extend(p for p,_ in paths())
files.extend(p.relative_to(ROOT) for _,p,_ in entries())
files.append(Path("assets/cache/local/identification.npz"))
if int(v[6:])>=70:
    from campus_assets import manifest, validate
    from score_sky import OUT,check
    for name,record in manifest().items():
        src=Path("assets/cache") / name
        assert src.resolve().is_relative_to(ROOT/"assets/cache")
        validate(src.read_bytes(),record)
        files.append(src)
    check(OUT)
    mix=tmp/"audio/through-sky"
    mix.mkdir(parents=True)
    for item in ("score.json","CREDITS.txt","flight.wav","place.wav","track.wav","master.wav"):
        shutil.copyfile(OUT/item,mix/item)
    check(mix)
if v=="xiasha76":
    # The earlier timelines are still editable in the saved exploration file.
    # Copy their checked inputs too. No legacy synthesis, web or transcoding.
    from axis_audio import verify
    verify(Path("audio"))
    import hashlib,json
    first=Path("audio/through-01/master.wav")
    second=Path("audio/through-02/score.json")
    stems=json.loads(second.read_bytes())["sha256"]
    assert set(stems)=={"felt","strings","hall","ambience","foley","premix","master"}
    (tmp/first.parent).mkdir()
    (tmp/second.parent).mkdir()
    for p in (first,second):
        shutil.copyfile(p,tmp/p)
    for stem, sha in stems.items():
        p=second.parent/(stem+".wav")
        assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        shutil.copyfile(p,tmp/p)
for p in files:
    assert str(p).startswith("assets/cache/") and not p.is_symlink()
    (tmp/p).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(p,tmp/p)
for d in ["data/processed","data/metadata"]:
    shutil.copytree(d,tmp/d,ignore=shutil.ignore_patterns("*"+v+"*","skyline-"+v[6:]+".json"))
print("FROZEN INPUTS",len(files))
INPUTS
else
 cp -r assets/cache "$testdir/assets"/
 cp -r data/processed data/metadata "$testdir/data"/
fi
cp -r assets/props "$testdir/assets"/
cp docs/OFL*.txt "$testdir/docs"/
cd "$testdir"
echo "Rehearsal $testdir"
"$PY" scripts/fit.py
"$PY" scripts/inventory.py
options=()
if [[ "$v" == xiasha09 ]]; then options+=(--facilities);fi
if [[ "$v" == xiasha10 ]]; then options+=(--daylight);fi
if [[ "$v" == xiasha11 ]]; then options+=(--forecourt);fi
if [[ "$v" =~ ^xiasha([0-9]+)$ ]];then
  e=$((10#${BASH_REMATCH[1]}))
  if (( e>=12 ));then
    "$PY" scripts/registration.py
    "$PY" scripts/inventory.py --edition "$e"
    options+=(--edition "$e")
  fi
fi
if (( ${e:-0}>=43 ));then "$PY" scripts/finish_maps.py --offline;fi
if (( ${e:-0}>=60 ));then "$PY" scripts/sky_maps.py --offline;fi
if (( ${e:-0}>=70 ));then "$PY" scripts/campus_assets.py;fi
# Some ZIP readers restore shell scripts as ordinary, non-executable files.
bash scripts/make.sh "$v" "${options[@]}"
if [[ "$v" != xiasha76 ]]; then "$PY" scripts/score.py; fi
bash scripts/studio.sh "$v"
nav=()
if (( ${e:-0}>=72 ));then
 # Test the new files, not the reports copied alongside other editions.
 # Each Blender check starts from the scene as saved on disk.
 for scene in "$v" "$v-explore";do
    blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_flight.py
    if (( e>=73 ));then
        blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_vine.py
    fi
    if (( e>=74 ));then
        blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_porch.py
    fi
    if (( e==76 ));then
        blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_axis.py
        blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_year.py
    fi
 done
 for side in east west;do
    blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py -- "--$side"
 done
 if (( e>=73 ));then
    "$PY" scripts/vine_fit.py > "data/metadata/$v-proportions.json"
 fi
 nav=(-- --export-positions)
fi
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/navigate.py -P scripts/check_navigation.py "${nav[@]}"
if (( ${e:-0}>=65 ));then
 for scene in "$v" "$v-explore";do
   blender -b --factory-startup -t 4 "scenes/$scene.blend" --python-exit-code 1 -P scripts/fingerprint.py -P scripts/check_finishes.py
 done
fi
"$PY" - "$orig" "$v" <<'PY'
import sys, hashlib, json, numpy as np
from pathlib import Path
orig=Path(sys.argv[1])
filename=Path('scratch')/(sys.argv[2]+'.npz')
def digest(path):
    h=hashlib.sha256()
    with np.load(path,allow_pickle=False) as cache:
        for k in sorted(cache.files):
            h.update(k.encode())
            h.update(cache[k].tobytes())
    return h.hexdigest()
h=digest(filename)
if (orig/filename).is_file():
    assert h==digest(orig/filename),'geometry or metadata mismatch'
print('MODEL',h)
checks=['data/metadata/buildings.csv','data/metadata/geometry.json','data/metadata/west.json','data/metadata/walk.json','audio/through-01/master.wav']
v=sys.argv[2]
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=12:
    checks+=[f"data/metadata/buildings-{v}.csv",f"data/metadata/plan-{v}.json","data/metadata/registration.json"]
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=23:
    checks.append("data/metadata/registration-23.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=24:
    checks.append("data/metadata/registration-24.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=25:
    checks.append("data/metadata/registration-25.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=31:
    checks.append("data/metadata/registration-31.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=32:
    checks.append("data/metadata/registration-32.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=34:
    checks.append("data/metadata/registration-34.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=35:
    checks.append("data/metadata/registration-35.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=36:
    checks.append("data/metadata/registration-36.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=37:
    checks.append("data/metadata/registration-37.json")
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=39:
    checks.extend(["data/metadata/registration-39.json","data/metadata/xinbo-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=43:
    checks.extend(["data/metadata/finishes.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=44:
    checks.extend(["data/metadata/registration-44.json","data/metadata/xinren-study.json","data/metadata/xinren-west.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=48:
    checks.extend(["data/metadata/registration-48.json","data/metadata/garden-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=50:
    checks.extend(["data/metadata/registration-50.json","data/metadata/xinyi-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=52:
    checks.extend(["data/metadata/registration-52.json","data/metadata/xinli-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=55:
    checks.extend(["data/metadata/registration-55.json","data/metadata/xinzhi-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=58:
    checks.extend(["data/metadata/registration-58.json","data/metadata/xincheng-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=61:
    checks.extend(["data/metadata/registration-61.json","data/metadata/east-study.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=63:
    checks.extend(["audio/through-02/master.wav","audio/through-02/score.json"])
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=65:
    checks.extend(f"assets/cache/{v}-{mask}.png" for mask in ("streetmask","kiln","veins","runoff","chips"))
    for suffix in ("","-explore"):
        checks.extend([f"data/metadata/geometry-{v}{suffix}.json",f"data/metadata/{v}{suffix}-surfaces.json"])
    checks.extend(f"audio/through-02/{stem}.wav" for stem in ("strings","felt","hall","ambience","foley","premix"))
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=70:
    checks.extend([f"assets/cache/{v}-epdm.png","audio/through-sky/score.json","audio/through-sky/CREDITS.txt"])
    checks.extend(f"audio/through-sky/{stem}.wav" for stem in ("flight","place","track","master"))
elif v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=68:
    checks.extend([f"assets/cache/{v}-epdm.png","audio/through-rise/score.json"])
    checks.extend(f"audio/through-rise/{stem}.wav" for stem in ("kit","drive","keys","lead","air","place","mix","master"))
if v.startswith("xiasha") and v[6:].isdigit() and int(v[6:])>=72:
    # Packed .blend bytes include session-specific metadata. Bind each
    # receipt to its own file, then compare the actual measurements.
    def checked_report(name, scene):
        p=Path("data/metadata")/(name+".json")
        reports=[]
        for base in (orig, Path.cwd()):
            doc=json.loads((base/p).read_text())
            if scene is not None:
                with (base/"scenes"/(scene+".blend")).open("rb") as stream:
                    assert doc.pop("scene_sha256")==hashlib.file_digest(stream,"sha256").hexdigest(),p
            assert not doc.get("issues"),p
            reports.append(doc)
        assert reports[0]==reports[1],(p,[k for k in reports[0] if reports[0][k]!=reports[1].get(k)])
        print("MATCHED",name)
    for name in (v,v+"-explore"):
        checked_report(name+"-flight",name)
        if int(v[6:])>=73: checked_report(name+"-vine",name)
        if int(v[6:])>=74: checked_report(name+"-porch",name)
        if v == "xiasha76":
            checked_report(name+"-axis", name)
            checked_report(name+"-calendar", None)
    for suffix in ("-audit","-west-audit"):
        checked_report(v+"-explore"+suffix,None)
    checked_report(v+"-positions",v+"-explore")
    if int(v[6:])>=73: checked_report(v+"-proportions",None)
for item in checks:
    if (orig/item).exists():assert Path(item).read_bytes()==(orig/item).read_bytes(),item
print('OFFLINE REBUILD OK')
PY
