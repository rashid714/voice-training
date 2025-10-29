Voice cloning integration guidance
================================

This project supports local-first voice cloning but high-quality cloning typically requires a dedicated cloning inference runtime (for example RVC or a specialized speaker-adaptive TTS). The repository provides a flexible hook you can configure to call your runtime via a command-template environment variable named `VOICECLONE_CMD`.

1) Recommended approach (world-class results)
-------------------------------------------
- Install an RVC-style inference runtime or a prebuilt Docker image that provides a small CLI (many repos include an `infer.py` or `demo_server.py`).
- Set `VOICECLONE_CMD` to a template string that contains `{ref}` (path to reference audio), `{out}` (path for the produced output) and `{text}` (the text to synthesize).

Example (zsh):

```zsh
export VOICECLONE_CMD='python /opt/rvc/infer.py --ref {ref} --out {out} --text "{text}"'
```

2) Docker-based example
------------------------
If you prefer to run an inference runtime in Docker, build or pull your image and expose a simple script inside the container. Then set `VOICECLONE_CMD` to a `docker run` invocation.

Example (pseudocode):

```zsh
export VOICECLONE_CMD='docker run --rm -v /absolute/path/to/project:/workspace rvc-image:latest python /workspace/infer.py --ref {ref} --out {out} --text "{text}"'
```

3) Local CLI helper
-------------------
This repo includes `server/python_backend/tools/voiceclone_cli.sh` which substitutes the template placeholders and runs the command. Use it for local testing.

4) Debugging
------------
- The server now writes clone attempt traces to `local_storage/data/clone_debug.json`. If cloning fails, inspect that file to see which call patterns were attempted and what errors were raised.

5) Coqui/TTS based cloning
--------------------------
- Some Coqui TTS models are speaker-adaptive and accept `speaker_wav` or speaker embeddings. The server will attempt to compute speaker embeddings and call known APIs, but support varies across TTS versions and model handles. If you want to pursue pure-Coqui cloning, install `TTS` and use a model that explicitly documents speaker adaptation.

6) Next steps I can do for you
-----------------------------
- Wire up a Docker Compose file that pulls a prebuilt RVC runtime and mounts `local_storage` so the server can call it.
- Add runtime-specific example `VOICECLONE_CMD` templates for popular repos.
- Add a small wrapper that captures stdout/stderr into the project's `synthesis_projects` record (so UI can show logs).

Docker Compose template
-----------------------
I added a template docker-compose file at `docker-compose.voiceclone.yml` (in the same folder). It mounts `local_storage` into the container and exposes port `5002` by default. The file is intentionally generic — replace the `image:` with a runtime image you trust (or build one from a specific RVC repo).

Example quick-start (after you pick an image):

1. Edit `docker-compose.voiceclone.yml` and set a valid `image:` for your runtime.
2. From `server/python_backend` run:

```zsh
docker compose -f docker-compose.voiceclone.yml up -d
```

3. Then set `VOICECLONE_HTTP_URL` or `VOICECLONE_CMD` in your environment (or copy `.env.example` to `.env` and edit it).

4. Test a run by using the web UI or the `/api/synthesize-model` endpoint with a `reference_file`.

Need me to pick a community image and wire a full example (I can add a tested docker-compose that uses that image)? Tell me which direction you prefer and I'll proceed.

Concrete RVC Docker Compose example
----------------------------------
If you want a ready-to-edit compose that is easy to test, I added `docker-compose.rvc.yml`. It doesn't hardcode an image — instead it reads an environment variable `RVC_IMAGE`. This keeps the repo safe while letting you choose your preferred image (or I can pick one for you).

Example: run with a chosen image (replace the image name with the one you trust):

```zsh
# from server/python_backend
export RVC_IMAGE=your-chosen/rvc-inference:latest
docker compose -f docker-compose.rvc.yml up -d
```

Example `VOICECLONE_CMD` (CLI -> docker exec)
---------------------------------------------
After the container is running you can set `VOICECLONE_CMD` so the server calls into the container.
The simplest pattern uses `docker exec` + a small inference script inside the container. Update the path to whatever the runtime exposes.

```zsh
export VOICECLONE_CMD='docker exec -i rvc_runtime /app/infer.sh --ref "{ref}" --out "{out}" --text "{text}" --speaker "{speaker}"'
# or if the container exposes a one-shot binary:
export VOICECLONE_CMD='docker exec -i rvc_runtime python /workspace/infer.py --ref {ref} --out {out} --text "{text}" --speaker {speaker}'
```

Important: mount points
------------------------
Make sure the container has access to the host `local_storage` path you want to read/write. The compose file mounts `./local_storage:/workspace/local_storage`. The server passes host paths as `{ref}` and `{out}` to the template; inside the container those paths will be visible at `/workspace/local_storage/...` if you follow the same layout.

If you'd like, I can:
- pick a well-known community image and add a concrete `RVC_IMAGE` sample and a tested `VOICECLONE_CMD` for it, and
- add a small helper that waits for container readiness and marks `/workspace/ready.txt` (used by the healthcheck) so the server can reliably call the runtime.

Next: upload model/sample audio
--------------------------------
To produce a real clone we need a reference audio. Preferred properties:
- Format: WAV PCM16 (mono)
- Sample rate: 16k, 24k or 48k (16k is usually safe)
- Duration: 10–20 seconds (longer is fine but not necessary)
- Clean audio: single speaker, minimal background noise, consistent voice

Upload options:
- Use the web UI 'Upload sample' flow (the server will store it in `local_storage/audio-samples/`), or
- Drop the WAV into `server/python_backend/local_storage/audio-samples/` yourself (then call `/api/synthesize-model` referencing the filename), or
- Attach the file here (if you want me to test headless — I'll then run a synth job with it). If you attach it, please confirm filename and desired target text + language.

Tell me whether you want me to select a public image and wire a tested compose + VOICECLONE_CMD, or if you'd rather upload a sample first so I can test using the CLI path (I can continue using a safe simulation if you prefer not to run Docker yet).

Tell me which runtime you prefer (RVC, a Coqui speaker-adaptive model, or another) and I will add the example template and optionally a Docker Compose snippet.
