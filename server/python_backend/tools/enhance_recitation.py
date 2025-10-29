#!/usr/bin/env python3
"""Enhance recitation-style voice: prosody shaping + WORLD resynthesis + reverb + normalize

This script:
- loads an input WAV/MP3 (defaults to the specmatched output)
- extracts f0/sp/ap via pyworld
- applies phrase-level pitch arcs and elongates phrase endings
- resynthesizes with WORLD to preserve formants
- applies a simple exponential-decay convolution reverb
- performs RMS normalization and writes output files

It outputs one enhanced file per input and a mastered MP3.
"""
from pathlib import Path
import numpy as np
import soundfile as sf


def make_ir(sr, length_s=1.2, decay=3.0):
    # create a mono exponential-decay impulse response
    t = np.linspace(0, length_s, int(sr * length_s), endpoint=False)
    ir = np.exp(-decay * t)
    # add small early reflections
    ir[ int(0.01*sr) : int(0.012*sr) ] += 0.6
    ir = ir / np.max(np.abs(ir) + 1e-9)
    return ir.astype('float32')


def convolve_reverb(y, sr, ir):
    import scipy.signal
    y_conv = scipy.signal.fftconvolve(y, ir, mode='full')
    y_conv = y_conv[:len(y)]
    # mix dry/wet
    wet = 0.18
    out = (1-wet) * y + wet * y_conv
    return out


def apply_prosody_and_resynth(in_path: Path, out_path: Path, semitone_shift=0.0, phrase_len_sec=6.0):
    import pyworld as pw
    import librosa

    y, sr = librosa.load(str(in_path), sr=None, mono=True)
    y = y.astype('float64')
    frame_period = 5.0

    _f0, t = pw.dio(y, sr, frame_period=frame_period)
    f0 = pw.stonemask(y, _f0, t, sr)
    sp = pw.cheaptrick(y, f0, t, sr)
    ap = pw.d4c(y, f0, t, sr)

    # Create phrase-level pitch arcs: divide into windows of phrase_len_sec
    frames_per_sec = 1000.0 / frame_period
    phrase_frames = int(phrase_len_sec * frames_per_sec)
    f0_mod = f0.copy()
    for start in range(0, len(f0), phrase_frames):
        end = min(start + phrase_frames, len(f0))
        seg = f0[start:end]
        voiced = seg > 1e-3
        if voiced.sum() == 0:
            continue
        # apply a gentle arc: +1.5 semitone rise then -1.5 semitone
        arc = np.linspace(0, 1, end-start)
        # create a smooth rise+fall
        arc = np.sin(np.pi * arc)
        semitone_arc = 1.2 * arc  # max semitone change
        factor = 2.0 ** (semitone_arc / 12.0)
        f0_mod[start:end] = seg * factor

    # elongate last 0.5s of each phrase by time-stretching f0 frames
    # We'll slow down voiced frames near phrase end by resampling the f0 array
    # Simple approach: stretch last 0.5s by 1.15x
    stretch_sec = 0.5
    stretch_frames = int(stretch_sec * frames_per_sec)
    for start in range(0, len(f0), phrase_frames):
        end = min(start + phrase_frames, len(f0))
        if end - stretch_frames < start:
            continue
        tail_start = end - stretch_frames
        tail = f0_mod[tail_start:end]
        # insert a stretched tail by linear interpolation with more samples
        new_len = int(len(tail) * 1.15)
        if len(tail) < 3:
            continue
        xs = np.linspace(0, 1, len(tail))
        xsn = np.linspace(0, 1, new_len)
        tail_stretched = np.interp(xsn, xs, tail)
        f0_mod = np.concatenate([f0_mod[:tail_start], tail_stretched, f0_mod[end:]])
        # adjust sp & ap to match new length by simple repeat/trim
        sp = np.vstack([sp[:tail_start], np.repeat(sp[tail_start:end], int(np.ceil(new_len/len(tail))), axis=0)[:new_len], sp[end:]])
        ap = np.vstack([ap[:tail_start], np.repeat(ap[tail_start:end], int(np.ceil(new_len/len(tail))), axis=0)[:new_len], ap[end:]])

    # apply global semitone shift if requested
    if semitone_shift != 0.0:
        factor = 2.0 ** (semitone_shift / 12.0)
        f0_mod = f0_mod * factor

    # Synthesize
    y_syn = pw.synthesize(f0_mod, sp, ap, sr, frame_period=frame_period)

    # gentle de-essing: reduce energy above 6kHz by a small factor
    import librosa
    S = librosa.stft(y_syn, n_fft=2048, hop_length=512)
    mags = np.abs(S)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    mask = freqs > 6000
    if mask.any():
        mags[mask, :] *= 0.82
    S_new = mags * np.exp(1j * np.angle(S))
    y_syn2 = librosa.istft(S_new, hop_length=512)

    # apply reverb
    ir = make_ir(sr, length_s=1.2, decay=3.2)
    y_rev = convolve_reverb(y_syn2, sr, ir)

    # normalize to -18 LUFS approximate via RMS target
    rms_target = 0.1
    cur_rms = np.sqrt(np.mean(y_rev**2) + 1e-9)
    y_out = y_rev * (rms_target / (cur_rms + 1e-9))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), y_out.astype('float32'), sr, subtype='PCM_16')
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

    tts_dir = project_root / 'local_storage' / 'synthesized-audio'
    candidates = [
        tts_dir / 'headless_arabic_result_specmatch.wav',
        tts_dir / 'headless_arabic_pyworld_male_minus4.wav',
        tts_dir / 'headless_arabic_pyworld_male_minus6.wav',
        tts_dir / 'headless_arabic_dsp_male_eq_comp.wav',
    ]
    for c in candidates:
        if c.exists():
            out = c.with_name(c.stem + '_recite_enhanced.wav')
            print('Enhancing', c.name)
            try:
                apply_prosody_and_resynth(c, out, semitone_shift=0.0, phrase_len_sec=6.0)
            except Exception as e:
                print('failed enhancing', c, e)


if __name__ == '__main__':
    main()
