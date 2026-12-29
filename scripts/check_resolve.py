"""Small OpenCV regression checks. Does not load Blender, movies or any user file."""

import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np
import resolve_shot as resolve
import rooms_detail as detail


def validate_kernel():
    # The input increases by four per column. Output centre i sees 2i+0.5.
    ramp = np.broadcast_to(
        (np.arange(32, dtype="uint8") * 4)[None, :, None], (16, 32, 3)
    ).copy()
    for method in detail.FILTERS:
        result = detail.reduce_frame(ramp, method)
        assert result.shape == (8, 16, 3)
        assert (
            np.max(np.abs(result[1, 2:-2, 0].astype("i2") - np.arange(18, 114, 8))) <= 1
        )
        assert np.all(detail.reduce_frame(np.full_like(ramp, 224), method) == 224)
        turned = detail.reduce_frame(np.rot90(ramp).copy(), method)
        assert np.max(cv.absdiff(turned, np.rot90(result))) <= 1
    for wrong in (ramp[:15], ramp[:, :17], ramp.astype("f"), ramp[:, :, :2]):
        try:
            detail.reduce_frame(wrong, "tent")
        except ValueError:
            continue
        raise AssertionError("accepted an unsupported pixel format")
    field = np.zeros_like(ramp)
    field[:, 7:] = 255
    for method in detail.POSITIVE_KERNELS:
        # A hard edge must stay monotone, without new dark or bright outlines.
        test = detail.reduce_frame(field, method)
        assert np.all(np.diff(test.astype("i2"), axis=1) >= 0)
        for ix in (0, 1):
            test = detail.reduce_frame(np.roll(field, ix, axis=1), method)
            assert np.all(np.diff(test[:, 1:-1].astype("i2"), axis=1) >= 0)
    stripes = np.zeros_like(ramp)
    stripes[:, ::2] = 255
    for method in detail.POSITIVE_KERNELS:
        y = detail.reduce_frame(stripes, method)
        assert np.max(np.abs(y.astype("i2") - 128)) <= 1


def validate_motion():
    # One deterministic image, shifted by one pixel each time. No stored data.
    rng = np.random.default_rng(7)
    texture = cv.GaussianBlur(
        rng.integers(0, 256, (1080, 1920, 3), np.uint8), (3, 3), 0.7
    )

    def refs():
        for n in range(3):
            img = np.roll(texture, n, axis=1)
            yield img, img

    rows = resolve.measurements(refs(), 10, 12)
    stats = resolve.summary(*rows)
    assert stats["triples"] == 1
    for method in ("original", "trial"):
        track = stats["lk"][method]
        assert track["old"] == track["new"] and track["matched"] > 0
    assert stats["contrast"]["strong"]["pooled"] == 1
    assert stats["contrast"]["medium"]["pooled"] == 1
    assert stats["dis"]["old"] == stats["dis"]["new"]
    assert not any(stats["bias"].values())
    with tempfile.TemporaryDirectory() as temp:
        rec = Path(temp) / "run.json"
        resolve.freeze(rec, stats)
        resolve.freeze(rec, stats)
        try:
            resolve.freeze(rec, {**stats, "triples": 2})
        except ValueError:
            return
        raise AssertionError("mismatched receipt was accepted")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled")
    cv.setNumThreads(2)
    validate_kernel()
    validate_motion()
    print(
        "VERIFIED grid centres, monotonicity, flat fields, rotation, flow, masks, and receipts"
    )
