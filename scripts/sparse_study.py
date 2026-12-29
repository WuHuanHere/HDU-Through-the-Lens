"""Optional, entirely local multi-view study for authorised architectural footage.

Run separately from .geo with pycolmap installed. Reconstruct in arbitrary local
units. No telemetry, publishing, geolocation, image exports or Blender dependency.
Use continuous fixed-lens shots. For joined takes, first check lens consistency. Work
products remain with other private references and are not build prerequisites.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

BASE = Path("references/survey")


def run(key, stage, threads, overlap, lock=False):
    import pycolmap as pc

    keys = key.split("+")
    paired = len(keys) > 1
    frames = sorted(p for take in keys for p in (BASE / "motion").glob(take + "_????.jpg"))
    assert len(frames) >= 5 and set(keys) <= set(json.loads((BASE / "index.json").read_text()))
    if paired:
        assert lock
    out = BASE / "studies" / (key + "-" + stage)
    out.mkdir(exist_ok=True, parents=True)
    info = out / "source.json"
    sources = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in frames}
    if info.exists() and json.loads(info.read_text()) != sources:
        raise ValueError("Frames changed. Use a new study name.")
    info.write_text(json.dumps(sources, indent=2) + "\n")
    path = out / "images"
    path.mkdir(exist_ok=True)
    for f in frames:
        link = path / f.name
        if not link.is_symlink():
            link.symlink_to(Path("../../../motion") / f.name)
        assert link.samefile(f)
    db = out / "features.db"
    dest = out / "results"
    dest.mkdir(exist_ok=True)
    src = pc.ImageReaderOptions()
    src.camera_model = "SIMPLE_RADIAL"
    # The existing 3-view Wending fit gives roughly 28 mm full-frame equivalent.
    # Use this only as an initial guess. Refine the focal and radial coefficients.
    src.default_focal_length_factor = 28.0 / 36.0
    settings = out / "settings.json"
    spec = dict(pycolmap=pc.__version__, mode="fixed" if lock else "free", overlap=overlap)
    if settings.exists() and json.loads(settings.read_text()) != spec:
        raise ValueError("Choose a new study name for a different calibration or matching mode")
    settings.write_text(json.dumps(spec, indent=2) + "\n")
    if lock:
        # Median of the long-baseline single-frame-size orbits. This is a constraint
        # for forward-looking, weak-baseline material, not an EXIF measurement.
        src.camera_params = "1175.0,800.0,450.0,0.031"
    extraction = pc.FeatureExtractionOptions()
    extraction.num_threads = threads
    extraction.use_gpu = False
    extraction.max_image_size = 1600
    extraction.sift.max_num_features = 6300
    print("EXTRACTION", pc.__version__, len(frames), flush=True)
    pc.extract_features(
        database_path=db,
        image_path=path,
        camera_mode=pc.CameraMode.SINGLE,
        reader_options=src,
        extraction_options=extraction,
        device=pc.Device.cpu,
    )
    matcher = pc.FeatureMatchingOptions()
    matcher.use_gpu = False
    matcher.num_threads = threads
    pairs = pc.SequentialPairingOptions()
    pairs.overlap = overlap
    pairs.quadratic_overlap = False
    pairs.loop_detection = False
    print("MATCHING", len(frames), flush=True)
    if paired:
        dense = pc.ExhaustivePairingOptions()
        dense.block_size = 32
        pc.match_exhaustive(
            database_path=db, matching_options=matcher, pairing_options=dense, device=pc.Device.cpu
        )
    else:
        pc.match_sequential(
            database_path=db, matching_options=matcher, pairing_options=pairs, device=pc.Device.cpu
        )
    options = pc.IncrementalPipelineOptions()
    options.num_threads = threads
    options.min_model_size = min(10, len(frames))
    options.extract_colors = False
    options.ba_refine_focal_length = True
    options.ba_refine_extra_params = True
    options.ba_refine_principal_point = False
    if lock:
        options.ba_refine_focal_length = False
        options.ba_refine_extra_params = False
        options.mapper.abs_pose_refine_extra_params = False
        options.mapper.abs_pose_refine_focal_length = False
        options.mapper.init_max_forward_motion = 0.994
        options.mapper.init_min_tri_angle = 8 if paired else 5
        options.mapper.init_min_num_inliers = 120
        if paired:
            options.min_num_matches = 36
            options.ba_global_frames_ratio = 1.22
            options.ba_global_points_ratio = 1.23
    options.random_seed = 42017
    print("MAPPING", flush=True)
    if not (out / "done.json").exists():
        models = pc.incremental_mapping(
            database_path=db, image_path=path, output_path=dest, options=options
        )
        assert models
        best = max(models, key=lambda k: models[k].num_reg_images())
        (out / "done.json").write_text(json.dumps({"best": best}))
    else:
        best = json.loads((out / "done.json").read_text())["best"]
    for other in sorted(dest.iterdir()):
        if not other.name.isdigit():
            continue
        name = "study" if int(other.name) == best else "component-" + other.name
        export(pc, other, out / (name + ".npz"), paired, key)


def export(pc, part, target, paired, key):
    rec = pc.Reconstruction(part)
    print(rec.summary(), flush=True)
    ids = []
    centres = []
    rotations = []
    intrinsics = []
    for val in sorted(rec.images.values(), key=lambda im: im.name):
        cam = rec.camera(val.camera_id)
        assert cam.model_name == "SIMPLE_RADIAL"
        ids.append(
            int(Path(val.name).stem.replace("_", ""))
            if paired
            else int(Path(val.name).stem.split("_")[1])
        )
        centres.append(val.projection_center())
        rotations.append(val.cam_from_world().rotation.matrix())
        intrinsics.append(cam.params)
    points = []
    lengths = []
    errors = []
    for k, point in rec.points3D.items():
        points.append(point.xyz)
        lengths.append(point.track.length())
        errors.append(point.error)
    np.savez_compressed(
        target,
        xyz=points,
        error=errors,
        length=lengths,
        ids=ids,
        centre=centres,
        rotation=rotations,
        intrinsics=intrinsics,
    )
    print("STUDY", key, ids, intrinsics[0], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("clip", type=str)
    p.add_argument("--study", default="a")
    p.add_argument("--threads", type=int, default=5)
    p.add_argument("--overlap", type=int, default=6)
    p.add_argument("--fixed", action="store_true")
    a = p.parse_args()
    assert all(k.isdigit() and len(k) == 4 for k in a.clip.split("+")) and a.study.isalnum()
    run(a.clip, a.study, a.threads, a.overlap, a.fixed)
