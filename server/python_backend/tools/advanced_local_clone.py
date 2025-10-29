#!/usr/bin/env python3
"""Advanced local 'clone' improvements using pyworld + spectral-envelope transfer.

This script:
- Loads a reference voice sample (the user's provided sample) and the TTS output.
- Uses WORLD to extract f0, spectral envelope (sp) and aperiodicity (ap).
- Computes an average log-spectral-envelope difference between ref and tts on voiced frames
  and applies a smoothed frequency-dependent gain to the TTS spectral envelope.
- Optionally applies a pitch shift (via semitone) before or after envelope transfer.
- Writes improved WAVs to local_storage/synthesized-audio/ with descriptive names.

Notes:
- This is a lightweight, local-only approach. It nudges timbre toward the reference but
  won't reach RVC-level cloning fidelity. It often produces perceptually closer timbres
  than naive resampling.
"""
from pathlib import Path
import numpy as np
import soundfile as sf


def smooth_gain(g, win_len=9):
    # simple 1D smoothing (reflect padding)
    import scipy.signal
    if win_len <= 1:
        return g
    kernel = np.ones(win_len) / win_len
    return scipy.signal.convolve(g, kernel, mode='same')


def load_audio(path, sr=None):
    import librosa
    y, sr = librosa.load(str(path), sr=sr, mono=True)
    return y.astype('float64'), sr


def avg_log_sp(sp, voiced_mask):
    # sp: (T, dim) spectral envelope (WORLD cheaptrick output)
    # voiced_mask: boolean array length T
    if voiced_mask.sum() == 0:
        return np.mean(np.log(np.maximum(sp, 1e-8)), axis=0)
    return np.mean(np.log(np.maximum(sp[voiced_mask], 1e-8)), axis=0)


