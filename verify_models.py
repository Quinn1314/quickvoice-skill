#!/usr/bin/env python3
"""Verify the pinned official NeuTTS Mini 1 local files."""
import argparse
from pathlib import Path
import sys
from quickvoice import REVISION, verify_models

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("model_dir", type=Path)
p.add_argument("--encoder", action="store_true")
a = p.parse_args()
try:
    verify_models(a.model_dir, encoder=a.encoder)
except (OSError, ValueError) as exc:
    print(f"Model verification failed: {type(exc).__name__}", file=sys.stderr)
    raise SystemExit(1)
print(f"Model files verified against revision {REVISION}")

