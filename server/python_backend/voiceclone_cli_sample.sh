#!/usr/bin/env bash
# Sample voice-clone CLI wrapper template
# Edit this file to point to your local RVC/WebUI inference script and venv.

set -euo pipefail

usage() {
  echo "Usage: $0 --ref /path/to/ref.wav --out /path/to/out.wav --text 'Hello world'"
  exit 2
}

REF=""
OUT=""
TEXT=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --ref) REF="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --text) TEXT="$2"; shift 2;;
    -h|--help) usage ;;
    *) shift;;
  esac
done

if [[ -z "$REF" || -z "$OUT" || -z "$TEXT" ]]; then
  usage
fi

# Activate your RVC/YourTTS venv here (update path)
# source /home/you/rvc-webui/.venv/bin/activate

# Call your model's inference script here. Example placeholders:
# python /home/you/rvc-webui/infer.py --ref "$REF" --out "$OUT" --text "$TEXT"

echo "This is a sample wrapper. Edit it to call your local inference script."
echo "ref= $REF"
echo "out= $OUT"
echo "text= $TEXT"

exit 0
