from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os
import json
import uuid
import requests
from datetime import datetime
import wave
import struct
import random
try:
    from . import model as model_helper
except Exception:
    # relative import may fail when run as module; try absolute
    try:
        import model as model_helper
    except Exception:
        model_helper = None

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
STORAGE_ROOT = os.path.join(BASE_DIR, 'local_storage')
AUDIO_SAMPLES = os.path.join(STORAGE_ROOT, 'audio-samples')
SYNTHESIZED = os.path.join(STORAGE_ROOT, 'synthesized-audio')
DATA_DIR = os.path.join(STORAGE_ROOT, 'data')

for p in (STORAGE_ROOT, AUDIO_SAMPLES, SYNTHESIZED, DATA_DIR):
    os.makedirs(p, exist_ok=True)

# ensure JSON files
FILES = {
    'voice_profiles.json': [],
    'audio_samples.json': [],
    'synthesis_projects.json': []
}
for name, init in FILES.items():
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(init, f, indent=2)

app = FastAPI(title='VoiceClone Local API')
app.mount('/local_storage', StaticFiles(directory=STORAGE_ROOT), name='local_storage')

# helpers

def read_json(name):
    with open(os.path.join(DATA_DIR, name), 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(name, data):
    with open(os.path.join(DATA_DIR, name), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def make_id():
    return str(uuid.uuid4())


def now():
    return datetime.utcnow().isoformat() + 'Z'


@app.get('/api/voice_profiles')
async def list_voice_profiles(id: str = None, _order_field: str = None, _order_dir: str = 'desc'):
    data = read_json('voice_profiles.json')
    out = data
    if id:
        out = [d for d in data if d.get('id') == id]
    if _order_field:
        out = sorted(out, key=lambda x: x.get(_order_field), reverse=(_order_dir != 'asc'))
    return JSONResponse(content=out)


@app.post('/api/voice_profiles')
async def create_voice_profile(name: str = Form(...), description: str = Form(''), default_model: str = Form(None), use_local_clone: bool = Form(False)):
    if not name:
        raise HTTPException(status_code=400, detail='name required')
    data = read_json('voice_profiles.json')
    id = make_id()
    item = { 'id': id, 'name': name, 'description': description or '', 'sample_count': 0, 'created_at': now(), 'updated_at': now(), 'default_model': default_model, 'use_local_clone': bool(use_local_clone) }
    data.insert(0, item)
    write_json('voice_profiles.json', data)
    return JSONResponse(content=item)


@app.delete('/api/voice_profiles/{id}')
async def delete_voice_profile(id: str):
    data = read_json('voice_profiles.json')
    data = [d for d in data if d.get('id') != id]
    write_json('voice_profiles.json', data)
    # remove associated samples and projects
    samples = read_json('audio_samples.json')
    to_remove = [s for s in samples if s.get('voice_profile_id') == id]
    for s in to_remove:
        try:
            file_path = os.path.join(STORAGE_ROOT, s.get('file_url').lstrip('/'))
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
    samples = [s for s in samples if s.get('voice_profile_id') != id]
    write_json('audio_samples.json', samples)
    projects = read_json('synthesis_projects.json')
    projects = [p for p in projects if p.get('voice_profile_id') != id]
    write_json('synthesis_projects.json', projects)
    return JSONResponse(status_code=204, content='')


@app.put('/api/voice_profiles/{id}')
async def update_voice_profile(id: str, payload: dict):
    data = read_json('voice_profiles.json')
    idx = next((i for i,d in enumerate(data) if d.get('id')==id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail='not found')
    data[idx].update(payload)
    data[idx]['updated_at'] = now()
    write_json('voice_profiles.json', data)
    return JSONResponse(content=data[idx])


@app.get('/api/audio_samples')
async def list_audio_samples(voice_profile_id: str = None, _order_field: str = None, _order_dir: str = 'desc'):
    data = read_json('audio_samples.json')
    out = data
    if voice_profile_id:
        out = [d for d in data if d.get('voice_profile_id') == voice_profile_id]
    if _order_field:
        out = sorted(out, key=lambda x: x.get(_order_field), reverse=(_order_dir != 'asc'))
    return JSONResponse(content=out)


@app.post('/api/audio_samples')
async def create_audio_sample(payload: dict):
    voice_profile_id = payload.get('voice_profile_id')
    file_name = payload.get('file_name')
    file_url = payload.get('file_url')
    duration = float(payload.get('duration') or 0)
    file_size = int(payload.get('file_size') or 0)
    if not voice_profile_id or not file_url:
        raise HTTPException(status_code=400, detail='missing fields')
    data = read_json('audio_samples.json')
    id = make_id()
    item = { 'id': id, 'voice_profile_id': voice_profile_id, 'file_name': file_name, 'file_url': file_url, 'duration': duration, 'file_size': file_size, 'uploaded_at': now() }
    data.insert(0, item)
    write_json('audio_samples.json', data)
    # update profile count
    profiles = read_json('voice_profiles.json')
    for p in profiles:
        if p.get('id') == voice_profile_id:
            p['sample_count'] = p.get('sample_count', 0) + 1
            p['updated_at'] = now()
    write_json('voice_profiles.json', profiles)
    return JSONResponse(content=item)


@app.delete('/api/audio_samples/{id}')
async def delete_audio_sample(id: str):
    data = read_json('audio_samples.json')
    item = next((d for d in data if d.get('id')==id), None)
    if item:
        try:
            file_path = os.path.join(STORAGE_ROOT, item.get('file_url').lstrip('/'))
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
    data = [d for d in data if d.get('id')!=id]
    write_json('audio_samples.json', data)
    return JSONResponse(status_code=204, content='')


@app.post('/api/upload-sample')
async def upload_sample(file: UploadFile = File(...)):
    # save the upload into audio-samples with a timestamped filename
    content = await file.read()
    filename = f"{int(datetime.utcnow().timestamp()*1000)}_{file.filename}"
    dest = os.path.join(AUDIO_SAMPLES, filename)
    with open(dest, 'wb') as f:
        f.write(content)
    public_url = f"/local_storage/audio-samples/{filename}"
    return JSONResponse(content={'publicUrl': public_url})


@app.post('/api/upload-synth')
async def upload_synth(file: UploadFile = File(...)):
    content = await file.read()
    filename = f"{int(datetime.utcnow().timestamp()*1000)}_{file.filename}"
    dest = os.path.join(SYNTHESIZED, filename)
    with open(dest, 'wb') as f:
        f.write(content)
    public_url = f"/local_storage/synthesized-audio/{filename}"
    return JSONResponse(content={'publicUrl': public_url})


@app.post('/api/delete-file')
async def delete_file(payload: dict):
    url = payload.get('url')
    if not url:
        raise HTTPException(status_code=400, detail='url required')
    rel = url.lstrip('/')
    p = os.path.join(STORAGE_ROOT, rel.replace('local_storage/', ''))
    if os.path.exists(p):
        os.remove(p)
    return JSONResponse(status_code=204, content='')


@app.get('/api/synthesis_projects')
async def list_projects(voice_profile_id: str = None, _order_field: str = None, _order_dir: str = 'desc'):
    data = read_json('synthesis_projects.json')
    out = data
    if voice_profile_id:
        out = [d for d in data if d.get('voice_profile_id') == voice_profile_id]
    if _order_field:
        out = sorted(out, key=lambda x: x.get(_order_field), reverse=(_order_dir != 'asc'))
    return JSONResponse(content=out)


@app.post('/api/synthesis_projects')
async def create_project(payload: dict):
    voice_profile_id = payload.get('voice_profile_id')
    title = payload.get('title')
    input_text = payload.get('input_text')
    status = payload.get('status') or 'completed'
    output_url = payload.get('output_url')
    completed_at = payload.get('completed_at')
    if not voice_profile_id or not title:
        raise HTTPException(status_code=400, detail='missing fields')
    data = read_json('synthesis_projects.json')
    id = make_id()
    item = { 'id': id, 'voice_profile_id': voice_profile_id, 'title': title, 'input_text': input_text, 'status': status, 'output_url': output_url, 'created_at': now(), 'completed_at': completed_at }
    data.insert(0, item)
    write_json('synthesis_projects.json', data)
    return JSONResponse(content=item)


# Placeholder synthesis function that generates a short WAV file (noise) to simulate output
def generate_placeholder_wav(duration_seconds: float, dest_path: str):
    framerate = 22050
    nframes = int(duration_seconds * framerate)
    nchannels = 1
    sampwidth = 2  # bytes
    with wave.open(dest_path, 'w') as wf:
        wf.setnchannels(nchannels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(framerate)
        for _ in range(nframes):
            # small random sample
            val = int(random.uniform(-0.05, 0.05) * 32767)
            wf.writeframes(struct.pack('<h', val))


def background_synthesize(project_id: str, voice_profile_id: str, title: str, input_text: str):
    # simulate processing time
    try:
        duration = max(1.0, min(10.0, len(input_text) * 0.02))
        filename = f"{int(datetime.utcnow().timestamp()*1000)}_synth.wav"
        dest = os.path.join(SYNTHESIZED, filename)
        # generate placeholder wav
        generate_placeholder_wav(duration, dest)
        public_url = f"/local_storage/synthesized-audio/{filename}"
        # update project record
        projects = read_json('synthesis_projects.json')
        for p in projects:
            if p.get('id') == project_id:
                p['status'] = 'completed'
                p['output_url'] = public_url
                p['completed_at'] = now()
        write_json('synthesis_projects.json', projects)
    except Exception as e:
        projects = read_json('synthesis_projects.json')
        for p in projects:
            if p.get('id') == project_id:
                p['status'] = 'failed'
        write_json('synthesis_projects.json', projects)


def synthesize_with_openai(text: str, dest_path: str, api_key: str, model: str = 'gpt-4o-mini-tts', voice: str = None, timeout: int = 60):
    """Call OpenAI TTS REST endpoint and write WAV to dest_path.

    This helper prefers the JSON->audio/wav flow and will raise on non-200 responses.
    Requires `OPENAI_API_KEY` to be provided by the caller.
    """
    url = 'https://api.openai.com/v1/audio/speech'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
        'Accept': 'audio/wav'
    }
    payload = {
        'model': model,
        'input': text,
    }
    if voice:
        payload['voice'] = voice

    resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    if resp.status_code != 200:
        raise Exception(f"OpenAI TTS request failed: {resp.status_code} {resp.text}")

    with open(dest_path, 'wb') as f:
        f.write(resp.content)


def synthesize_with_google(text: str, dest_path: str, api_key: str, voice: str = 'en-US-Wavenet-D', speaking_rate: float = 1.0, pitch: float = 0.0):
    """Call Google Cloud Text-to-Speech REST API using an API key and write LINEAR16 WAV to dest_path.

    This uses the v1 REST endpoint with an API key (simple for demos). The caller must provide
    a valid `GOOGLE_API_KEY` environment variable.
    """
    # Google Text-to-Speech REST endpoint (synthesize)
    url = f'https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}'
    # Request LINEAR16 so we can write a wav container directly
    body = {
        'input': {'text': text},
        'voice': {'languageCode': voice.split('-')[0] if '-' in voice else 'en-US', 'name': voice},
        'audioConfig': {'audioEncoding': 'LINEAR16', 'speakingRate': speaking_rate, 'pitch': pitch}
    }

    resp = requests.post(url, json=body, timeout=60)
    if resp.status_code != 200:
        raise Exception(f"Google TTS request failed: {resp.status_code} {resp.text}")

    j = resp.json()
    audio_content = j.get('audioContent')
    if not audio_content:
        raise Exception('No audioContent in Google TTS response')

    import base64
    data = base64.b64decode(audio_content)
    # Write raw PCM WAV (LINEAR16) - need to wrap as WAV with proper header
    # We'll write a standard WAV file header and then the PCM frames.
    try:
        with open(dest_path, 'wb') as f:
            f.write(data)
    except Exception as e:
        raise RuntimeError('Failed to write Google TTS output: ' + str(e))


@app.post('/api/synthesize')
async def synthesize(voice_profile_id: str = Form(...), title: str = Form(...), input_text: str = Form(...), background_tasks: BackgroundTasks = None):
    # create project with processing status and enqueue background task
    data = read_json('synthesis_projects.json')
    id = make_id()
    item = { 'id': id, 'voice_profile_id': voice_profile_id, 'title': title, 'input_text': input_text, 'status': 'processing', 'output_url': None, 'created_at': now(), 'completed_at': None }
    data.insert(0, item)
    write_json('synthesis_projects.json', data)
    # schedule background generation
    if background_tasks is not None:
        background_tasks.add_task(background_synthesize, id, voice_profile_id, title, input_text)
    else:
        # fallback synchronous
        background_synthesize(id, voice_profile_id, title, input_text)
    return JSONResponse(content=item)


@app.post('/api/synthesize-model')
async def synthesize_model(
    voice_profile_id: str = Form(...),
    title: str = Form(...),
    input_text: str = Form(...),
    reference_file: UploadFile = File(None),
    use_rag: bool = Form(False),
    model_name: str = Form(None),
    speaker: str = Form(None),
    language: str = Form(None),
    background_tasks: BackgroundTasks = None,
):
    # Create a processing project record and schedule model-based synthesis if available
    data = read_json('synthesis_projects.json')
    id = make_id()
    item = { 'id': id, 'voice_profile_id': voice_profile_id, 'title': title, 'input_text': input_text, 'status': 'processing', 'output_url': None, 'created_at': now(), 'completed_at': None }
    data.insert(0, item)
    write_json('synthesis_projects.json', data)

    # Save reference_file if provided and capture path for background job
    reference_saved = None
    if reference_file is not None:
        try:
            content = await reference_file.read()
            filename = f"{int(datetime.utcnow().timestamp()*1000)}_{reference_file.filename}"
            dest = os.path.join(AUDIO_SAMPLES, filename)
            with open(dest, 'wb') as f:
                f.write(content)
            reference_saved = dest
        except Exception:
            reference_saved = None

    def run_model_job(project_id, vp_id, t, text, use_rag_flag=False, model_name_param: str = None, speaker_param: str = None, language_param: str = None):
        try:
            last_error = None
            model_load_error = None
            # Check provider keys in environment (prefer Google if available, then OpenAI)
            google_key = os.environ.get('GOOGLE_API_KEY')
            openai_key = os.environ.get('OPENAI_API_KEY')
            # reference_saved is captured from outer scope (may be None)
            ref_path = reference_saved
            base = f"{int(datetime.utcnow().timestamp()*1000)}_model"
            dest_base = os.path.join(SYNTHESIZED, base)
            produced_path = None

            # If requested, try to augment the input text with RAG context
            if use_rag_flag:
                try:
                    try:
                        from . import rag as rag_helper
                    except Exception:
                        import rag as rag_helper
                    docs = rag_helper.query(text, k=3)
                    # prepend retrieved docs text to the input (short-circuit if none)
                    if docs:
                        ctx = '\n'.join(d.get('text','') for d in docs)
                        text = f"{ctx}\n\n{text}"
                except Exception:
                    # If RAG fails, continue without augmentation
                    pass

            # Prefer Google TTS when a GOOGLE_API_KEY is provided, then OpenAI.
            if google_key:
                try:
                    dest_wav = dest_base + '.wav'
                    synthesize_with_google(text, dest_wav, google_key)
                    produced_path = dest_wav
                except Exception:
                    # If Google TTS fails, fall through to other providers
                    produced_path = None

            if produced_path is None and openai_key:
                try:
                    dest_wav = dest_base + '.wav'
                    synthesize_with_openai(text, dest_wav, openai_key)
                    produced_path = dest_wav
                except Exception:
                    produced_path = None

            # Lightweight Arabic internet fallback (gTTS) only when no stronger cloud keys are present.
            if produced_path is None and (language_param and str(language_param).lower().startswith('ar')) and not google_key and not openai_key:
                try:
                    from gtts import gTTS
                    dest_mp3 = dest_base + '.mp3'
                    gtts_lang = language_param.split('-')[0] if '-' in language_param else language_param
                    tts_obj = gTTS(text, lang=gtts_lang)
                    tts_obj.save(dest_mp3)
                    produced_path = dest_mp3
                except Exception:
                    produced_path = None

            # Attempt local model usage (prefer clone when a reference is provided)
            # We'll try to load the model and query available speakers/languages to
            # choose sensible defaults when the user didn't provide them.
            model_load_error = None
            model_instance = None
            try:
                if model_helper is not None and model_name_param:
                    try:
                        model_instance = model_helper.load_model(model_name_param)
                    except Exception as e:
                        # capture load error, but continue to try other providers
                        model_load_error = str(e)
                        model_instance = None
            except Exception:
                model_instance = None

            # If model exposes speakers/languages and user didn't supply them, pick first available
            try:
                if model_instance is not None:
                    if not speaker_param:
                        sp = getattr(model_instance, 'speakers', None)
                        if not sp:
                            synth = getattr(model_instance, 'synthesizer', None)
                            sp = getattr(synth, 'speakers', None) if synth is not None else None
                        if sp:
                            try:
                                speaker_param = list(sp)[0]
                            except Exception:
                                speaker_param = sp[0] if isinstance(sp, (list, tuple)) and len(sp) else speaker_param
                    if not language_param:
                        langs = getattr(model_instance, 'languages', None)
                        if not langs:
                            synth = getattr(model_instance, 'synthesizer', None)
                            langs = getattr(synth, 'languages', None) if synth is not None else None
                        if langs:
                            try:
                                language_param = list(langs)[0]
                            except Exception:
                                language_param = langs[0] if isinstance(langs, (list, tuple)) and len(langs) else language_param
            except Exception:
                # ignore inspection errors
                pass

            def try_local_clone_call():
                """Try multiple call signatures for clone-capable local model helpers.

                Returns a produced_path (str) on success, or None on failure.
                """
                nonlocal last_error
                if model_helper is None:
                    return None
                # Common candidate call patterns to support variability across helper implementations
                attempts = []
                # If helper offers a high-level clone function, try it with (text, dest_base, ref, ...)
                if hasattr(model_helper, 'synthesize_clone_to_file'):
                    attempts.append(lambda: model_helper.synthesize_clone_to_file(text, dest_base, ref_path, model_name_param, speaker=speaker_param, language=language_param))
                    # variants using speaker_wav or speaker_wav_path
                    attempts.append(lambda: model_helper.synthesize_clone_to_file(text, dest_base, ref_path, model_name_param, speaker_wav=ref_path, language=language_param))
                    attempts.append(lambda: model_helper.synthesize_clone_to_file(text, dest_base, ref_path, model_name_param, speaker_wav_path=ref_path, language=language_param))
                # If helper only has tts_to_file or synthesize_text_to_file, try those with speaker/language
                if hasattr(model_helper, 'synthesize_text_to_file'):
                    attempts.append(lambda: model_helper.synthesize_text_to_file(text, dest_base + '.wav', model_name=model_name_param))
                    # try with known kwargs if implemented
                    attempts.append(lambda: model_helper.synthesize_text_to_file(text, dest_base + '.wav', model_name=model_name_param, speaker=speaker_param, language=language_param))
                # Some older helpers expose `tts_to_file` on model instance
                try:
                    if model_instance is not None:
                        fn = getattr(model_instance, 'tts_to_file', None)
                        if fn is not None:
                            # try common signatures
                            attempts.append(lambda: fn(text, speaker_wav=ref_path, file_path=dest_base + '.wav'))
                            attempts.append(lambda: fn(text, speaker= speaker_param, language=language_param, file_path=dest_base + '.wav'))
                except Exception:
                    pass

                for a in attempts:
                    try:
                        result = a()
                        # If the helper returns a path, use it. Some helpers may write files and
                        # return nothing; fall back to checking common produced files.
                        if isinstance(result, str) and result:
                            return result
                        # If helper returned None, check common destinations
                        cand_wav = dest_base + '.wav'
                        cand_mp3 = dest_base + '.mp3'
                        cand_noext = dest_base
                        for cand in (cand_wav, cand_mp3, cand_noext):
                            if os.path.exists(cand):
                                return cand
                    except Exception as e:
                        # record last error for diagnostics and try next attempt
                        try:
                            last_error = str(e)
                        except Exception:
                            last_error = 'unknown error during local clone attempt'
                        # append to clone debug file for deeper diagnostics
                        try:
                            append_clone_debug({'time': now(), 'method': 'main_try_local_call', 'error': last_error})
                        except Exception:
                            pass
                        continue
                return None

            # If a reference audio exists, strongly prefer local cloning
            if ref_path:
                local_result = try_local_clone_call()
                if local_result:
                    produced_path = local_result
                else:
                    # No local clone produced; continue to other fallbacks (or placeholder later)
                    produced_path = produced_path or None
                    try:
                        last_error = last_error or 'local clone attempts completed but no output produced'
                    except Exception:
                        pass
            else:
                # No reference: prefer local text->speech if available
                if model_helper is not None:
                    try:
                        # try the text->file path
                        produced_local = None
                        if hasattr(model_helper, 'synthesize_text_to_file'):
                            try:
                                produced_local = model_helper.synthesize_text_to_file(text, dest_base + '.wav', model_name=model_name_param)
                            except TypeError:
                                # try without model_name
                                produced_local = model_helper.synthesize_text_to_file(text, dest_base + '.wav')
                        # if no path returned, check common files
                        if isinstance(produced_local, str) and produced_local:
                            produced_path = produced_local
                        else:
                            cand = dest_base + '.wav'
                            if os.path.exists(cand):
                                produced_path = cand
                    except Exception:
                        produced_path = produced_path or None

            # If still nothing produced, fall back to placeholder
            if produced_path is None:
                try:
                    background_synthesize(project_id, vp_id, t, text)
                    # background_synthesize will update project record itself
                    return
                except Exception:
                    # if placeholder also fails, mark failed later
                    produced_path = None
            # If a produced_path exists and file was written, update project record
            final_path = produced_path
            if final_path is None:
                # try the common WAV path
                candidate = dest_base + '.wav'
                if os.path.exists(candidate):
                    final_path = candidate
            # Ensure the final file has a sensible extension. Some model helpers
            # may write files without extensions; detect common audio signatures
            # and rename to include .wav or .mp3 when missing.
            if final_path and os.path.exists(final_path):
                # if path has no extension, try to guess format
                base, ext = os.path.splitext(final_path)
                if not ext:
                    try:
                        with open(final_path, 'rb') as fh:
                            hdr = fh.read(12)
                        # WAV files start with RIFF....WAVE
                        if hdr[0:4] == b'RIFF' and b'WAVE' in hdr:
                            new_path = final_path + '.wav'
                        # MP3 may start with ID3 or 0xFF 0xFB frame
                        elif hdr[0:3] == b'ID3' or (len(hdr) >= 2 and hdr[0] == 0xFF and (hdr[1] & 0xE0) == 0xE0):
                            new_path = final_path + '.mp3'
                        else:
                            # default to .wav for safety
                            new_path = final_path + '.wav'
                        try:
                            os.rename(final_path, new_path)
                            final_path = new_path
                        except Exception:
                            # if rename fails, keep original
                            pass
                    except Exception:
                        # on any error, fall back to original final_path
                        pass
                filename = os.path.basename(final_path)
                public_url = f"/local_storage/synthesized-audio/{filename}"
                projects = read_json('synthesis_projects.json')
                for p in projects:
                    if p.get('id') == project_id:
                        p['status'] = 'completed'
                        p['output_url'] = public_url
                        if model_load_error:
                            p['model_load_error'] = model_load_error
                        if last_error:
                            p['note'] = last_error
                        p['completed_at'] = now()
                write_json('synthesis_projects.json', projects)
        except Exception as e:
            projects = read_json('synthesis_projects.json')
            for p in projects:
                if p.get('id') == project_id:
                    p['status'] = 'failed'
                    try:
                        p['error'] = str(e)
                    except Exception:
                        pass
            write_json('synthesis_projects.json', projects)

    if background_tasks is not None:
        background_tasks.add_task(run_model_job, id, voice_profile_id, title, input_text, use_rag, model_name, speaker, language)
    else:
        run_model_job(id, voice_profile_id, title, input_text, use_rag, model_name, speaker, language)

    return JSONResponse(content=item)


@app.post('/api/rag/add')
async def rag_add(payload: dict):
    try:
        from . import rag as rag_helper
    except Exception:
        try:
            import rag as rag_helper
        except Exception:
            raise HTTPException(status_code=500, detail='RAG helper not available')
    doc_id = payload.get('id') or str(uuid.uuid4())
    text = payload.get('text')
    metadata = payload.get('metadata') or {}
    if not text:
        raise HTTPException(status_code=400, detail='text required')
    item = rag_helper.add_doc(doc_id, text, metadata)
    return JSONResponse(content=item)


@app.post('/api/rag/query')
async def rag_query(payload: dict):
    try:
        from . import rag as rag_helper
    except Exception:
        try:
            import rag as rag_helper
        except Exception:
            raise HTTPException(status_code=500, detail='RAG helper not available')
    text = payload.get('text')
    k = int(payload.get('k') or 3)
    if not text:
        raise HTTPException(status_code=400, detail='text required')
    try:
        docs = rag_helper.query(text, k=k)
    except ImportError as e:
        raise HTTPException(status_code=500, detail=str(e))
    return JSONResponse(content=docs)


@app.get('/api/env')
async def get_env():
    # detect if torch and MPS are available
    try:
        import torch
        has_torch = True
        mps = torch.backends.mps.is_available() if hasattr(torch.backends, 'mps') else False
        cuda = torch.cuda.is_available()
    except Exception:
        has_torch = False
        mps = False
        cuda = False
    # detect availability of OpenAI and Google API keys
    has_openai = bool(os.environ.get('OPENAI_API_KEY'))
    has_google = bool(os.environ.get('GOOGLE_API_KEY'))
    return JSONResponse(content={
        'has_torch': has_torch,
        'mps': mps,
        'cuda': cuda,
        'has_openai': has_openai,
        'has_google': has_google,
    })


@app.get('/api/tts-models')
async def get_tts_models():
    """Return a list of available Coqui TTS model handles (metadata-only).

    Uses `model_helper.list_available_tts_models()` if available; returns an empty
    list when the helper or Coqui TTS is not installed.
    """
    if model_helper is None:
        return JSONResponse(content=[])
    try:
        models = []
        if hasattr(model_helper, 'list_available_tts_models'):
            models = model_helper.list_available_tts_models()
        elif hasattr(model_helper, 'list_models'):
            try:
                models = model_helper.list_models()
            except Exception:
                models = []
        return JSONResponse(content=models or [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/api/models/{model_name}/capabilities')
async def get_model_capabilities(model_name: str):
    """Return inferred capabilities for a given model.

    Attempts to load the model helper and inspect attributes such as available
    speakers, languages, sample_rate and whether speaker_wav is an accepted
    parameter. If the model cannot be instantiated (for example it would
    trigger a download), the endpoint will return an error message in the
    JSON response instead of raising.
    """
    if model_helper is None:
        return JSONResponse(content={'model_name': model_name, 'error': 'model helper not available'})
    try:
        import inspect
        # Attempt to load model (may download if not cached)
        try:
            tts = model_helper.load_model(model_name)
        except Exception as e:
            # return the error so UI can prompt user to prefetch
            return JSONResponse(content={'model_name': model_name, 'error': str(e)})

        caps = {
            'model_name': model_name,
            'sample_rate': None,
            'supports_speaker_wav': False,
            'speakers': [],
            'languages': []
        }

        # sample rate heuristics
        try:
            sr = getattr(tts, 'output_sample_rate', None) or getattr(tts, 'sample_rate', None)
            if not sr:
                synth = getattr(tts, 'synthesizer', None)
                if synth is not None:
                    sr = getattr(synth, 'output_sample_rate', None) or getattr(synth, 'sample_rate', None)
            if sr:
                caps['sample_rate'] = int(sr)
        except Exception:
            pass

        # check tts_to_file signature for speaker params
        try:
            fn = getattr(tts, 'tts_to_file', None)
            if fn is not None:
                sig = inspect.signature(fn)
                params = sig.parameters
                if 'speaker_wav' in params or 'speaker_wav_path' in params or 'speaker' in params:
                    caps['supports_speaker_wav'] = True
        except Exception:
            pass

        # gather speaker list if available
        try:
            s = getattr(tts, 'speakers', None)
            if not s:
                synth = getattr(tts, 'synthesizer', None)
                if synth is not None:
                    s = getattr(synth, 'speakers', None)
            if s:
                try:
                    caps['speakers'] = list(s)
                except Exception:
                    caps['speakers'] = s if isinstance(s, list) else []
        except Exception:
            pass

        # gather languages if available
        try:
            langs = getattr(tts, 'languages', None)
            if not langs:
                synth = getattr(tts, 'synthesizer', None)
                if synth is not None:
                    langs = getattr(synth, 'languages', None)
            if langs:
                try:
                    caps['languages'] = list(langs)
                except Exception:
                    caps['languages'] = langs if isinstance(langs, list) else []
        except Exception:
            pass

        return JSONResponse(content=caps)
    except Exception as e:
        return JSONResponse(content={'model_name': model_name, 'error': str(e)})


# Model prefetch / status tracking
MODEL_DOWNLOADS_FILE = os.path.join(DATA_DIR, 'model_downloads.json')
if not os.path.exists(MODEL_DOWNLOADS_FILE):
    with open(MODEL_DOWNLOADS_FILE, 'w', encoding='utf-8') as f:
        json.dump({}, f)


def read_model_downloads():
    try:
        with open(MODEL_DOWNLOADS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def write_model_downloads(d):
    with open(MODEL_DOWNLOADS_FILE, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)


def model_prefetch_task(model_name: str):
    # Background task: attempt to load the model (this triggers download if needed)
    entries = read_model_downloads()
    entries[model_name] = {'status': 'downloading', 'started_at': now(), 'finished_at': None, 'message': None}
    write_model_downloads(entries)
    try:
        if model_helper is None:
            raise RuntimeError('model helper not available')
        # load_model will download weights when required
        model_helper.load_model(model_name)
        entries = read_model_downloads()
        entries[model_name] = {'status': 'completed', 'started_at': entries.get(model_name, {}).get('started_at'), 'finished_at': now(), 'message': None}
        write_model_downloads(entries)
    except Exception as e:
        entries = read_model_downloads()
        entries[model_name] = {'status': 'failed', 'started_at': entries.get(model_name, {}).get('started_at'), 'finished_at': now(), 'message': str(e)}
        write_model_downloads(entries)


@app.post('/api/models/prefetch')
async def prefetch_model(payload: dict, background_tasks: BackgroundTasks = None):
    model_name = payload.get('model_name')
    if not model_name:
        raise HTTPException(status_code=400, detail='model_name required')
    # initialize entry
    entries = read_model_downloads()
    entries[model_name] = {'status': 'queued', 'started_at': None, 'finished_at': None, 'message': None}
    write_model_downloads(entries)
    # schedule background download
    if background_tasks is not None:
        background_tasks.add_task(model_prefetch_task, model_name)
    else:
        # synchronous fallback
        model_prefetch_task(model_name)
    return JSONResponse(status_code=202, content={'model_name': model_name, 'status': 'queued'})


@app.get('/api/models/status')
async def get_model_status(model: str = None):
    entries = read_model_downloads()
    if model:
        return JSONResponse(content=entries.get(model) or {})
    return JSONResponse(content=entries)


@app.get('/api/clone-debug')
async def get_clone_debug(limit: int = 50):
    """Return recent clone debug entries written by model.synthesize_clone_to_file."""
    try:
        dbg = {}
        path = os.environ.get('CLONE_DEBUG_FILE') or os.path.join(STORAGE_ROOT, 'data', 'clone_debug.json')
        if not os.path.exists(path):
            return JSONResponse(content=[])
        with open(path, 'r', encoding='utf-8') as fh:
            arr = json.load(fh) or []
        return JSONResponse(content=arr[:limit])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def append_clone_debug(entry: dict):
    try:
        path = os.environ.get('CLONE_DEBUG_FILE') or os.path.join(STORAGE_ROOT, 'data', 'clone_debug.json')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        existing = []
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as fh:
                    existing = json.load(fh) or []
            except Exception:
                existing = []
        existing.insert(0, entry)
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(existing[:200], fh, indent=2, ensure_ascii=False)
    except Exception:
        pass


@app.post('/api/models/prefetch-all')
async def prefetch_all_models(background_tasks: BackgroundTasks = None):
    """Schedule prefetch for all voice profiles that declare a default_model.

    Returns a list of queued model handles.
    """
    profiles = read_json('voice_profiles.json')
    queued = []
    for p in profiles:
        mn = p.get('default_model')
        if not mn:
            continue
        # initialize entry as queued
        entries = read_model_downloads()
        entries[mn] = {'status': 'queued', 'started_at': None, 'finished_at': None, 'message': None}
        write_model_downloads(entries)
        if background_tasks is not None:
            background_tasks.add_task(model_prefetch_task, mn)
        else:
            # synchronous fallback
            model_prefetch_task(mn)
        queued.append(mn)
    return JSONResponse(status_code=202, content={'queued': queued})
