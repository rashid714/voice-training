#!/usr/bin/env python3
"""Create quick pitch-shifted variants to approximate a male voice from a produced TTS output.

This is a fast, lossy transform (librosa.effects.pitch_shift) that lowers pitch by
several semitones. It's not true voice cloning (RVC) but often gives a more "male" timbre
for quick previewing.

Writes files under project's `local_storage/synthesized-audio/`.
"""
import sys
from pathlib import Path
import soundfile as sf
import librosa
import os

def main():
    # locate project root by searching upward for local_storage
    cur = Path(__file__).resolve().parent
    project_root = None
    for p in [cur] + list(cur.parents):
        if (p / 'local_storage' / 'synthesized-audio').exists():
            project_root = p
            break
    if project_root is None:
        print('Could not locate project root with local_storage; aborting')
        sys.exit(2)

    in_path = project_root / 'local_storage' / 'synthesized-audio' / 'headless_arabic_result.mp3'
    if not in_path.exists():
        print('Input file not found:', in_path)
        sys.exit(1)

    y, sr = librosa.load(str(in_path), sr=None, mono=True)
    # variants: (label, semitone shift)
    variants = [
        ('orig', 0),
        ('male_variant_v1', -3.0),
        ('male_variant_v2', -5.5),
    ]

    out_dir = project_root / 'local_storage' / 'synthesized-audio'
    out_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for name, steps in variants:
        if steps == 0:
            y_shift = y
        else:
            try:
                # Simple pitch-shift via resampling: change sample rate by factor then
                # resample back to original rate. This lowers pitch but does NOT
                # preserve formants perfectly (lossy) — acceptable for quick preview.
                factor = 2.0 ** (float(steps) / 12.0)
                # target intermediate sr (int)
                mid_sr = max(1000, int(round(sr * factor)))
                y_mid = librosa.resample(y, orig_sr=sr, target_sr=mid_sr)
                y_shift = librosa.resample(y_mid, orig_sr=mid_sr, target_sr=sr)
            except Exception as e:
                print('pitch/resample failed for', name, 'error:', e)
                continue
        out_path = out_dir / f'headless_arabic_{name}.wav'
        try:
            sf.write(str(out_path), y_shift, sr, subtype='PCM_16')
            written.append(str(out_path))
            print('WROTE', out_path)
        except Exception as e:
            print('Failed to write', out_path, e)

    if not written:
        print('No variants produced')
        sys.exit(1)
    print('Completed. Variants:', written)

if __name__ == '__main__':
    main()
