#!/usr/bin/env bash
set -euo pipefail

# setup_rvc_demo.sh
# Lightweight installer helper to prepare a Retrival-based-Voice-Conversion (RVC) demo
# on macOS (M1/M2/M3). This script clones a recommended RVC WebUI fork into ~/rvc,
# creates a conda environment (if conda/miniforge present), and prints next steps
# to download model weights and set VOICECLONE_CMD.

REPO_DIR="$HOME/rvc"
REPO_URL="https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git"
ENV_NAME="voiceclone"

echo "This script will clone RVC into: $REPO_DIR"
echo "If you already have a repo at $REPO_DIR, the script will skip cloning."

if [ -d "$REPO_DIR" ]; then
  echo "Found existing $REPO_DIR — skipping git clone."
else
  echo "Cloning RVC WebUI (this may take a minute)..."
  git clone "$REPO_URL" "$REPO_DIR"
fi

echo "\nIf you use Miniforge/conda:"
echo " - Install Miniforge (if needed): https://github.com/conda-forge/miniforge#download"
echo " - Then run:"
echo "   conda create -n $ENV_NAME python=3.10 -y"
echo "   conda activate $ENV_NAME"

echo "\nInside the repository, follow the README to install requirements. Typical steps (example):"
cat <<'EOF'
cd "$HOME/rvc"
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
# Some forks require extra packages, e.g. torchaudio, librosa, soundfile, fairseq, etc.
EOF

echo "\nImportant: model weights are not downloaded automatically by this helper (they are large).
Follow the RVC repo README to download pretrained models and put them in the required folder (usually ./weights or ./pretrained_models).
"

echo "\nAfter you installed the repo and downloaded weights, set VOICECLONE_CMD to use the project's inference entrypoint.
Example (adjust path to the exact infer script in your repo):"
echo "export VOICECLONE_CMD=\"python '$HOME/rvc/infer.py' --ref {ref} --out {out} --text '{text}'\""

echo "\nFinally, test the wrapper directly (small smoke test):"
echo "python $HOME/rvc/infer.py --help || true"

echo "\nWhen you're ready, start the project's Python backend (from project root):"
echo "  npm run start:py"

echo "\nIf you want, copy the generated VOICECLONE_CMD line above into your ~/.zshrc to keep it persistent."

echo "\nSetup helper completed. If you want, I can create a concrete infer wrapper adapted to the exact RVC fork you installed — tell me the fork and I will generate it."

exit 0
