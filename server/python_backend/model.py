"""
Model loader and inference helper that integrates Coqui TTS if available.
If Coqui TTS is not installed, functions will raise ImportError with guidance.
"""
import os
from typing import Optional
import json
"""
Model loader and inference helper that integrates Coqui TTS if available.
If Coqui TTS is not installed, functions will raise ImportError with guidance.
"""
import os
from typing import Optional
import json
from datetime import datetime

MODEL_HANDLE = None
TTS = None


def load_model(model_name: Optional[str] = None):
    """Lazily load Coqui TTS model. If model_name is None, use a sensible default.
    Returns a TTS instance with .tts_to_file(text, file_path) capability.
    """
    global MODEL_HANDLE, TTS
    if MODEL_HANDLE is not None:
        return MODEL_HANDLE

    try:
        # Importing here so module import doesn't require heavy deps
        from TTS.api import TTS as _TTS
        TTS = _TTS
    except Exception as e:
        raise ImportError(
            "Coqui TTS is not installed. Install it with `pip install TTS` and follow the Coqui TTS docs: https://github.com/coqui-ai/TTS"
        ) from e

    # choose a default multi-lingual model if available; keep it configurable
    chosen = model_name or 'tts_models/multilingual/multi-dataset/your_tts'
    try:
        MODEL_HANDLE = TTS(chosen)
    except Exception:
        # Fallback to model list discovery. Different TTS versions expose listing in
        # different ways (classmethod, instance method, or module-level function).
        models = []
        try:
            # Try class-level call first
            lm = getattr(TTS, 'list_models', None)
            if callable(lm):
                try:
                    models = lm()
                except TypeError:
                    # list_models may be an instance method requiring self; try via instance
                    try:
                        temp = TTS()
                        models = getattr(temp, 'list_models')()
                    except Exception:
                        models = []
            # If still empty, try module-level helper
            if not models:
                try:
                    import TTS as _TTS_mod
                    mod_lm = getattr(_TTS_mod, 'list_models', None)
                    if callable(mod_lm):
                        models = mod_lm()
                except Exception:
                    models = []
        except Exception:
            models = []

        if not models:
            raise RuntimeError(
                'Could not discover any Coqui TTS models via TTS.list_models(); '
                'please provide a `model_name` or ensure Coqui TTS is installed correctly.'
            )

        first = models[0]
        try:
            MODEL_HANDLE = TTS(first)
        except Exception as e:
            raise RuntimeError(f'Failed to instantiate discovered TTS model "{first}": {e}')

    return MODEL_HANDLE


def synthesize_text_to_file(text: str, dest_path: str, model_name: Optional[str] = None) -> str:
    """Synthesize text using loaded model and write to dest_path (wav or mp3). Returns dest_path."""
    tts = load_model(model_name)
    # Coqui TTS TTS class provides tts_to_file
    try:
        tts.tts_to_file(text=text, file_path=dest_path)
        return dest_path
    except AttributeError:
        # some models expose different interfaces
        wav = tts.tts(text)
        # wav is numpy array; write to file using soundfile if available
        try:
            import soundfile as sf
            sf.write(dest_path, wav, samplerate=tts.synthesizer.output_sample_rate)
            return dest_path
        except Exception as e:
            raise RuntimeError('Failed to write synthesized audio to file: ' + str(e))


