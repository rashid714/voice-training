#!/usr/bin/env python3
"""Use multiple reference audio samples to compute an average spectral envelope
and apply it to the existing TTS output using WORLD.

Input: a list of filenames (relative to local_storage/audio-samples) is used.
Output: spec-matched WAVs and enhanced recitation versions.
"""
from pathlib import Path
import numpy as np
import soundfile as sf


REF_FILES = [
    '010.mp3','019.mp3','023.mp3','029.mp3','032.mp3','049.mp3',
    '073.mp3','078.mp3','087.mp3','088.mp3','100.mp3','107.mp3'
]


def load_audio(path, sr=None):
    import librosa
    y, sr = librosa.load(str(path), sr=sr, mono=True)
    return y.astype('float64'), sr


def avg_log_sp(sp, voiced_mask):
    if voiced_mask.sum() == 0:
        return np.mean(np.log(np.maximum(sp, 1e-8)), axis=0)
    return np.mean(np.log(np.maximum(sp[voiced_mask], 1e-8)), axis=0)


def compute_reference_average(ref_paths, sr_target=None):
    import pyworld as pw
    import librosa
    acc = None
    count = 0
    for p in ref_paths:
        try:
            y, sr = load_audio(p, sr=None)
        except Exception as e:
            print('failed to load', p, e)
            continue
        if sr_target is None:
            sr_target = sr
        if sr != sr_target:
            y = librosa.resample(y, orig_sr=sr, target_sr=sr_target)
            sr = sr_target

        _f0, t = pw.dio(y, sr, frame_period=5.0)
        f0 = pw.stonemask(y, _f0, t, sr)
        sp = pw.cheaptrick(y, f0, t, sr)
        voiced = f0 > 1e-3
        logsp = avg_log_sp(sp, voiced)
        if acc is None:
            acc = logsp
        else:
            acc = acc + logsp
        count += 1

    if acc is None or count == 0:
        return None, sr_target
    mean_log = acc / count
    return mean_log, sr_target


def apply_mean_envelope(mean_log, tts_path, out_path):
    import pyworld as pw
    import librosa
    y, sr = load_audio(tts_path, sr=None)
    y = y.astype('float64')
    frame_period = 5.0
    _f0, t = pw.dio(y, sr, frame_period=frame_period)
    f0 = pw.stonemask(y, _f0, t, sr)
    sp = pw.cheaptrick(y, f0, t, sr)
    ap = pw.d4c(y, f0, t, sr)

    # compute tts avg logsp
    voiced = f0 > 1e-3
    logsp_tts = avg_log_sp(sp, voiced)

    # compute gain (interpolate mean_log if shapes differ)
    if mean_log.shape[0] != logsp_tts.shape[0]:
        # resample mean_log to have same length as logsp_tts
        import numpy as _np
        x_old = _np.linspace(0.0, 1.0, mean_log.shape[0])
        x_new = _np.linspace(0.0, 1.0, logsp_tts.shape[0])
        mean_log_interp = _np.interp(x_new, x_old, mean_log)
        log_gain = mean_log_interp - logsp_tts
    else:
        log_gain = mean_log - logsp_tts
    # smooth
    from scipy.signal import convolve
    kernel = np.ones(15) / 15.0
    log_gain_s = convolve(log_gain, kernel, mode='same')

    sp_matched = sp * np.exp(log_gain_s[np.newaxis, :])

    y_syn = pw.synthesize(f0, sp_matched, ap, sr, frame_period=frame_period)
    # normalize to original RMS
    rms_orig = np.sqrt(np.mean(y ** 2) + 1e-9)
    rms_new = np.sqrt(np.mean(y_syn ** 2) + 1e-9)
    if rms_new > 0:
        y_syn = y_syn * (rms_orig / rms_new)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), y_syn.astype('float32'), sr, subtype='PCM_16')
    print('WROTE', out_path)
    return out_path


def main():
    import os
    cur = Path(__file__).resolve().parent
    # allow explicit override for project root via env var (helps running from other cwd)
    env_pr = os.environ.get('PROJECT_ROOT')
    if env_pr:
        project_root = Path(env_pr)
    else:
        project_root = None
    # try locating project root by walking up from this script
    for p in [cur] + list(cur.parents):
        # prefer a local_storage that contains audio-samples (user-provided refs)
        if (p / 'local_storage' / 'audio-samples').exists():
            project_root = p
            break
        if (p / 'local_storage' / 'synthesized-audio').exists() and project_root is None:
            project_root = p
    # fallback: use current working directory if it contains local_storage
    if project_root is None:
        cwd = Path.cwd()
        if (cwd / 'local_storage' / 'synthesized-audio').exists():
            project_root = cwd
    if project_root is None:
        # last resort: try parent of server/python_backend
        project_root = cur.parent.parent

    samples_dir = project_root / 'local_storage' / 'audio-samples'
    ref_paths = [samples_dir / f for f in REF_FILES]
    ref_paths = [p for p in ref_paths if p.exists()]
    if not ref_paths:
        print('No reference files found in', samples_dir)
        return

    mean_log, sr = compute_reference_average(ref_paths, sr_target=None)
    if mean_log is None:
        print('Could not compute mean envelope')
        return

    tts_path = project_root / 'local_storage' / 'synthesized-audio' / 'headless_arabic_result.mp3'
    if not tts_path.exists():
        # fallback pick latest model mp3
        files = sorted((project_root / 'local_storage' / 'synthesized-audio').glob('*model*.mp3'), key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            tts_path = files[0]
        else:
            print('No TTS file found')
            return

    out = apply_mean_envelope(mean_log, tts_path, project_root / 'local_storage' / 'synthesized-audio' / f'{tts_path.stem}_multiref_specmatch.wav')

    # run existing enhancement on the produced file
    enh = cur / 'enhance_recitation.py'
    if enh.exists():
        import subprocess
        subprocess.run([str(project_root / 'server' / 'python_backend' / '.venv' / 'bin' / 'python'), str(enh)], check=False)


if __name__ == '__main__':
    main()
