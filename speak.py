#!/usr/bin/env python3
"""Read a short UTF-8 reply from stdin, write a verified WAV attachment."""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path
import sys
import time

from quickvoice import offline_engine, private_profile, read_text, safe_output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True, type=Path)
    voice = parser.add_mutually_exclusive_group()
    voice.add_argument("--speaker", default=None, help="Built-in speaker; default: mei")
    voice.add_argument("--voice-config", type=Path, help="Local private JSON with an authorized .mtv")
    parser.add_argument("--language", default="zh")
    parser.add_argument("--out-dir", type=Path, default=Path("out"))
    parser.add_argument("--metrics", action="store_true", help="Print timing only to stderr")
    args = parser.parse_args()

    try:
        text = read_text(sys.stdin.buffer)
        profile = private_profile(args.voice_config) if args.voice_config else None
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"Input/config rejected: {type(exc).__name__}", file=sys.stderr)
        return 2

    start = time.perf_counter()
    try:
        import numpy as np
        with contextlib.redirect_stdout(sys.stderr):
            engine = offline_engine(args.model_dir, args.language)
            speaker = args.speaker or "mei"
            if profile:
                speaker = "quickvoice_custom"
                engine.add_voice(speaker, str(profile[0]), profile[1], language=profile[2])
            request = time.perf_counter()
            first = None
            chunks = []
            for chunk in engine.infer_stream(text, speaker=speaker, language=args.language):
                chunk = np.asarray(chunk)
                if chunk.ndim != 1:
                    raise ValueError("Non-mono stream.")
                if chunk.size:
                    if first is None:
                        first = time.perf_counter() - request
                    chunks.append(chunk.copy())
            if not chunks:
                raise ValueError("No audio generated.")
            audio = np.concatenate(chunks)
            path = safe_output(args.out_dir, audio, engine.sample_rate)
        if args.metrics:
            print(json.dumps({
                "first_chunk_s": round(first, 4),
                "request_to_wav_s": round(time.perf_counter() - request, 4),
                "process_work_s": round(time.perf_counter() - start, 4),
                "audio_s": round(audio.size / engine.sample_rate, 4),
            }), file=sys.stderr)
        print(path)
        return 0
    except Exception as exc:
        # Never log the user's reply, private transcript or credentials.
        print(f"Speech synthesis failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

