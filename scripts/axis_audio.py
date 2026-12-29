"""Read-only audio inputs of the three existing timelines inside xiasha76."""

import hashlib
import wave
from pathlib import Path

from score_sky import check

MASTERS = {
    "through-01": (
        32,
        "4ccce0703b45744e67e1d9c96113632f96a6ac9a9a19dbd110d3265ea0926cd3",
    ),
    "through-02": (
        64,
        "7938781cb7a88d7e5f6c5a3c1c18d778380592e29ce4afcd0e68bc68e805b1f2",
    ),
    "through-sky": (
        96,
        "2478dd4b91998f9bf166baed89a08ecdd6935012aa837c57e5e7531e92c098c2",
    ),
}


def verify(root):
    """Fail on missing or changed material instead of rebuilding old mixes."""
    for folder, (seconds, sha) in MASTERS.items():
        path = root / folder / "master.wav"
        if path.resolve() != root.resolve() / folder / "master.wav":
            raise ValueError(path)
        with path.open("rb") as fp:
            if hashlib.file_digest(fp, "sha256").hexdigest() != sha:
                raise ValueError(
                    f"Restore the original mix from the 76 working archive: {path}"
                )
        with wave.open(str(path), "rb") as fp:
            if (fp.getnchannels(), fp.getframerate(), fp.getnframes()) != (
                2,
                48000,
                seconds * 48000,
            ):
                raise ValueError(path)
    check(root / "through-sky")
    print("VERIFIED 3 existing stereo timelines", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled")
    verify(Path("audio"))
