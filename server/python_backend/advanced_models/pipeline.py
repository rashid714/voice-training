"""Advanced-model orchestration: embeddings, vocoders, and conversion fallbacks.

This module provides helper functions to detect available high-quality components
and to orchestrate the best available local pipeline for speaker cloning / voice
conversion.

It prefers (in order):
 - RVC / voice-conversion runtime (if `VOICECLONE_CMD` is configured or a Docker
   RVC container is running and reachable via the CLI wrapper).
 - Embedding + neural vocoder path (Resemblyzer/ECAPA-TDNN for speaker embedding
   + HiFi-GAN for waveform synthesis) if installed and model weights are available.
 - Graceful fallback to pyworld-based spectral-envelope transfer (already present
   in `tools/advanced_local_clone.py`).

The functions here are lightweight wrappers that do not download heavy model
weights automatically. Instead they detect capabilities and provide clear
instructions on the next steps.
"""
from pathlib import Path
import os
import shutil
import json


def has_docker() -> bool:
    return shutil.which('docker') is not None


def has_voiceclone_cmd() -> bool:
    # VOICECLONE_CMD is the template used by the project
    return bool(os.environ.get('VOICECLONE_CMD'))


def has_resemblyzer() -> bool:
    try:
        import resemblyzer  # type: ignore
        return True
    except Exception:
        return False


def has_torch_and_hifigan() -> bool:
    try:
        import torch  # type: ignore
        # we don't enforce a particular HiFi-GAN implementation, but check torch hub
        return True
    except Exception:
        return False


def get_capabilities() -> dict:
    """Return a summary of locally available advanced components."""
    root = Path(__file__).resolve().parent.parent
    caps = {
        'voiceclone_cmd': has_voiceclone_cmd(),
        'docker': has_docker(),
        'resemblyzer': has_resemblyzer(),
        'torch': has_torch_and_hifigan(),
        'rvc_images_present': False,
        'notes': []
    }

    # Quick check for default model folders we expect
    rvc_model_dir = root / 'local_storage' / 'models' / 'rvc'
    if rvc_model_dir.exists() and any(rvc_model_dir.iterdir()):
        caps['rvc_images_present'] = True

    if not caps['resemblyzer']:
        caps['notes'].append('Resemblyzer (speaker embedding) not installed. run: pip install resemblyzer')
    if not caps['torch']:
        caps['notes'].append('PyTorch not installed. install a CPU/GPU build from https://pytorch.org')
    if caps['voiceclone_cmd']:
        caps['notes'].append('VOICECLONE_CMD configured — RVC/voice-conversion CLI available')
    else:
        caps['notes'].append('VOICECLONE_CMD not set; use docker-compose.voiceclone.yml to run an RVC container')

    return caps


def compute_embedding(ref_path: str):
    """Compute a speaker embedding using Resemblyzer if available.

    Returns a numpy vector, or None if unavailable.
    """
    try:
        from resemblyzer import VoiceEncoder, preprocess_wav  # type: ignore
        wav = preprocess_wav(ref_path)
        encoder = VoiceEncoder()
        emb = encoder.embed_utterance(wav)
        return emb
    except Exception as e:
        print('compute_embedding: failed or resemblyzer missing:', e)
        return None


def call_voiceclone_cli(ref_path: str, out_path: str, extra_args: dict = None) -> bool:
    """Call the VOICECLONE_CMD wrapper (tools/voiceclone_cli.sh) if configured.

    Returns True on success. This is the bridge to an RVC runtime.
    """
    import subprocess
    cmd_template = os.environ.get('VOICECLONE_CMD')
    if not cmd_template:
        print('VOICECLONE_CMD not set')
        return False
    # simple substitution
    cmd = cmd_template.replace('{ref}', str(ref_path)).replace('{out}', str(out_path))
    if extra_args:
        for k, v in extra_args.items():
            cmd = cmd.replace('{' + k + '}', str(v))

    wrapper = Path(__file__).resolve().parent / 'tools' / 'voiceclone_cli.sh'
    if wrapper.exists():
        # call the wrapper with the substituted template as first arg
        try:
            res = subprocess.run([str(wrapper), cmd], check=True, capture_output=True, text=True)
            print('voiceclone cli stdout:', res.stdout)
            print('voiceclone cli stderr:', res.stderr)
            return True
        except subprocess.CalledProcessError as e:
            print('voiceclone cli failed:', e.returncode, e.stderr)
            return False
    else:
        # fallback: run the template directly through shell
        try:
            res = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
            print('voiceclone direct stdout:', res.stdout)
            print('voiceclone direct stderr:', res.stderr)
            return True
        except subprocess.CalledProcessError as e:
            print('voiceclone direct failed:', e.returncode, e.stderr)
            return False


def best_local_clone(ref_path: str, tts_path: str, out_dir: str = None) -> dict:
    """Orchestrate the best local cloning approach available.

    Returns a dict with status and produced files list.
    """
    out = {'status': 'not_run', 'files': []}
    root = Path(__file__).resolve().parent.parent
    if out_dir is None:
        out_dir = root / 'local_storage' / 'synthesized-audio'
    else:
        out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) try RVC CLI if available
    if has_voiceclone_cmd():
        candidate = out_dir / (Path(tts_path).stem + '_rvc.wav')
        ok = call_voiceclone_cli(str(ref_path), str(candidate))
        if ok and candidate.exists():
            out['status'] = 'rvc_done'
            out['files'].append(str(candidate))
            return out

    # 2) try embedding + hifigan if available
    emb = None
    if has_resemblyzer():
        emb = compute_embedding(ref_path)
        if emb is not None:
            out['notes'] = 'embedding_computed'
    if has_torch_and_hifigan() and emb is not None:
        # Placeholder: here we'd run a mel-spectrogram conversion + HiFi-GAN vocoder
        # but the exact model & weights are project-specific. We return a guidance
        out['status'] = 'needs_hifigan_models'
        out['notes'] = 'PyTorch present and embedding computed but HiFi-GAN model not wired. See advanced_models/README.md'
        return out

    # 3) fallback to pyworld spectral transfer
    from ..tools.advanced_local_clone import run_transfer
    try:
        run_transfer(Path(ref_path), Path(tts_path), out_dir)
        out['status'] = 'pyworld_done'
        # collect produced files
        for p in out_dir.glob(f"{Path(tts_path).stem}*specmatch*.wav"):
            out['files'].append(str(p))
        return out
    except Exception as e:
        out['status'] = 'failed'
        out['error'] = str(e)
        return out


def save_capabilities(path: str = None):
    caps = get_capabilities()
    if path is None:
        p = Path(__file__).resolve().parent.parent / 'local_storage' / 'data' / 'advanced_caps.json'
    else:
        p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(caps, indent=2))
    return caps


if __name__ == '__main__':
    import pprint
    caps = get_capabilities()
    pprint.pprint(caps)
    print('Saved to local_storage/data/advanced_caps.json')
    save_capabilities()
