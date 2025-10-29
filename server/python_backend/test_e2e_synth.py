#!/usr/bin/env python3
"""
End-to-end smoke test for the local VoiceClone backend.

Usage:
  python test_e2e_synth.py --backend http://localhost:3001 --text "Hello world" [--with-ref]

This script will:
 - create a temporary voice profile
 - optionally create a short reference WAV file
 - call /api/synthesize-model with the profile and reference
 - poll /api/synthesis_projects until completion and download the resulting audio

This is intended as a fast local smoke-test; it does not require heavy ML models because the
backend has a gTTS fallback and a placeholder generator.
"""
import argparse
import requests
import time
import os
import tempfile
import wave
import struct


def make_test_ref(path: str, duration: float = 1.0, framerate: int = 22050):
    nframes = int(duration * framerate)
    nchannels = 1
    sampwidth = 2
    with wave.open(path, 'w') as wf:
        wf.setnchannels(nchannels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(framerate)
        for i in range(nframes):
            # simple low-amplitude tone-ish sample
            val = int(0.01 * 32767 * (1 if (i % 100) < 50 else -1))
            wf.writeframes(struct.pack('<h', val))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--backend', default='http://localhost:3001')
    p.add_argument('--text', default='Hello from smoke test')
    p.add_argument('--with-ref', action='store_true')
    p.add_argument('--timeout', type=int, default=60)
    args = p.parse_args()

    base = args.backend.rstrip('/')

    # 1) create profile
    resp = requests.post(f'{base}/api/voice_profiles', data={'name': 'smoke-test-profile', 'description': 'auto'})
    resp.raise_for_status()
    profile = resp.json()
    vid = profile.get('id')
    print('Created profile', vid)

    ref_path = None
    files = {}
    if args.with_ref:
        fd, ref_path = tempfile.mkstemp(suffix='.wav')
        os.close(fd)
        make_test_ref(ref_path)
        files['reference_file'] = open(ref_path, 'rb')
        print('Created test reference at', ref_path)

    # 2) call synthesize-model
    data = {'voice_profile_id': vid, 'title': 'smoke', 'input_text': args.text, 'use_rag': 'false'}
    resp = requests.post(f'{base}/api/synthesize-model', data=data, files=files if files else None)
    if files:
        files['reference_file'].close()
    resp.raise_for_status()
    project = resp.json()
    pid = project.get('id')
    print('Started project', pid)

    # 3) poll for completion
    deadline = time.time() + args.timeout
    final = None
    while time.time() < deadline:
        time.sleep(1.0)
        resp = requests.get(f'{base}/api/synthesis_projects')
        resp.raise_for_status()
        projects = resp.json()
        p = next((x for x in projects if x.get('id') == pid), None)
        if not p:
            continue
        status = p.get('status')
        print('Status:', status)
        if status == 'completed':
            final = p.get('output_url')
            break
        if status == 'failed':
            raise RuntimeError('Synthesis failed')

    if not final:
        raise RuntimeError('Timed out waiting for synthesis')

    print('Completed — downloading', final)
    # download
    url = base + final
    r = requests.get(url)
    r.raise_for_status()
    out_path = os.path.join(os.getcwd(), os.path.basename(final))
    with open(out_path, 'wb') as f:
        f.write(r.content)
    print('Saved output to', out_path)

    # cleanup: remove profile (optional)
    try:
        requests.delete(f'{base}/api/voice_profiles/{vid}')
    except Exception:
        pass


if __name__ == '__main__':
    main()
