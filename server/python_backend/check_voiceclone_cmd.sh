#!/usr/bin/env bash
# Validate and test VOICECLONE_CMD substitution without overwriting real files.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$ROOT_DIR/.env"

if [[ -f "$ENV_FILE" ]]; then
  # load env variables (safe parse)
  set -o allexport
  source "$ENV_FILE"
  set +o allexport
fi

if [[ -z "${VOICECLONE_CMD:-}" ]]; then
  echo "VOICECLONE_CMD not set in $ENV_FILE"
  echo "Edit $ENV_FILE and add a line like:" 
  echo "VOICECLONE_CMD=\"bash /home/you/rvc-webui/infer_wrapper.sh --ref {ref} --out {out} --text '{text}'\""
  exit 1
fi

echo "VOICECLONE_CMD found: $VOICECLONE_CMD"

# Create temporary fake ref and out paths
TMP_REF="$ROOT_DIR/_tmp_ref.wav"
TMP_OUT="$ROOT_DIR/_tmp_out.wav"
trap 'rm -f "$TMP_REF" "$TMP_OUT"' EXIT

# create a tiny silent WAV as fake reference
python3 - <<PY
import wave,struct
f=wave.open('$TMP_REF','w')
f.setnchannels(1)
f.setsampwidth(2)
f.setframerate(22050)
frames=b''.join([struct.pack('<h',0) for _ in range(22050//10)])
f.writeframes(frames)
f.close()
print('Created fake ref at', '$TMP_REF')
PY

# Format command and show what would be executed
CMD=${VOICECLONE_CMD//\{ref\}/$TMP_REF}
CMD=${CMD//\{out\}/$TMP_OUT}
CMD=${CMD//\{text\}/"Test from check script"}

echo "Formatted command (dry-run):"
echo "$CMD"

echo "If this looks good, run it manually. This script does not execute your VOICECLONE_CMD automatically."

exit 0