def synthesize_clone_to_file(text: str, dest_path: str, ref_audio_path: Optional[str] = None, model_name: Optional[str] = None, speaker: Optional[str] = None, language: Optional[str] = None) -> str:
    """Produce a voice-cloned audio file using a reference audio sample.

    Strategy:
    - If a VOICECLONE_CMD environment variable is set, use it as a CLI command template. The template may contain
      placeholders: {ref}, {out}, {text}, {speaker}. Example:
        VOICECLONE_CMD="python /opt/rvc/infer.py --ref {ref} --out {out} --text '{text}'"
    - Otherwise, if Coqui TTS is available and no ref is provided, use Coqui TTS.
    - Otherwise raise ImportError with guidance on installing an RVC/YourTTS toolkit or configuring VOICECLONE_CMD.
    """
    # First, try CLI wrapper specified by VOICECLONE_CMD for flexibility
    cmd_template = os.environ.get('VOICECLONE_CMD')

    # debug log file (inside project local_storage by default). Allow override via env var
    # Compute project base dir (server/python_backend -> ../..)
    try:
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    except Exception:
        BASE_DIR = os.getcwd()
    CLONE_DEBUG_FILE = os.environ.get('CLONE_DEBUG_FILE') or os.path.join(BASE_DIR, 'local_storage', 'data', 'clone_debug.json')
    def append_debug(entry: dict):
        try:
            os.makedirs(os.path.dirname(CLONE_DEBUG_FILE), exist_ok=True)
            existing = []
            if os.path.exists(CLONE_DEBUG_FILE):
                try:
                    with open(CLONE_DEBUG_FILE, 'r', encoding='utf-8') as fh:
                        existing = json.load(fh) or []
                except Exception:
                    existing = []
            existing.insert(0, entry)
            with open(CLONE_DEBUG_FILE, 'w', encoding='utf-8') as fh:
                json.dump(existing[:200], fh, indent=2, ensure_ascii=False)
        except Exception:
            # best-effort only
            pass
    if cmd_template:
        if not ref_audio_path:
            raise ValueError('VOICECLONE_CMD requires a reference audio; provide ref_audio_path')
        # Safely format command (simple templating replacement)
        safe_text = text.replace('"', '\\"')
        cmd = cmd_template.replace('{ref}', ref_audio_path).replace('{out}', dest_path).replace('{text}', safe_text).replace('{speaker}', speaker or '')

        # Prepare log location for CLI run
        try:
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        except Exception:
            BASE_DIR = os.getcwd()
        LOG_DIR = os.environ.get('VOICECLONE_LOG_DIR') or os.path.join(BASE_DIR, 'local_storage', 'data', 'voiceclone-logs')
        os.makedirs(LOG_DIR, exist_ok=True)
        log_file = os.path.join(LOG_DIR, datetime.utcnow().strftime('%Y%m%dT%H%M%SZ-') + os.path.basename(dest_path) + '.log')

        import subprocess
        timeout_seconds = int(os.environ.get('VOICECLONE_CMD_TIMEOUT', '120'))
        try:
            # Run in shell to allow docker/run templates. Capture output.
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout_seconds)
            # Write logs
            try:
                with open(log_file, 'w', encoding='utf-8') as fh:
                    fh.write('COMMAND: ' + cmd + "\n\n")
                    fh.write('RETURN CODE: ' + str(proc.returncode) + "\n\n")
                    fh.write('STDOUT:\n')
                    fh.write(proc.stdout or '')
                    fh.write('\n\nSTDERR:\n')
                    fh.write(proc.stderr or '')
            except Exception:
                pass

            if proc.returncode == 0 and os.path.exists(dest_path):
                append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'VOICECLONE_CMD', 'cmd': cmd, 'result': 'ok', 'out': dest_path, 'log': log_file})
                return dest_path

            # record failure and bubble up
            append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'VOICECLONE_CMD', 'cmd': cmd, 'returncode': proc.returncode, 'log': log_file, 'stdout': proc.stdout[:4000] if proc.stdout else '', 'stderr': proc.stderr[:4000] if proc.stderr else ''})
            raise RuntimeError(f'VOICECLONE_CMD failed (rc={proc.returncode}); see log: {log_file}')
        except subprocess.TimeoutExpired as te:
            # write timeout to log
            try:
                with open(log_file, 'a', encoding='utf-8') as fh:
                    fh.write('\n\nTIMEOUT: ' + str(te))
            except Exception:
                pass
            append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'VOICECLONE_CMD', 'cmd': cmd, 'error': 'timeout', 'log': log_file})
            raise RuntimeError('VOICECLONE_CMD timed out')

    # Next, if no CLI wrapper, try Coqui TTS when no ref is provided
    # If a reference audio is provided, try to use Coqui TTS's speaker_wav or speaker embedding
    if ref_audio_path is not None:
        try:
            # attempt to load or reuse a TTS model and pass speaker_wav
            tts = load_model(model_name)

            # If the model exposes a speaker list and the caller didn't supply a speaker,
            # pick the first available speaker as a default to avoid 'multi-speaker' errors.
            try:
                if not speaker:
                    sp = getattr(tts, 'speakers', None)
                    if not sp:
                        synth = getattr(tts, 'synthesizer', None)
                        sp = getattr(synth, 'speakers', None) if synth is not None else None
                    if sp:
                        try:
                            speaker = list(sp)[0]
                            append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'default_speaker', 'speaker': speaker})
                        except Exception:
                            pass
            except Exception:
                pass

            # If caller requested a specific language, check whether the loaded model
            # advertises supported languages and avoid calling Coqui if the language
            # isn't present (this avoids repeated multi-lingual errors for unsupported languages).
            try:
                available_langs = None
                # common attributes where models store supported languages
                available_langs = getattr(tts, 'languages', None) or getattr(getattr(tts, 'synthesizer', None), 'languages', None) or getattr(getattr(tts, 'synthesizer', None), 'supported_languages', None)
                if available_langs:
                    # normalize to a set of lower-case language keys/ids
                    try:
                        langs = set()
                        if isinstance(available_langs, dict):
                            langs.update([str(k).lower() for k in available_langs.keys()])
                        elif isinstance(available_langs, (list, tuple, set)):
                            langs.update([str(x).lower() for x in available_langs])
                        else:
                            # fallback: try to iterate
                            for x in available_langs:
                                langs.add(str(x).lower())
                    except Exception:
                        langs = set()

                    if language:
                        lang_norm = str(language).lower()
                        # check both full tag and primary subtag (e.g., 'ar' from 'ar-sa')
                        primary = lang_norm.split('-')[0]
                        if langs and primary not in langs and lang_norm not in langs:
                            append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'language_not_supported', 'requested': language, 'available': list(langs)})
                            # raise to jump to outer exception handling and continue to fallback (gTTS etc.)
                            raise RuntimeError(f"Model languages {sorted(list(langs))} do not include requested language: {language}")
            except Exception:
                # if anything goes wrong in detection, continue and try normal call path
                pass

            # determine model expected sample rate (try several attributes)
            target_sr = None
            try:
                target_sr = int(getattr(tts, 'output_sample_rate', None) or getattr(tts, 'sample_rate', None) or getattr(getattr(tts, 'synthesizer', None), 'output_sample_rate', None) or getattr(getattr(tts, 'synthesizer', None), 'sample_rate', None))
            except Exception:
                target_sr = None

            proc_ref = ref_audio_path
            # If we know a target sample rate, resample the ref so it's compatible
            if target_sr:
                try:
                    # lazy import heavy deps only when needed
                    import librosa
                    import soundfile as sf
                    y, sr = librosa.load(ref_audio_path, sr=None, mono=True)
                    if sr != target_sr:
                        y = librosa.resample(y, orig_sr=sr, target_sr=target_sr)
                        proc_ref = os.path.splitext(ref_audio_path)[0] + f'_sr{target_sr}.wav'
                        sf.write(proc_ref, y, samplerate=target_sr, subtype='PCM_16')
                    else:
                        # ensure WAV container with PCM_16
                        proc_ref = os.path.splitext(ref_audio_path)[0] + f'_sr{sr}.wav'
                        sf.write(proc_ref, y, samplerate=sr, subtype='PCM_16')
                except Exception:
                    # if resampling fails, fall back to original file
                    proc_ref = ref_audio_path
                # Attempt to compute a speaker embedding when supported by the model.
                # Some models prefer a speaker embedding (numpy array) instead of a raw
                # speaker_wav path. We'll try common helper methods exposed on the
                # Coqui TTS object or its subcomponents.
                speaker_embedding = None
                try:
                    # Try common convenience methods
                    # 1) tts.get_speaker_embedding(path_or_audio)
                    if hasattr(tts, 'get_speaker_embedding') and proc_ref:
                        try:
                            speaker_embedding = tts.get_speaker_embedding(proc_ref)
                        except Exception:
                            speaker_embedding = None
                    # 2) tts.speaker_encoder.encode(path_or_audio) or .embed_utterance
                    if speaker_embedding is None and hasattr(tts, 'speaker_encoder'):
                        enc = getattr(tts, 'speaker_encoder')
                        if hasattr(enc, 'encode'):
                            try:
                                speaker_embedding = enc.encode(proc_ref)
                            except Exception:
                                speaker_embedding = None
                        elif hasattr(enc, 'embed_utterance'):
                            try:
                                speaker_embedding = enc.embed_utterance(proc_ref)
                            except Exception:
                                speaker_embedding = None
                    # 3) some models expose a util method on the synthesizer
                    if speaker_embedding is None:
                        synth = getattr(tts, 'synthesizer', None)
                        if synth:
                            if hasattr(synth, 'get_speaker_embedding'):
                                try:
                                    speaker_embedding = synth.get_speaker_embedding(proc_ref)
                                except Exception:
                                    speaker_embedding = None
                except Exception:
                    speaker_embedding = None

            # Build kwargs dynamically: prefer speaker_wav plus optional speaker/language
            kwargs = {}
            if proc_ref:
                # common names used by different TTS versions
                kwargs['speaker_wav'] = proc_ref
            if speaker:
                # some models accept `speaker` (id) or `speaker_name`
                kwargs['speaker'] = speaker
            if language:
                kwargs['language'] = language
            # Try calling tts_to_file with the assembled kwargs. Some versions may
            # not accept unknown kwargs; try progressively by removing keys.
            tried = []
            try_order = ['speaker_wav', 'speaker', 'language']
            # helper to attempt call with current kwargs
            def attempt_call(current_kwargs):
                try:
                    # record attempt
                    append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_attempt', 'kwargs': list(current_kwargs.keys()), 'dest': dest_path})
                    # If a speaker_embedding was computed above, try to include it
                    # under common param names as well (speaker_embedding, speaker_embeddings)
                    if speaker_embedding is not None:
                        # prefer singular form first
                        current_kwargs_with_emb = dict(current_kwargs)
                        current_kwargs_with_emb['speaker_embedding'] = speaker_embedding
                        try:
                            tts.tts_to_file(text=text, file_path=dest_path, **current_kwargs_with_emb)
                            append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_success', 'used': 'speaker_embedding'})
                            return True
                        except TypeError:
                            # try plural name
                            current_kwargs_with_emb2 = dict(current_kwargs)
                            current_kwargs_with_emb2['speaker_embeddings'] = [speaker_embedding]
                            try:
                                tts.tts_to_file(text=text, file_path=dest_path, **current_kwargs_with_emb2)
                                append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_success', 'used': 'speaker_embeddings'})
                                return True
                            except TypeError:
                                # fallthrough and try without embedding
                                pass
                    tts.tts_to_file(text=text, file_path=dest_path, **current_kwargs)
                    append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_success', 'used': 'kwargs'})
                    return True
                except TypeError as te:
                    append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_typeerror', 'error': str(te)})
                    return False
                except Exception as e:
                    # other errors: attempt recovery for common missing-parameter errors
                    append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_exception', 'error': str(e)})
                    err = str(e).lower()
                    try:
                        if ('multi-speaker' in err or 'no `speaker' in err or 'no speaker' in err) and tts is not None:
                            # try to inspect speakers and retry with a default speaker
                            sp = getattr(tts, 'speakers', None)
                            if not sp:
                                synth = getattr(tts, 'synthesizer', None)
                                sp = getattr(synth, 'speakers', None) if synth is not None else None
                            if sp:
                                try:
                                    default_sp = list(sp)[0]
                                    append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'retry_with_default_speaker', 'speaker': default_sp})
                                    # try with speaker injected
                                    try:
                                        new_kwargs = dict(current_kwargs)
                                        new_kwargs['speaker'] = default_sp
                                        tts.tts_to_file(text=text, file_path=dest_path, **new_kwargs)
                                        append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'tts_to_file_success', 'used': 'retry_default_speaker'})
                                        return True
                                    except Exception as e2:
                                        append_debug({'time': datetime.utcnow().isoformat() + 'Z', 'method': 'retry_failed', 'error': str(e2)})
                                except Exception:
                                    pass
                    except Exception:
                        pass
                    return False

            # Try full kwargs first
            if attempt_call(kwargs):
                # cleanup temporary proc_ref if we created one
                try:
                    if proc_ref and proc_ref != ref_audio_path and proc_ref.endswith(f'_sr{target_sr}.wav'):
                        try:
                            os.remove(proc_ref)
                        except Exception:
                            pass
                except Exception:
                    pass
                return dest_path

            # If failed, try variants by removing one key at a time
            # Build list of present keys
            present = [k for k in ('speaker_wav', 'speaker', 'language') if k in kwargs]
            for i in range(len(present)):
                # remove each key in turn and try
                for rem in present:
                    cur = {k: v for k, v in kwargs.items() if k != rem}
                    if attempt_call(cur):
                        try:
                            if proc_ref and proc_ref != ref_audio_path and proc_ref.endswith(f'_sr{target_sr}.wav'):
                                try:
                                    os.remove(proc_ref)
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        return dest_path
                    # also try single-key calls
                for k in present:
                    if attempt_call({k: kwargs[k]}):
                        try:
                            if proc_ref and proc_ref != ref_audio_path and proc_ref.endswith(f'_sr{target_sr}.wav'):
                                try:
                                    os.remove(proc_ref)
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        return dest_path
            # if all attempts failed, try to cleanup proc_ref
            try:
                if proc_ref and proc_ref != ref_audio_path and proc_ref.endswith(f'_sr{target_sr}.wav'):
                    try:
                        os.remove(proc_ref)
                    except Exception:
                        pass
            except Exception:
                pass
        except ImportError:
            # Coqui not installed; continue to fallback
            pass
        except Exception:
            # If any other error occurs, continue to other fallbacks
            pass

    # Next, if no CLI wrapper, try Coqui TTS when no ref is provided or previous attempt failed
    if ref_audio_path is None:
        try:
            return synthesize_text_to_file(text, dest_path, model_name=model_name)
        except ImportError:
            pass

    # If we reach here, try a lightweight fallback using gTTS (requires internet but no API key).
    # gTTS will produce an MP3 file. If dest_path has no extension, we'll append .mp3 and return that path.
    try:
        from gtts import gTTS
        # Determine output path
        out_path = dest_path
        # If dest_path looks like a base (no extension), make it .mp3
        if not os.path.splitext(dest_path)[1]:
            out_path = dest_path + '.mp3'
        # If dest_path has .wav extension, we'll save an MP3 alongside and return MP3 path (main app accepts any audio)
        if os.path.splitext(dest_path)[1].lower() == '.wav':
            out_path = dest_path[:-4] + '.mp3'

        # pass language to gTTS when available (use first two letters of provided language)
        gtts_lang = None
        if language:
            try:
                gtts_lang = language.split('-')[0]
            except Exception:
                gtts_lang = language
        tts = gTTS(text, lang=gtts_lang) if gtts_lang else gTTS(text)
        tts.save(out_path)
        return out_path
    except Exception:
        # Fall through to original guidance if gTTS not available or fails
        pass

    # If we reach here, no suitable cloning/runtime is configured
    raise ImportError(
        'No local voice-cloning runtime found. Either set VOICECLONE_CMD to a CLI command that generates a file using a reference audio, or install a cloning toolkit (e.g., RVC or a speaker-adaptive TTS) and update model.py.\n'
        'Example VOICECLONE_CMD: "python /path/to/rvc/infer.py --ref {ref} --out {out} --text \"{text}\""\n'
        'For RVC: follow https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI or your chosen repo to install and create an inference script.'
    )


