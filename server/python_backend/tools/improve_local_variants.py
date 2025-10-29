#!/usr/bin/env python3
"""Improve local TTS output with DSP: EQ, de-essing, compression, normalization.

Produces two variants optimized to sound more male and clearer. This is a DSP-only
approach (no model changes) to improve perceived similarity when cloning isn't
available.
"""
from pathlib import Path
import numpy as np
import soundfile as sf
import librosa
import os


def pitch_shift_resample(y, sr, n_steps):
    factor = 2.0 ** (float(n_steps) / 12.0)
    mid_sr = max(1000, int(round(sr * factor)))
    y_mid = librosa.resample(y, orig_sr=sr, target_sr=mid_sr)
    y_shift = librosa.resample(y_mid, orig_sr=mid_sr, target_sr=sr)
    return y_shift


def eq_via_stft(y, sr, gains_db_fn):
    # compute STFT
    S = librosa.stft(y, n_fft=2048, hop_length=512)
    mags, phase = np.abs(S), np.angle(S)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    gains = np.array([10 ** (gains_db_fn(f) / 20.0) for f in freqs])[:, None]
    S2 = mags * gains * np.exp(1j * phase)
    y2 = librosa.istft(S2, hop_length=512)
    return y2


def de_ess_spectral(y, sr, thresh_db=-20.0, band=(4000, 8000), reduce_db=6.0):
    S = librosa.stft(y, n_fft=2048, hop_length=256)
    mags = np.abs(S)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    band_idx = np.where((freqs >= band[0]) & (freqs <= band[1]))[0]
    # compute energy in band vs total
    band_energy = mags[band_idx, :].sum(axis=0) + 1e-9
    total_energy = mags.sum(axis=0) + 1e-9
    ratio = 10 * np.log10(band_energy / total_energy + 1e-12)
    mask = ratio > thresh_db
    # attenuation factor
    att = 10 ** (-reduce_db / 20.0)
    for i, m in enumerate(mask):
        if m:
            mags[band_idx, i] *= att
    S2 = mags * np.exp(1j * np.angle(S))
    y2 = librosa.istft(S2, hop_length=256)
    return y2


def simple_compress(y, sr, threshold_db=-18.0, ratio=3.0, attack_ms=10, release_ms=100):
    # frame-based RMS compressor
    hop = 256
    frame_len = 1024
    eps = 1e-9
    rms = np.sqrt(librosa.feature.rms(y, frame_length=frame_len, hop_length=hop)[0] ** 2 + eps)
    db = 20 * np.log10(rms + eps)
    gain_db = np.zeros_like(db)
    for i, val in enumerate(db):
        if val > threshold_db:
            gain_db[i] = (threshold_db - val) * (1 - 1.0 / ratio)
    # smooth gain (release/attack)
    from scipy.signal import lfilter
    # simple smoothing filter
    alpha = np.exp(-1.0 / (0.001 * sr / hop))
    smooth = lfilter([1 - alpha], [1, -alpha], gain_db)
    # apply per-frame gain to signal
    y_out = np.zeros_like(y)
    frames = librosa.util.frame(y, frame_length=frame_len, hop_length=hop).T
    for i, g in enumerate(smooth):
        start = i * hop
        frm = frames[i]
        factor = 10 ** (g / 20.0)
        y_out[start:start + frame_len] += frm * factor
    # overlap-add normalization
    # simple window compensation
    window = np.hanning(frame_len)
    wsum = np.zeros(len(y))
    for i in range(len(frames)):
        start = i * hop
        wsum[start:start + frame_len] += window
    # avoid division by zero
    wsum[wsum == 0] = 1.0
    y_out = y_out / wsum
    return y_out


def normalize_rms(y, target_db=-20.0):
    rms = np.sqrt(np.mean(y ** 2) + 1e-9)
    db = 20 * np.log10(rms + 1e-9)
    gain_db = target_db - db
    factor = 10 ** (gain_db / 20.0)
    return y * factor


def main():
    cur = Path(__file__).resolve().parent
    project_root = None
    for p in [cur] + list(cur.parents):
        if (p / 'local_storage' / 'synthesized-audio').exists():
            project_root = p
            break
    if project_root is None:
        print('project root not found')
        return

    inp = project_root / 'local_storage' / 'synthesized-audio' / 'headless_arabic_result.mp3'
    if not inp.exists():
        print('input not found:', inp)
        return

    y, sr = librosa.load(str(inp), sr=None, mono=True)

    # Variant A: pitch down -4 semitones, EQ boost low-mid, cut high, de-ess, normalize
    vA = pitch_shift_resample(y, sr, -4.0)

    def gains_fn_a(f):
        # simple curve: boost 120-400 Hz by +3dB, slight cut 4-8k by -4dB, gentle rolloff above 10k
        g = 0.0
        if 120 <= f <= 400:
            g += 3.0
        if 4000 <= f <= 8000:
            g -= 4.0
        if f > 10000:
            g -= 6.0 * ((f - 10000) / 10000.0)
        return g

    vA = eq_via_stft(vA, sr, gains_fn_a)
    vA = de_ess_spectral(vA, sr, thresh_db=-22.0, band=(4000, 8000), reduce_db=5.0)
    vA = normalize_rms(vA, target_db=-18.0)

    # Variant B: same as A but with light compression
    vB = pitch_shift_resample(y, sr, -4.0)
    vB = eq_via_stft(vB, sr, gains_fn_a)
    try:
        vB = simple_compress(vB, sr, threshold_db=-20.0, ratio=2.5)
    except Exception:
        # if scipy isn't available, skip compression
        pass
    vB = de_ess_spectral(vB, sr, thresh_db=-24.0, band=(3500, 7000), reduce_db=4.0)
    vB = normalize_rms(vB, target_db=-17.0)

    out_dir = project_root / 'local_storage' / 'synthesized-audio'
    out_dir.mkdir(parents=True, exist_ok=True)
    outA = out_dir / 'headless_arabic_dsp_male_eq.wav'
    outB = out_dir / 'headless_arabic_dsp_male_eq_comp.wav'
    sf.write(str(outA), vA, sr, subtype='PCM_16')
    sf.write(str(outB), vB, sr, subtype='PCM_16')
    print('WROTE', outA)
    print('WROTE', outB)


if __name__ == '__main__':
    main()
