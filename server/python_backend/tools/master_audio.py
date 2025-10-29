#!/usr/bin/env python3
"""Simple mastering script using numpy + soundfile.

This is a lightweight mastering pass: removes sub-bass, boosts presence band,
applies soft clipping and RMS-based loudness normalization to approximate -16 dBFS.

It avoids heavy deps (no ffmpeg required) and writes 16-bit WAV output.
"""
import sys
import os
import numpy as np
import soundfile as sf


def read_mono(path):
    data, sr = sf.read(path, dtype='float32')
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    return data, sr


def write_wav(path, data, sr):
    # Clip to [-1,1]
    data = np.clip(data, -1.0, 1.0)
    # Convert to 16-bit PCM
    sf.write(path, data, sr, subtype='PCM_16')


def remove_subbass(x, sr, cutoff=80.0):
    # simple moving-average lowpass for estimate and subtract to highpass
    # window size approx sr/cutoff
    N = max(3, int(sr / cutoff))
    # use cumulative sum for fast moving average
    c = np.cumsum(np.insert(x, 0, 0.0))
    mv = (c[N:] - c[:-N]) / float(N)
    # pad to original length
    pad_left = N // 2
    mv = np.pad(mv, (pad_left, max(0, len(x) - pad_left - len(mv))), mode='edge')
    hp = x - mv[:len(x)]
    return hp


def boost_presence(x, sr, low=2000.0, high=8000.0, gain=1.25):
    # FFT-based mild band boost on real input using rfft
    N = len(x)
    if N < 256:
        return x
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(N, d=1.0/sr)
    mask = (freqs >= low) & (freqs <= high)
    X[mask] *= gain
    y = np.fft.irfft(X, n=N)
    return y


def rms_db(x):
    rms = np.sqrt(np.mean(x**2) + 1e-12)
    return 20.0 * np.log10(rms + 1e-12)


def soft_clip(x, drive=1.0):
    # gentle tanh soft clip
    return np.tanh(x * drive)


def normalize_to_target_dbfs(x, target_db=-16.0):
    cur_db = rms_db(x)
    gain_db = target_db - cur_db
    gain = 10.0 ** (gain_db / 20.0)
    y = x * gain
    # prevent hard clipping
    peak = np.max(np.abs(y))
    if peak > 0.999:
        y = y / peak * 0.999
    return y


def master_file(in_path, out_path):
    x, sr = read_mono(in_path)
    # remove DC offset
    x = x - np.mean(x)
    # remove very low frequencies
    x = remove_subbass(x, sr, cutoff=80.0)
    # mild presence boost
    x = boost_presence(x, sr, low=2000.0, high=8000.0, gain=1.18)
    # soft clip a touch
    x = soft_clip(x, drive=1.02)
    # normalize to target loudness (approximate)
    x = normalize_to_target_dbfs(x, target_db=-16.0)
    # final limiter soft clip
    x = soft_clip(x, drive=1.0)
    write_wav(out_path, x, sr)


def main():
    if len(sys.argv) < 3:
        print("Usage: master_audio.py <input-wav> <output-wav>")
        sys.exit(2)
    inp = sys.argv[1]
    out = sys.argv[2]
    if not os.path.exists(inp):
        print('Input not found:', inp)
        sys.exit(3)
    try:
        master_file(inp, out)
        print('WROTE', out)
    except Exception as e:
        print('ERROR', e)
        sys.exit(1)


if __name__ == '__main__':
    main()
