# RVC setup helper — notes

This folder contains a small helper to prepare an RVC (Retrieval-based Voice Conversion) demo on macOS.

Files added:

- `setup_rvc_demo.sh` — clones the official RVC WebUI into `~/rvc`, prints environment/conda steps and shows how to set `VOICECLONE_CMD`.
- `rvc_infer_concrete.py` — an inference wrapper that will try `VOICECLONE_CMD` first and then a few common entrypoints inside `~/rvc`.

How to use
----------

1. Run the setup helper from the project root:

   ```bash
   npm run setup:rvc
   ```

2. Follow the printed steps to create a conda env and install requirements inside `~/rvc`. Download the model weights as described in the RVC repo README.

3. Export `VOICECLONE_CMD` to call the new `rvc_infer_concrete.py` wrapper (optional):

   ```bash
   export VOICECLONE_CMD="python '/Users/youruser/Downloads/project 18/server/python_backend/rvc_infer_concrete.py' --ref {ref} --out {out} --text '{text}'"
   ```

4. Start the project's Python backend and test the UI. The backend will call the wrapper via `model.synthesize_clone_to_file` when a reference is provided.

If you want, I can adapt the wrapper for a specific RVC fork (some forks use different CLI flags). Tell me which fork and I'll generate a tested wrapper and a tuned install script.
