#!/usr/bin/env python3
"""Formant-preserving pitch shift using pyworld (WORLD vocoder).

Creates two pitch-shifted variants by scaling F0 while keeping spectral envelope
largely intact. Writes WAV files into local_storage/synthesized-audio/.
"""
from pathlib import Path
import numpy as np
import soundfile as sf

def run_shift(in_path: Path, out_path: Path, semitone_shift: float):
    import pyworld as pw
    import librosa

    y, sr = librosa.load(str(in_path), sr=None, mono=True)
    # WORLD expects float64
    y = y.astype('float64')

    # frame_period in ms
    frame_period = 5.0

    # estimate fundamental frequency (F0)
    _f0, t = pw.dio(y, sr, frame_period=frame_period)
    f0 = pw.stonemask(y, _f0, t, sr)

    # spectral envelope
    sp = pw.cheaptrick(y, f0, t, sr)
    # aperiodicity
    ap = pw.d4c(y, f0, t, sr)

    # scale F0 by semitone shift
    factor = 2.0 ** (semitone_shift / 12.0)
    f0_shift = f0 * factor
    # ensure no zeros where voiced
    # synthesize
    y_synth = pw.synthesize(f0_shift, sp, ap, sr, frame_period=frame_period)
    # normalize to original RMS
    rms_orig = np.sqrt(np.mean(y ** 2) + 1e-9)
    rms_new = np.sqrt(np.mean(y_synth ** 2) + 1e-9)
    if rms_new > 0:
        y_synth = y_synth * (rms_orig / rms_new)

    # write 16-bit WAV
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), y_synth.astype('float32'), sr, subtype='PCM_16')
    print('WROTE', out_path)


def main():
    cur = Path(__file__).resolve().parent
    project_root = None
    for p in [cur] + list(cur.parents):
        if (p / 'local_storage' / 'synthesized-audio').exists():
            project_root = p
            break
    if project_root is None:
        project_root = cur.parent.parent

    inp = project_root / 'local_storage' / 'synthesized-audio' / 'headless_arabic_result.mp3'
    if not inp.exists():
        print('Input not found:', inp)
        return

    out_dir = project_root / 'local_storage' / 'synthesized-audio'
    run_shift(inp, out_dir / 'headless_arabic_pyworld_male_minus4.wav', -4.0)
    run_shift(inp, out_dir / 'headless_arabic_pyworld_male_minus6.wav', -6.0)


if __name__ == '__main__':
    main()
