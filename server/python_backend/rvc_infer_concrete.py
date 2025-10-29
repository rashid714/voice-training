"""
Concrete wrapper for a recommended RVC fork (RVC-Project/Retrieval-based-Voice-Conversion-WebUI).

This script attempts to call the typical inference entrypoint found in the cloned repo at ~/rvc.
It is conservative: it will try common script names and fail with clear guidance.

Usage:
  python rvc_infer_concrete.py --ref /path/to/ref.wav --out /path/to/out.wav --text "Hello"

Note: you must follow the RVC repo README to install dependencies and download model weights.
This wrapper does not download weights for you.
"""
import argparse
import os
import shlex
import subprocess
import sys


def try_common_rvc_entrypoints(ref, out, text):
    home = os.path.expanduser('~')
    repo = os.path.join(home, 'rvc')
    candidates = [
        os.path.join(repo, 'inference.py'),
        os.path.join(repo, 'infer.py'),
        os.path.join(repo, 'demo_infer.py'),
        os.path.join(repo, 'inference', 'infer.py'),
        os.path.join(repo, 'RVC', 'inference.py'),
    ]
    for script in candidates:
        if os.path.exists(script):
            print(f'Trying inference script: {script}')
            cmd = f'python {shlex.quote(script)} --ref {shlex.quote(ref)} --out {shlex.quote(out)} --text "{text.replace("\"", "\\\"")}"'
            try:
                subprocess.check_call(cmd, shell=True)
                if os.path.exists(out):
                    return True
            except subprocess.CalledProcessError:
                continue
    return False


def try_voiceclone_cmd(ref, out, text):
    cmd_template = os.environ.get('VOICECLONE_CMD')
    if not cmd_template:
        return False
    safe_text = text.replace('"', '\\"')
    cmd = cmd_template.format(ref=ref, out=out, text=safe_text)
    args = shlex.split(cmd)
    try:
        subprocess.check_call(args)
        return os.path.exists(out)
    except subprocess.CalledProcessError:
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ref', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--text', required=True)
    args = p.parse_args()

    if try_voiceclone_cmd(args.ref, args.out, args.text):
        print('OK (via VOICECLONE_CMD)')
        sys.exit(0)

    if try_common_rvc_entrypoints(args.ref, args.out, args.text):
        print('OK (via local ~/rvc repo)')
        sys.exit(0)

    print('No inference succeeded. Ensure you installed the RVC repo at ~/rvc and downloaded model weights, or set VOICECLONE_CMD.', file=sys.stderr)
    sys.exit(2)


if __name__ == '__main__':
    main()
