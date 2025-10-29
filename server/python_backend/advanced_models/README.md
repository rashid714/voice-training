Advanced models: embeddings, neural vocoders, and RVC
===============================================

This project contains local-first scaffolding for higher-quality cloning and
voice-conversion. The codebase includes lightweight fallbacks (pyworld spectral
envelope transfer) and helpers to integrate better components when available.

What to expect
--------------
- Advanced components are heavy. The repo does NOT automatically download
  large model weights. This README documents recommended upgrades and how to
  wire them into the project.

Options to achieve far more natural and accurate timbre
------------------------------------------------------
1) RVC (best for voice conversion)
   - Run an RVC inference container (Docker). Provide the trained weights
     (a .pth or .pt file). The project includes a `docker-compose.voiceclone.yml`
     template (see `/server/python_backend/docker-compose.voiceclone.yml`).
   - Configure the `VOICECLONE_CMD` environment variable to a command template
     that calls the containerized inference or the local CLI wrapper.
   - Pros: best speaker fidelity when a good RVC model is available.
   - Cons: needs Docker and model weights.

2) Encoder + Neural Vocoder (TTS/voice conversion with embeddings)
   - Use a speaker encoder (Resemblyzer or ECAPA-TDNN) to extract embeddings.
   - Use a mel-spectrogram generator (YourTTS / Tacotron-like or a voice-conversion
     model producing mel outputs) to create mel-spectrograms conditioned on the
     target speaker embedding.
   - Use a high-quality neural vocoder (HiFi-GAN / Multi-band MelGAN) to convert
     mel -> waveform.
   - This requires downloading pre-trained models for the mel generator and the
     vocoder.

3) Local lightweight options (already present)
   - `tools/pyworld_pitch_shift.py` — formant-preserving pitch shifts using
     WORLD. Good for quick gender/timbre previews.
   - `tools/advanced_local_clone.py` — spectral-envelope transfer using WORLD
     plus a post-STFT shaping pass; often perceptually closer than resampling.

How to wire a neural-vocoder path (suggested quick steps)
-------------------------------------------------------
1. Install requirements inside `server/python_backend/.venv`:

   pip install resemblyzer torch soundfile librosa

2. Obtain a HiFi-GAN checkpoint (vocoder) and a mel-generator model of your choice.
   Put them under `local_storage/models/hifigan/` and `local_storage/models/melgen/`.

3. Implement or point `advanced_models/pipeline.py` to the model inference code.
   The pipeline module already detects `resemblyzer` and `torch` and will guide you
   with `advanced_caps.json` under `local_storage/data/`.

Running a capability check
--------------------------
From the backend folder:

  python -m advanced_models.pipeline

This will write `local_storage/data/advanced_caps.json` describing what's
available locally and what is missing.

If you want, provide API keys or model weights and I will wire the chosen
path into the server endpoints so the web UI can call the high-quality route.
