# VoiceClone — Local Demo

This project is a local demo for voice cloning and synthesis. It includes:

- Frontend: Vite + React + TypeScript (UI components in `src/components`)
- Backend: two options
  - Node/Express quick local API at `server/index.js` (legacy)
  - Python FastAPI backend with model & RAG helpers at `server/python_backend` (recommended)

Quick start (recommended)

1. Start the Python backend (runs on port 3001):

```bash
# from project root
npm run start:py
```

2. Start the frontend (Vite):

```bash
npm run dev
# open http://localhost:5173
```

Notes
- To enable RAG with OpenAI embeddings set `OPENAI_API_KEY` in your shell. OpenAI API keys are paid; you may have trial credits.
- To enable local voice cloning, install an RVC-style model and set `VOICECLONE_CMD` to a CLI template that accepts `{ref}`, `{out}`, and `{text}` placeholders (see `server/python_backend/README_VOICECLONE.md`).
- Install Python backend deps:

```bash
cd server/python_backend
python3 -m pip install --user -r requirements.txt
```

Prefetching models
------------------

You can prefetch Coqui TTS models to the backend cache (useful to avoid first-request download delays). Options:

- From the UI: select a model in the Synthesis Studio and click "Prefetch model", or enable a profile's "Default local model" and click "Prefetch all" in the Voice Profiles panel.
- Programmatically: POST to the backend endpoint to queue a download:

```bash
# queue prefetch for all profiles (backend will run downloads in background)
curl -X POST http://localhost:3001/api/models/prefetch-all

# queue a single model
curl -X POST http://localhost:3001/api/models/prefetch -H 'Content-Type: application/json' -d '{"model_name":"tts_models/multilingual/multi-dataset/your_tts"}'
```

Notes
- Downloads may be large (100s of MB) and take time depending on your connection. Prefetch writes status to `local_storage/data/model_downloads.json` and the UI shows per-profile status.
- Model licenses vary; verify license terms before production use.

If you need step-by-step help installing the model or running the demo on your M3, tell me and I will guide you interactively.
