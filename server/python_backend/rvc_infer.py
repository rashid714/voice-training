"""
Concrete RVC inference wrapper.

This script attempts to run a local RVC-style inference using one of two strategies (in order):

1. If the environment variable VOICECLONE_CMD is set, run that command template (placeholders {ref},{out},{text}).
2. If a common local RVC repo exists at ~/rvc, try known inference entrypoints via subprocess (best-effort).

This wrapper is intended to be used by the app via VOICECLONE_CMD, or called directly if you adapt it
to the exact RVC repo/entrypoint you installed.

Usage (example):
  python rvc_infer.py --ref /path/to/ref.wav --out /path/to/out.wav --text "Hello there"

Make sure you install the model and dependencies described in README_VOICECLONE.md before using this.
"""
import argparse
import os
import shlex
import subprocess
import sys


def try_voiceclone_cmd(ref, out, text):
    cmd_template = os.environ.get('VOICECLONE_CMD')
    if not cmd_template:
        return False
    safe_text = text.replace('"', '\\"')
    cmd = cmd_template.format(ref=ref, out=out, text=safe_text)
    args = shlex.split(cmd)
    subprocess.check_call(args)
    return os.path.exists(out)


def try_common_rvc_paths(ref, out, text):
    # Try a few common script names in the ~/rvc folder
    home = os.path.expanduser('~')
    repo = os.path.join(home, 'rvc')
    candidates = [
        os.path.join(repo, 'inference.py'),
        os.path.join(repo, 'infer.py'),
        os.path.join(repo, 'demo_infer.py'),
        os.path.join(repo, 'inference', 'infer.py'),
    ]
    for script in candidates:
        if os.path.exists(script):
            # attempt to call: python <script> --ref <ref> --out <out> --text "..."
            cmd = f'python {shlex.quote(script)} --ref {shlex.quote(ref)} --out {shlex.quote(out)} --text "{text.replace("\"", "\\\"")}"'
            try:
                subprocess.check_call(cmd, shell=True)
                if os.path.exists(out):
                    return True
            except subprocess.CalledProcessError:
                continue
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ref', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--text', required=True)
    args = p.parse_args()

    if try_voiceclone_cmd(args.ref, args.out, args.text):
        print('OK')
        sys.exit(0)

    if try_common_rvc_paths(args.ref, args.out, args.text):
        print('OK')
        sys.exit(0)

    print('No inference method succeeded. Set VOICECLONE_CMD or install an RVC repo at ~/rvc', file=sys.stderr)
    sys.exit(2)


if __name__ == '__main__':
    main()
