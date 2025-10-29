#!/usr/bin/env python3
"""Concatenate multiple reference MP3s into a single reference and run cloning pipeline.

Usage: the script looks for the filenames hard-coded below in `local_storage/audio-samples`.
It concatenates them, writes `ensemble_ref.wav`, then calls the pyworld/spec-match transfer
and enhancement scripts to synthesize improved recitation outputs.
"""
from pathlib import Path
import soundfile as sf
import numpy as np
import librosa
import shutil


REF_FILES = ['010.mp3','019.mp3','023.mp3','029.mp3','032.mp3','049.mp3','073.mp3','078.mp3','087.mp3','088.mp3','100.mp3','107.mp3']


def concat_refs(root: Path, out_path: Path):
    arr = []
    sr_target = None
    for name in REF_FILES:
        p = root / name
        if not p.exists():
            print('Missing ref, skipping:', p)
            continue
        y, sr = librosa.load(str(p), sr=16000, mono=True)
        if sr_target is None:
            sr_target = sr
        arr.append(y)
    if not arr:
        raise RuntimeError('No reference files found')
    y_all = np.concatenate(arr)
    # simple normalization
    y_all = y_all / (np.max(np.abs(y_all)) + 1e-9) * 0.98
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), y_all.astype('float32'), sr_target)
    print('WROTE ensemble ref', out_path)
    return out_path


def run():
    project_root = Path(__file__).resolve().parents[2]
    samples = project_root / 'local_storage' / 'audio-samples'
    ensemble = samples / 'ensemble_ref.wav'
    concat_refs(samples, ensemble)

    # choose the TTS source (Surah text result or latest model output)
    tts_dir = project_root / 'local_storage' / 'synthesized-audio'
    tts = tts_dir / 'headless_arabic_result.mp3'
    if not tts.exists():
        files = sorted(tts_dir.glob('*model*.mp3'), key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            tts = files[0]
        else:
            raise RuntimeError('No TTS output found')

    # call existing advanced_local_clone.run_transfer using absolute import
    import sys
    sys.path.insert(0, str(project_root / 'server' / 'python_backend'))
    from tools.advanced_local_clone import run_transfer

    outdir = tts_dir
    print('Running transfer using ensemble ref and tts', tts.name)
    run_transfer(ensemble, tts, outdir)

    # run enhancement pass
    enh = project_root / 'server' / 'python_backend' / 'tools' / 'enhance_recitation.py'
    if enh.exists():
        print('Running enhancement pass')
        _ = shutil.which('python') or 'python'
        import subprocess
        subprocess.run([str(project_root / 'server' / 'python_backend' / '.venv' / 'bin' / 'python'), str(enh)], check=False)


if __name__ == '__main__':
    run()
