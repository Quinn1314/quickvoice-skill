#!/usr/bin/env python3
"""Reproduce short-utterance CPU latency measurements using a stock voice."""
import argparse
import contextlib
import json
from pathlib import Path
import statistics
import sys
import time

from quickvoice import offline_engine

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir", required=True, type=Path)
    a = p.parse_args()
    import numpy as np
    start = time.perf_counter()
    with contextlib.redirect_stdout(sys.stderr):
        m = offline_engine(a.model_dir, "zh")
        load = time.perf_counter() - start
        rows = []
        for i in range(6):
            text = "你好呀，今天过得怎么样？"
            t = time.perf_counter()
            first = None
            chunks = []
            for x in m.infer_stream(text, speaker="mei", language="zh"):
                if len(x):
                    if first is None:
                        first = time.perf_counter() - t
                    chunks.append(np.asarray(x).copy())
            if not chunks:
                raise RuntimeError("No audio generated.")
            signal = np.concatenate(chunks)
            assert np.isfinite(signal).all() and np.any(signal)
            generation = time.perf_counter() - t
            duration = signal.size / m.sample_rate
            rows.append(dict(run=i+1, first_chunk_s=round(first, 4),
                             full_s=round(generation, 4), audio_s=round(duration, 4),
                             rtf=round(generation/duration, 4)))
    report = {"load_s": round(load, 4), "runs": rows,
              "warm_median_first_chunk_s": statistics.median(r["first_chunk_s"] for r in rows[1:]),
              "warm_median_rtf": statistics.median(r["rtf"] for r in rows[1:])}
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()