def run_transfer(ref_path: Path, tts_path: Path, out_dir: Path, semitone_shifts=( -4.0, -6.0 )):
    import pyworld as pw
    import librosa
    import numpy as np

    print('Loading ref:', ref_path)
    y_ref, sr_ref = load_audio(ref_path, sr=None)
    print('Loading tts:', tts_path)
    y_tts, sr_tts = load_audio(tts_path, sr=None)

    # resample ref to tts sr if needed
    if sr_ref != sr_tts:
        import librosa
        y_ref = librosa.resample(y_ref, orig_sr=sr_ref, target_sr=sr_tts)
        sr_ref = sr_tts

    sr = sr_tts
    frame_period = 5.0

    # WORLD decompose
    _f0_ref, t_ref = pw.dio(y_ref, sr, frame_period=frame_period)
    f0_ref = pw.stonemask(y_ref, _f0_ref, t_ref, sr)
    sp_ref = pw.cheaptrick(y_ref, f0_ref, t_ref, sr)
    ap_ref = pw.d4c(y_ref, f0_ref, t_ref, sr)

    _f0_tts, t_tts = pw.dio(y_tts, sr, frame_period=frame_period)
    f0_tts = pw.stonemask(y_tts, _f0_tts, t_tts, sr)
    sp_tts = pw.cheaptrick(y_tts, f0_tts, t_tts, sr)
    ap_tts = pw.d4c(y_tts, f0_tts, t_tts, sr)

    # voiced frames mask
    voiced_ref = f0_ref > 1e-3
    voiced_tts = f0_tts > 1e-3

    # average log spectral envelope per-frame across voiced frames
    logsp_ref = avg_log_sp(sp_ref, voiced_ref)
    logsp_tts = avg_log_sp(sp_tts, voiced_tts)

    # frequency-domain gain (in log domain)
    log_gain = logsp_ref - logsp_tts

    # smooth gain to avoid harsh spectral resonances
    log_gain_s = smooth_gain(log_gain, win_len=17)

    # apply to tts spectral envelope
    sp_tts_matched = sp_tts * np.exp(log_gain_s[np.newaxis, :])

    out_dir.mkdir(parents=True, exist_ok=True)

    # Synthesize original TTS with matched envelope (no pitch shift)
    out0 = out_dir / f'{tts_path.stem}_specmatch.wav'
    y0 = pw.synthesize(f0_tts, sp_tts_matched, ap_tts, sr, frame_period=frame_period)
    # normalize
    y0 = y0 * (np.sqrt(np.mean(y_tts**2)+1e-9) / np.sqrt(np.mean(y0**2)+1e-9))
    sf.write(str(out0), y0.astype('float32'), sr, subtype='PCM_16')
    print('WROTE', out0)

    # Also produce semitone shifted variants using pyworld synth on the matched envelope
    for semis in semitone_shifts:
        factor = 2.0 ** (semis / 12.0)
        f0_shift = f0_tts * factor
        outp = out_dir / f'{tts_path.stem}_specmatch_semi{int(semis)}.wav'
        y_s = pw.synthesize(f0_shift, sp_tts_matched, ap_tts, sr, frame_period=frame_period)
        y_s = y_s * (np.sqrt(np.mean(y_tts**2)+1e-9) / np.sqrt(np.mean(y_s**2)+1e-9))
        sf.write(str(outp), y_s.astype('float32'), sr, subtype='PCM_16')
        print('WROTE', outp)

    # Additionally, do a post-STFT gentle spectral shaping to bring waveform closer to ref
    try:
        import librosa
        import scipy
        # compute mel-spectrogram means on magnitude
        import numpy as np
        S_ref = np.abs(librosa.stft(y_ref, n_fft=2048, hop_length=512))
        S_tts = np.abs(librosa.stft(y_tts, n_fft=2048, hop_length=512))
        mean_ref = np.mean(S_ref, axis=1) + 1e-8
        mean_tts = np.mean(S_tts, axis=1) + 1e-8
        gain = mean_ref / mean_tts
        gain = smooth_gain(gain, win_len=9)

        # apply to TTS waveform STFT magnitudes
        T = librosa.stft(y_tts, n_fft=2048, hop_length=512)
        magn = np.abs(T) * gain[:, np.newaxis]
        ph = np.angle(T)
        T_mod = magn * np.exp(1j * ph)
        y_mod = librosa.istft(T_mod, hop_length=512)
        out_st = out_dir / f'{tts_path.stem}_specmatch_stft.wav'
        y_mod = y_mod * (np.sqrt(np.mean(y_tts**2)+1e-9) / np.sqrt(np.mean(y_mod**2)+1e-9))
        sf.write(str(out_st), y_mod.astype('float32'), sr, subtype='PCM_16')
        print('WROTE', out_st)
    except Exception as e:
        print('STFT post-shaping failed:', e)


def main():
    cur = Path(__file__).resolve().parent
    project_root = None
    for p in [cur] + list(cur.parents):
        if (p / 'local_storage' / 'synthesized-audio').exists():
            project_root = p
            break
    if project_root is None:
        project_root = cur.parent.parent

    # Attempt to find the user's reference sample - prefer sample1.wav, else first file in audio-samples
    samples_dir = project_root / 'local_storage' / 'audio-samples'
    ref = samples_dir / 'sample1.wav'
    if not ref.exists():
        cand = None
        if samples_dir.exists():
            for f in samples_dir.iterdir():
                if f.suffix.lower() in ('.wav', '.mp3'):
                    cand = f
                    break
        if cand is None:
            print('Reference sample not found in', samples_dir)
            return
        ref = cand

    # TTS source (the earlier produced file)
    tts_dir = project_root / 'local_storage' / 'synthesized-audio'
    tts_in = tts_dir / 'headless_arabic_result.mp3'
    if not tts_in.exists():
        # fallback to most recent model output
        files = sorted(tts_dir.glob('*model*.mp3'), key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            tts_in = files[0]
        else:
            print('No TTS input found in', tts_dir)
            return

    run_transfer(ref, tts_in, tts_dir)


if __name__ == '__main__':
    main()
