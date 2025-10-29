VoiceClone Python Backend (local development)

This is a minimal FastAPI backend intended as a replacement/scaffold for the existing Express server.
It provides endpoints for:
- voice profile CRUD
- audio sample metadata CRUD
- file uploads for samples and synthesized audio
- synthesis job endpoint (`/api/synthesize`) which enqueues a background task and writes a placeholder WAV file

How to run

1. Stop the Node/Express local server (if running) so the Python server can bind to port 3001.

2. Create a virtual environment and install requirements (recommended):

```bash
cd server/python_backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Start the server (uses port 3001 by default):

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 3001
```

The backend will create `local_storage/` in the repo root and persist metadata in `local_storage/data/*.json`.

Notes & next steps

- Currently the `synthesize` endpoint generates a simple placeholder WAV (random noise) to simulate an output. To integrate a real voice cloning model you can replace `background_synthesize` with an inference pipeline (Coqui TTS, YourTTS, VALL-E, NeMo, or a hosted inference API).
- Real voice cloning will require additional model dependencies. On Apple M-series (M1/M2/M3) you can use PyTorch with MPS acceleration which allows high-quality inference locally. Below are recommended steps to install Coqui TTS and PyTorch on macOS (Apple Silicon / M-series). Follow the official PyTorch install page for the most up-to-date command: https://pytorch.org/get-started/locally/

Quick install (recommended via Miniforge / conda):

```bash
# Install Miniforge (one-time)
curl -L -o ~/miniforge.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-MacOSX-arm64.sh
bash ~/miniforge.sh -b -p $HOME/miniforge
source $HOME/miniforge/bin/activate

# Create environment
conda create -n voiceclone python=3.11 -y
conda activate voiceclone

# Install PyTorch with MPS support (see https://pytorch.org/get-started/locally/ for current command)
conda install pytorch torchvision torchaudio -c pytorch -c conda-forge

# Install Coqui TTS and helpers
pip install TTS soundfile

# Install FastAPI extras
pip install -r requirements.txt
```

After that you can run the server:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 3001
```

Notes:
- If you prefer `pip` only, visit https://pytorch.org/get-started/locally/ to get the correct pip command for your environment and macOS version. On macOS, the official PyTorch wheels support MPS for Apple Silicon.
- Large model downloads: Coqui TTS will download model weights when you first instantiate a model. Expect several hundred MBs.

Next steps to integrate a real model:
- I can add an endpoint `/api/synthesize-model` that uses Coqui TTS's high-level API and writes synthesized files into `local_storage/synthesized-audio/`.
- Add training/fine-tuning scripts to prepare datasets and run speaker adaptation locally.

If you'd like, I can proceed to wire Coqui TTS into the backend now (I'll add the endpoint and model loader). This requires the environment setup above before the endpoint will actually run successfully.
