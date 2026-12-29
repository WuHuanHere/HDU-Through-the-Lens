"""A small CPU reference calculation for the official DINOv2 ViT-S/14 tensors, fixed input 224.

For evaluation only. Reads a single known non-executable F32 safetensors file.
Uses the public model configuration and the ViT layer equations. No training.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.special import ndtr, softmax

MODEL_SHA = "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1"


def tensors(path):
    """Load only the pinned FP32 model. Fail before opening any untrusted layout."""
    with Path(path).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL_SHA:
            raise ValueError("Unexpected DINOv2 weights")
        stream.seek(0)
        header_len = int.from_bytes(stream.read(8), "little")
        header = json.loads(stream.read(header_len))
    data = np.memmap(path, dtype="u1", mode="r", offset=header_len + 8)
    out = {}
    for name, field in header.items():
        if name == "__metadata__":
            continue
        assert field["dtype"] == "F32"
        a, b = field["data_offsets"]
        out[name] = data[a:b].view("<f4").reshape(field["shape"])
    assert len(out) == 223
    return out


def pixels(path):
    with Image.open(path) as image:
        w, h = image.size
        # Integer arithmetic keeps the shorter side exactly 256 even when
        # (256 / n) * n would round to a value slightly smaller than 256.
        size = (w * 256 // min(w, h), h * 256 // min(w, h))
        im = image.convert("RGB").resize(size, Image.Resampling.BICUBIC)
        x, y = (im.width - 224) // 2, (im.height - 224) // 2
        arr = np.array(im.crop((x, y, x + 224, y + 224)), dtype=np.float32) / 255
    return (arr - np.array([0.485, 0.456, 0.406], "f")) / np.array(
        [0.229, 0.224, 0.225], "f"
    )


def position_table(w):
    """Bicubic 37 to 16, half-pixel centres, edge padding, a=-.75."""
    v = w["embeddings.position_embeddings"][0]
    x = (np.arange(16) + 0.5) * 37 / 16 - 0.5
    i = np.floor(x).astype(int)[:, None] + np.arange(-1, 3)
    d = np.abs(x[:, None] - i)
    coef = np.where(
        d < 1, 1.25 * d**3 - 2.25 * d**2 + 1, -0.75 * (d - 1) * (d - 2) ** 2
    )
    weights = np.zeros((16, 37), "f")
    np.add.at(weights, (np.arange(16)[:, None], i.clip(0, 36)), coef)
    patch = np.einsum(
        "ai,bj,ijd->abd", weights, weights, v[1:].reshape(37, 37, -1), optimize=True
    )
    return np.vstack([v[0], patch.reshape(256, -1)])


def forward(rgb, w):
    p = "embeddings.patch_embeddings.projection"
    cols = rgb.reshape(16, 14, 16, 14, 3).transpose(0, 2, 4, 1, 3).reshape(256, -1)
    patch = cols @ w[p + ".weight"].reshape(384, -1).T + w[p + ".bias"]
    x = np.vstack([w["embeddings.cls_token"][0], patch]) + position_table(w)

    def norm(x, key):
        value = x - x.mean(axis=-1, keepdims=True)
        std = np.sqrt((value * value).mean(axis=-1, keepdims=True) + 1e-6)
        return (value / std) * w[key + ".weight"] + w[key + ".bias"]

    def dense(x, key):
        return x @ w[key + ".weight"].T + w[key + ".bias"]

    for layer in range(12):
        root = "encoder.layer." + str(layer) + "."
        h = norm(x, root + "norm1")
        q, k, v = [
            dense(h, root + "attention.attention." + key)
            .reshape(257, 6, 64)
            .transpose(1, 0, 2)
            for key in ("query", "key", "value")
        ]
        a = softmax((q @ k.transpose(0, 2, 1)) / 8, axis=-1)
        context = (a @ v).transpose(1, 0, 2).reshape(257, 384)
        x += (
            dense(context, root + "attention.output.dense")
            * w[root + "layer_scale1.lambda1"]
        )
        h = dense(norm(x, root + "norm2"), root + "mlp.fc1")
        x += dense(h * ndtr(h), root + "mlp.fc2") * w[root + "layer_scale2.lambda1"]
    return norm(x, "layernorm")
