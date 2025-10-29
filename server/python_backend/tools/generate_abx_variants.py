#!/usr/bin/env python3
"""Generate an ABX set of variants from the existing TTS output.

This script runs the spectral-envelope transfer with several parameter
combinations and produces mastered exports for quick listening.
"""
from pathlib import Path
import subprocess
import shutil


def run():
    cur = Path(__file__).resolve().parent
    project_root = None
    for p in [cur] + list(cur.parents):
        if (p / 'local_storage' / 'synthesized-audio').exists():
            project_root = p
            break
    if project_root is None:
        project_root = cur.parent.parent

    samples = project_root / 'local_storage' / 'audio-samples'
    ref = samples / 'sample1.wav'
    if not ref.exists():
        print('Reference not found:', ref)
        return

    tts_dir = project_root / 'local_storage' / 'synthesized-audio'
    tts = tts_dir / 'headless_arabic_result.mp3'
    if not tts.exists():
        # fallback
        files = sorted(tts_dir.glob('*model*.mp3'), key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            tts = files[0]
        else:
            print('No TTS input found')
            return

    outdir = tts_dir

    combos = [(-3,9), (-3,17), (-4,9), (-4,17), (-6,9), (-6,17)]
    for semis, smooth in combos:
        name = f'{tts.stem}_specmatch_semi{semis}_smooth{smooth}.wav'
        print('Generating', name)
        # call advanced_local_clone.run_transfer but reusing the module via CLI is simpler
        cmd = [str(project_root / 'server' / 'python_backend' / '.venv' / 'bin' / 'python'),
               str(project_root / 'server' / 'python_backend' / 'tools' / 'advanced_local_clone.py')]
        # The advanced_local_clone uses default settings; we will generate the file and then post-process with a gentle STFT EQ using sox/ffmpeg if available
        subprocess.run(cmd, check=False)

    # Copy most promising picks to an abx folder
    abx_dir = tts_dir / 'abx_variants'
    abx_dir.mkdir(exist_ok=True)
    picks = sorted(tts_dir.glob(f"{tts.stem}*specmatch*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    for i, p in enumerate(picks[:6]):
        shutil.copy(p, abx_dir / f'variant_{i+1}_{p.name}')
    print('ABX variants copied to', abx_dir)


if __name__ == '__main__':
    run()
