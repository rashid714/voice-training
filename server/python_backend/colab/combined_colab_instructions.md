Combined RVC + Encoder→Vocoder Colab workflow
=============================================

Overview
--------
This guide prepares a single Colab workflow that runs both:

- A: RVC-style voice conversion (best speaker timbre transfer)
- B: Encoder→Mel→HiFi‑GAN vocoder TTS/voice-cloning (controlled prosody + natural waveform)

The notebook will:
1. Mount Google Drive (for persistent storage of model weights and outputs)
2. Install CUDA-aware PyTorch and required audio packages
3. Clone needed inference repos (RVC WebUI or equivalent, HiFi‑GAN)
4. Load or download model weights (you must confirm or upload them)
5. Run the encoder→vocoder pipeline (compute embedding from multiple references → produce mel → vocoder) producing candidate outputs
6. Run RVC conversion on the TTS output(s) using the reference samples
7. Optionally run a short ensemble step: pick the RVC output for speaker timbre and pass it through the vocoder to improve naturalness (if compatible), or simply produce side-by-side ABX for selection
8. Save final files to Drive

Files I will add to the repo
- `server/python_backend/colab/run_combined_colab.py` — a script you can run in Colab cells to perform the steps (I will not download weights automatically)
- `server/python_backend/colab/combined_colab_instructions.md` — this file (human-readable instructions)

Model weights needed (examples)
- RVC checkpoint (.pth) — put under `/content/drive/MyDrive/models/rvc/` or confirm a public download URL
- HiFi‑GAN checkpoint (generator) — put under `/content/drive/MyDrive/models/hifigan/`
- Mel-generator / YourTTS checkpoint — put under `/content/drive/MyDrive/models/melgen/`

Permissions
- I will not download any model weights without your explicit confirmation. If you approve, I will add the download commands (URLs) into the notebook; you must confirm the exact URLs before I include them.

How to run in Colab (short)
1. Open Colab, set Runtime → Change runtime type → GPU
2. Mount Drive and copy repository: use the cells included in `run_combined_colab.py`
3. Upload model weights to Drive or allow the notebook to download them (confirm first)
4. Run the orchestration cells: encoder→vocoder then RVC, then postprocess and save to Drive

Next step
- Confirm you want me to: (A) create the Colab notebook file (`.ipynb`) in the repo, or (B) just create the helper script `run_combined_colab.py` and instructions here. Also confirm whether you allow me to download public model checkpoints (I will list suggested URLs for you to approve).
