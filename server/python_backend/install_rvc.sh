#!/usr/bin/env bash
# Install helper for RVC-style voice conversion on macOS (M1/M2/M3)
# This script clones a recommended RVC repo and installs dependencies into a conda env.
# It is a starting point — always follow the target repo's README for exact steps.

set -euo pipefail

REPO_DIR="$HOME/rvc"
REPO_URL="https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git"

echo "Cloning RVC repo to $REPO_DIR (if not already present)"
if [ ! -d "$REPO_DIR" ]; then
  git clone "$REPO_URL" "$REPO_DIR"
else
  echo "$REPO_DIR already exists; pull latest changes"
  cd "$REPO_DIR" && git pull || true
fi

echo "\nCreate and activate conda env 'voiceclone' (if you haven't already):"
echo "  conda create -n voiceclone python=3.11 -y"
echo "  conda activate voiceclone"

echo "Installing common dependencies (this may take several minutes)"
cd "$REPO_DIR" || exit 1
if [ -f requirements.txt ]; then
  python -m pip install --upgrade pip setuptools wheel
  python -m pip install -r requirements.txt
else
  echo "No requirements.txt found in repo; install recommended packages manually (see README)."
fi

echo "\nIMPORTANT: follow the cloned repo's README to download pretrained model weights."
echo "Many RVC forks provide scripts or links to download models (often large files)."
echo "Place the downloaded weights in the model folder the repo expects (see its README)."

echo "Set VOICECLONE_CMD to a CLI that invokes the repo's inference script. Example (adjust to actual script name):"
echo "  export VOICECLONE_CMD=\"python $REPO_DIR/inference.py --ref {ref} --out {out} --text \"{text}\"\""

echo "If the repo exposes a different command name, update VOICECLONE_CMD accordingly."
echo "See server/python_backend/README_VOICECLONE.md for more details."
