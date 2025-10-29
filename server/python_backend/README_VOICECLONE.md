Voice cloning integration guide
================================

This guide explains how to turn the local VoiceClone app into a real voice‑cloning demo
using a local RVC/YourTTS style model on macOS (M1/M2/M3). The repository includes a
`model.py` scaffold and `rvc_infer_template.py` which is a small wrapper the app can call.

Two recommended workflows
-------------------------

1) Quick glue (recommended for fast iteration)

   - Install a cloning repo (e.g., an RVC fork) and create a tiny inference script that
     accepts `--ref`, `--out`, `--text` and writes a WAV to `--out`.
   - Set the env variable `VOICECLONE_CMD` to a template that the server will call. Use
     placeholders `{ref}`, `{out}` and `{text}`. Example:

       export VOICECLONE_CMD="python /Users/me/rvc/infer.py --ref {ref} --out {out} --text \"{text}\""

   - Start the server and use the UI to upload a reference audio and synthesize. The
     server will call your wrapper.

2) Direct Python integration (recommended for production or tighter control)

   - Install the model and adapt `server/python_backend/model.py` to import the model
     directly and call inference APIs instead of using a CLI.
   - Ensure `synthesize_clone_to_file(text, dest_path, ref_audio_path)` is implemented
     to use the model and produce a WAV at `dest_path`.

M3 installation quick checklist
------------------------------

1) Install Miniforge (arm64) and create env:

   curl -L -o ~/miniforge.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-MacOSX-arm64.sh
   bash ~/miniforge.sh -b -p $HOME/miniforge
   export PATH="$HOME/miniforge/bin:$PATH"
   conda create -n voiceclone python=3.11 -y
   conda activate voiceclone

2) Install PyTorch with MPS and common deps

   conda install -n voiceclone pytorch torchvision torchaudio -c pytorch -c conda-forge -y
   pip install --upgrade pip setuptools wheel
   pip install numpy scipy soundfile librosa resampy

3) Clone an RVC repo and follow its README to install model-specific deps and download weights.

Testing the integration
-----------------------

1) With VOICECLONE_CMD set to your wrapper, POST to `/api/synthesize-model` with a `reference_file` and `input_text`.

2) The server will store the reference in `local_storage/audio-samples/` and the resulting output in `local_storage/synthesized-audio/`.

3) Use the provided `rvc_infer_template.py` as a starting point, or adapt the inference script that comes with the model you choose.

Security & legal notes
----------------------

- Restrict and protect API keys and models. Never commit keys.
- Obtain explicit consent from the speakers whose voices you clone; keep logged proof of consent.

If you want, I can create a small `rvc_infer.py` adapted to a specific RVC fork — tell me which repo (I can recommend one) and I'll build the wrapper and a short install script for M3.

Recommended quick integration (I automated a template)
--------------------------------------------------

I added a small helper `rvc_wrapper.py` and an install helper `install_rvc.sh` in this folder.

- `rvc_wrapper.py` exposes `run_rvc_inference(ref_path, out_path, text)` and will call your CLI defined in the `VOICECLONE_CMD` environment variable. Set `VOICECLONE_CMD` to a template string with placeholders `{ref}`, `{out}`, and `{text}`. Example:

  export VOICECLONE_CMD="python /Users/me/rvc/infer.py --ref {ref} --out {out} --text \"{text}\""

- `install_rvc.sh` clones a recommended RVC repo and prints next steps to install requirements and set `VOICECLONE_CMD`.

Use the `rvc_infer_template.py` for a minimal, testable inference wrapper while you adapt the real model's inference call.

