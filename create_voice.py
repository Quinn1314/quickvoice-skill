#!/usr/bin/env python3
"""Encode one authorized local speech sample to a private .mtv profile."""
from __future__ import annotations
import argparse
import contextlib
import json
from pathlib import Path
import sys

from quickvoice import offline_engine


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir", required=True, type=Path)
    p.add_argument("--audio", required=True, type=Path, help="Clean single-speaker WAV")
    p.add_argument("--transcript-file", required=True, type=Path, help="Exact UTF-8 transcript")
    p.add_argument("--private-dir", type=Path, default=Path("private"))
    p.add_argument("--language", default="zh")
    p.add_argument("--i-have-consent", action="store_true")
    a = p.parse_args()
    if not a.i_have_consent:
        print("Only encode voices you have the right and consent to use.", file=sys.stderr)
        return 2
    directory = a.private_dir.expanduser().resolve()
    profile = directory / "voice.mtv"
    config = directory / "voice.json"
    try:
        import soundfile as sf
        if a.audio.suffix.lower() != ".wav" or a.transcript_file.stat().st_size > 8192:
            raise ValueError("Expected WAV and small transcript.")
        info = sf.info(a.audio)
        if not 5 <= info.duration <= 20 or info.channels != 1:
            raise ValueError("Use 5–8 seconds ideally, 20 max, of mono speech.")
        transcript = a.transcript_file.read_text(encoding="utf-8-sig").strip()
        if not 1 <= len(transcript) <= 500:
            raise ValueError("Incorrect transcript length.")
        directory.mkdir(parents=True, exist_ok=True)
        if profile.exists() or config.exists():
            raise FileExistsError("Choose a fresh private directory.")
        with contextlib.redirect_stdout(sys.stderr):
            m = offline_engine(a.model_dir, a.language, encoder=True)
            m.add_voice("quickvoice_custom", str(a.audio.resolve()), transcript,
                        language=a.language, save_as=profile)
        with config.open("x", encoding="utf-8") as f:
            json.dump({"profile": profile.name, "transcript": transcript, "language": a.language},
                      f, ensure_ascii=False, indent=2)
        print(config)
        return 0
    except Exception as exc:
        print(f"Voice encoding failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

