"""Verified, offline NeuTTS Mini 1 utilities. No network server."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

REVISION = "0d00c58515ae2063ef41a9781a64005a0bab6ed0"
MODEL_HASHES = {
    "config.json": "ec547e9ac8d964987062919bbc89c9d5145ca7190f8dd7f517041ec6805ee574",
    "neutts-backbone-q8_0.gguf": "03385d49ed39ff33cb560cb996b4d687c2bd504d9f9cc4bc1e829ee6deb7c119",
    "neutts-decoder-q8_0.gguf": "3d08dd4dc9ba827b15aa14dc6e3f84bf5fee78d72f4e70ceb204090025bdc72d",
}
ENCODER_HASH = "716fae94ff76eabd4dca162e6b07f37f4c8b020478bf67ee84dc0b7f9a7a4f08"
MAX_CHARS = 100
MAX_BYTES = 4 * MAX_CHARS + 64
LANGUAGES = {"en", "zh", "es", "fr", "de"}
DEFAULT_VOICE = "mei"


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify_models(directory: Path, *, encoder: bool = False) -> Path:
    directory = directory.expanduser().resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Model directory must be a local directory.")
    hashes = dict(MODEL_HASHES)
    if encoder:
        hashes["neutts-voice-encoder-q8_0.gguf"] = ENCODER_HASH
    for name, expected in hashes.items():
        file = directory / name
        if not file.is_file() or sha256(file) != expected:
            raise ValueError(f"Missing or unverified model asset: {name}")
    return directory


def read_text(stream) -> str:
    data = stream.read(MAX_BYTES + 1)
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError("Input is too large; use a short UTF-8 reply.")
    text = data.decode("utf-8-sig").strip()
    if not 1 <= len(text) <= MAX_CHARS:
        raise ValueError(f"Input must be 1–{MAX_CHARS} characters.")
    if any(ord(c) < 32 and c not in "\n\t\r" for c in text):
        raise ValueError("Input contains unsupported control characters.")
    return text


def private_profile(config: Path):
    config = config.expanduser().resolve(strict=True)
    if not config.is_file() or config.stat().st_size > 8192:
        raise ValueError("Expected a small local voice configuration JSON.")
    with config.open(encoding="utf-8") as file:
        obj = json.load(file)
    if not isinstance(obj, dict) or set(obj) != {"profile", "transcript", "language"}:
        raise ValueError("Voice config requires profile, transcript, language.")
    if any(not isinstance(obj[k], str) or not obj[k].strip() for k in obj):
        raise ValueError("Voice configuration fields must be nonempty strings.")
    profile = (config.parent / obj["profile"]).resolve(strict=True)
    if profile.suffix.lower() != ".mtv" or not profile.is_file():
        raise ValueError("Voice profile must be an existing .mtv file.")
    if not 1 <= len(obj["transcript"]) <= 500:
        raise ValueError("Reference transcript must be 1–500 characters.")
    if not re.fullmatch(r"[a-z]{2}", obj["language"]):
        raise ValueError("Invalid language code.")
    return profile, obj["transcript"], obj["language"]


def offline_engine(model_dir: Path, language: str, *, encoder: bool = False):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    os.environ["NEUTTS_TELEMETRY"] = "0"
    os.environ["DO_NOT_TRACK"] = "1"
    model_dir = verify_models(model_dir, encoder=encoder)
    from neutts import NeuTTSMini
    return NeuTTSMini(
        backbone_repo=str(model_dir), language=language, seed=42,
        neural_engine="off", telemetry=False,
    )


def safe_output(directory: Path, audio, sample_rate: int) -> Path:
    import numpy as np
    import soundfile as sf
    if sample_rate != 24000 or audio.ndim != 1 or not audio.size:
        raise ValueError("Unexpected or empty audio.")
    if not np.isfinite(audio).all() or not np.any(audio):
        raise ValueError("Invalid or silent audio.")
    directory = directory.expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(prefix="voice-", suffix=".wav", dir=directory)
    os.close(fd)
    path = Path(filename)
    try:
        sf.write(path, audio, sample_rate, subtype="PCM_16")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path

