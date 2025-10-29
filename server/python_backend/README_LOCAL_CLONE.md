# Local voice-cloning (RVC/YourTTS) setup — macOS (M1/M2/M3)

This document explains how to enable true local voice cloning for this project without using paid cloud TTS.

What this repo already provides
- A pluggable hook: set the `VOICECLONE_CMD` environment variable in `server/python_backend/.env` to a command-line template that generates an audio file from a reference audio and text. The server will substitute `{ref}`, `{out}` and `{text}`.
- A fallback to `gTTS` (internet, free) when no local runtime is configured.

Recommended approach (summary)
1. Install Python, create a virtual environment and install dependencies.
2. Install PyTorch with MPS support (for Apple Silicon) following the official instructions at https://pytorch.org
3. Clone an RVC / RVC-WebUI or YourTTS inference repo and follow its README to install model weights.
4. Create a small CLI wrapper or use the inference CLI provided by that repo, then set `VOICECLONE_CMD` in `.env` to point to your wrapper.
5. Start the backend (`bash start.sh`) and the frontend — synthesize using the UI.

Detailed steps (macOS, minimal commands)

1) Prepare the backend venv

```bash
cd server/python_backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

2) Install PyTorch (MPS) — check the official site for the exact recommended command for your macOS/Python combo. Example (may change):

```bash
# For Apple Silicon with Python 3.11+, example command (verify at https://pytorch.org):
pip install --pre torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/nightly/cpu
```

If you encounter issues, follow the platform-specific instructions on the PyTorch website.

3) Pick a cloning project and install it

- RVC (Retrieval-based Voice Conversion WebUI) — many forks; a common one is the RVC-WebUI which provides an inference server and scripts.
- YourTTS or VITS-based speaker-adaptive TTS — these are alternatives.

Example (RVC-WebUI-like) workflow (replace URLs with your chosen fork):

```bash
# clone somewhere on your machine (outside this repo is fine)
git clone https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git ~/rvc-webui
cd ~/rvc-webui
# follow that project's README to create its venv, install dependencies and download model weights
# many forks include an `inference.py` or `convert.py` script you can call from the CLI
```

4) Create a small CLI wrapper (example) and set `VOICECLONE_CMD`

Create a script `~/rvc-webui/infer_wrapper.sh` that accepts `--ref`, `--out`, `--text` and calls the repo's inference script. Example template (edit to match your fork):

```bash
#!/bin/bash
# infer_wrapper.sh --ref /path/to/ref.wav --out /path/to/out.wav --text "Hello world"
REF=""
OUT=""
TEXT=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --ref) REF="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --text) TEXT="$2"; shift 2;;
    *) shift;;
  esac
done

# Activate that project's venv and call its inference script
source /path/to/rvc-webui/.venv/bin/activate
python /path/to/rvc-webui/inference_script.py --in_audio "$REF" --text "$TEXT" --out "$OUT"
```

Then set `VOICECLONE_CMD` in `server/python_backend/.env` like:

```
VOICECLONE_CMD="bash /home/you/rvc-webui/infer_wrapper.sh --ref {ref} --out {out} --text '{text}'"
```

5) Start the local backend and UI

```bash
# backend
cd server/python_backend
bash start.sh

# frontend & node file API (project root)
npm run start:server
npm run dev
```

Troubleshooting tips
- If `VOICECLONE_CMD` runs but the output file isn't created, inspect the wrapper logs and ensure the inference script can write to the requested output path.
- If PyTorch MPS fails, try CPU-only PyTorch or follow PyTorch troubleshooting for macOS.
- If you prefer a REST-based flow, many RVC/WebUI forks expose an HTTP inference endpoint — post a request from a small script and write the returned audio.

Privacy note
- Running locally means audio and model weights stay on your machine. Do not share `.env` with keys or model weights.

If you want, I can:
- Add a sample `voiceclone_cli_sample.sh` into the repo you can edit with your paths.
- Add a small `check_voiceclone_cmd.sh` script that will validate your `VOICECLONE_CMD` substitution without overwriting files.
- Walk you through installing a specific RVC fork for macOS and wiring it into this repo step-by-step.

---
If you'd like me to add the sample scripts now, tell me and I'll create them in `server/python_backend` and run quick syntax checks.