def list_available_tts_models() -> list:
    """Return a list of available Coqui TTS model handles without instantiating a model.

    This function attempts multiple discovery APIs across TTS versions:
    - classmethod `TTS.list_models()`
    - instance method `TTS().list_models()`
    - module-level `TTS.list_models()`

    It returns a list of strings (model handles). It does not download model weights.
    """
    try:
        from TTS.api import TTS as _TTS
    except Exception:
        # Coqui TTS is not installed
        return []

    models = []
    # Try class-level
    lm = getattr(_TTS, 'list_models', None)
    if callable(lm):
        try:
            models = lm()
        except TypeError:
            # Might be instance-bound
            try:
                inst = _TTS()
                inst_lm = getattr(inst, 'list_models', None)
                if callable(inst_lm):
                    models = inst_lm()
            except Exception:
                models = []

    # Module-level fallback
    if not models:
        try:
            import TTS as _TTS_mod
            mod_lm = getattr(_TTS_mod, 'list_models', None)
            if callable(mod_lm):
                models = mod_lm()
        except Exception:
            models = []

    # If models is a ModelManager-like object, call its list_models/list_tts_models
    try:
        if models is not None and not isinstance(models, (list, tuple)):
            # has method list_models or list_tts_models
            if hasattr(models, 'list_models') and callable(getattr(models, 'list_models')):
                try:
                    models = models.list_models()
                except Exception:
                    pass
            elif hasattr(models, 'list_tts_models') and callable(getattr(models, 'list_tts_models')):
                try:
                    models = models.list_tts_models()
                except Exception:
                    pass
    except Exception:
        pass

    # Ensure we return a list
    if models is None:
        return []
    if isinstance(models, (list, tuple)):
        return list(models)
    # If models is a dict-like
    try:
        return list(models)
    except Exception:
        try:
            md = getattr(models, 'models_dict', None)
            if md:
                return list(md.keys())
        except Exception:
            pass
    return []


if __name__ == '__main__':
    print('Model helper module. Import load_model/synthesize_text_to_file in your server.')
