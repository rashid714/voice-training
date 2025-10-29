#!/usr/bin/env python3
"""Create multiple mastered variants from an input audio file.

Produces three WAV outputs next to the input file with suffixes:
  _master_v1.wav  (gentle -18 LUFS)
  _master_v2.wav  (brighter, -14 LUFS)
  _master_v3.wav  (punchy, -16 LUFS with stronger drive)

This uses the helper functions from master_audio where possible.
"""
import os
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

try:
    from tools import master_audio as ma
except Exception:
    # when run from same directory
    import master_audio as ma


def make_variant(inp, out, target_db=-16.0, presence_gain=1.18, drive=1.02, cutoff=80.0):
    x, sr = ma.read_mono(inp)
    x = x - np.mean(x)
    x = ma.remove_subbass(x, sr, cutoff=cutoff)
    x = ma.boost_presence(x, sr, low=2000.0, high=8000.0, gain=presence_gain)
    x = ma.soft_clip(x, drive=drive)
    # normalize to LUFS approx via RMS target
    x = ma.normalize_to_target_dbfs(x, target_db=target_db)
    x = ma.soft_clip(x, drive=1.0)
    ma.write_wav(out, x, sr)


def main():
    if len(sys.argv) < 2:
        print('Usage: master_variants.py <input-audio>')
        sys.exit(2)
    inp = sys.argv[1]
    if not os.path.exists(inp):
        print('Input not found:', inp)
        sys.exit(3)
    base = os.path.splitext(inp)[0]
    out1 = base + '_master_v1.wav'
    out2 = base + '_master_v2.wav'
    out3 = base + '_master_v3.wav'
    print('Writing', out1)
    make_variant(inp, out1, target_db=-18.0, presence_gain=1.08, drive=1.0)
    print('Writing', out2)
    make_variant(inp, out2, target_db=-14.0, presence_gain=1.30, drive=1.05)
    print('Writing', out3)
    make_variant(inp, out3, target_db=-16.0, presence_gain=1.20, drive=1.12)
    print('Done variants for', inp)


if __name__ == '__main__':
    main()
