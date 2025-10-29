"""
RVC wrapper helper.

This module exposes `run_rvc_inference(ref_path, out_path, text)` which attempts to
invoke a voice-conversion / voice-cloning inference command. It prefers a CLI defined
by the `VOICECLONE_CMD` environment variable (template with {ref}, {out}, {text}).

If `VOICECLONE_CMD` is not set, it raises an informative error pointing to the
README_VOICECLONE.md which explains how to install a recommended RVC repo and set
the env var.

Example VOICECLONE_CMD:
  export VOICECLONE_CMD="python /Users/me/rvc/infer.py --ref {ref} --out {out} --text \"{text}\""

The function will raise subprocess.CalledProcessError if the underlying command fails.
"""
import os
import shlex
import subprocess


def run_rvc_inference(ref_path: str, out_path: str, text: str, timeout: int = 300):
    cmd_template = os.environ.get('VOICECLONE_CMD')
    if not cmd_template:
        raise RuntimeError(
            'VOICECLONE_CMD is not set. See server/python_backend/README_VOICECLONE.md for instructions on installing an RVC repo and setting VOICECLONE_CMD.'
        )

    # Insert values safely
    safe_text = text.replace('"', '\\"')
    cmd = cmd_template.format(ref=ref_path, out=out_path, text=safe_text)
    args = shlex.split(cmd)
    subprocess.check_call(args, timeout=timeout)
    if not os.path.exists(out_path):
        raise RuntimeError(f'Inference command completed but output not found at {out_path}')
    return out_path


if __name__ == '__main__':
    print('rvc_wrapper: helper module. Call run_rvc_inference from Python.')
