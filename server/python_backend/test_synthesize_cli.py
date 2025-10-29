"""
Simple CLI that exercises the synthesize-model endpoint by uploading a reference file
and requesting synthesis. Useful to test end-to-end after you wire VOICECLONE_CMD.

Usage:
  python test_synthesize_cli.py --server http://localhost:3001 --profile <PROFILE_ID> --ref /path/to/ref.wav --text "Hello"
"""
import argparse
import requests
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--server', default='http://localhost:3001')
    p.add_argument('--profile', required=True)
    p.add_argument('--ref', required=True)
    p.add_argument('--text', required=True)
    args = p.parse_args()

    files = {'reference_file': open(args.ref, 'rb')}
    data = {'voice_profile_id': args.profile, 'title': 'CLI test', 'input_text': args.text}
    r = requests.post(args.server + '/api/synthesize-model', files=files, data=data)
    if r.status_code != 200:
        print('Request failed:', r.status_code, r.text)
        sys.exit(2)
    print('Queued project:', r.json())


if __name__ == '__main__':
    main()
