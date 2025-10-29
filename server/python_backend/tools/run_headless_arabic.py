import sys
from pathlib import Path
import time, os, json

# Ensure the project root is on sys.path so `import main` resolves when this
# script is executed from the `tools/` directory.
backend_dir = Path(__file__).resolve().parents[1]
# Discover the project root by searching upward for a `local_storage` folder so
# this script works regardless of whether the backend lives under `server/` or
# at the workspace root.
cur = Path(__file__).resolve().parent
project_root = None
for p in [cur] + list(cur.parents):
    # Prefer a local_storage that contains audio directories (synthesized-audio or audio-samples)
    ls = p / 'local_storage'
    if (ls / 'synthesized-audio').exists() or (ls / 'audio-samples').exists():
        project_root = p
        break
if project_root is None:
    # best-effort fallback: assume the workspace root is three levels up
    project_root = Path(__file__).resolve().parents[3]

# Make sure the backend directory is on sys.path so `import main` resolves.
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
import main

client = TestClient(main.app)

# pick first voice profile if present
profiles_file = project_root / 'local_storage' / 'data' / 'voice_profiles.json'
vp_id = None
if profiles_file.exists():
    try:
        arr = json.load(open(profiles_file, 'r', encoding='utf-8'))
        if arr:
            vp_id = arr[0].get('id')
    except Exception:
        vp_id = None
if not vp_id:
    vp_id = 'default-profile'

text = '''أَعُوذُ بِاللَّهِ مِنَ الشَّيْطَانِ الرَّجِيمِ
بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ
الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ
الرَّحْمَٰنِ الرَّحِيمَ
مَالِكِ يَوْمِ الدِّينِ
إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ
اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ
صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ'''

ref_path = project_root / 'local_storage' / 'audio-samples' / 'sample1.wav'
if not ref_path.exists():
    ref_path = project_root / 'local_storage' / 'synthesized-audio' / '1761592659419_model.mp3'

print('Using reference:', ref_path)
with open(ref_path, 'rb') as f:
    files = {'reference_file': (ref_path.name, f, 'audio/wav')}
    data = {'voice_profile_id': vp_id, 'title': 'Arabic clone test', 'input_text': text, 'language': 'ar'}
    resp = client.post('/api/synthesize-model', data=data, files=files)
    print('synthesize-model status', resp.status_code)
    try:
        proj = resp.json()
    except Exception:
        print('Bad JSON response:', resp.text)
        raise SystemExit(1)
    print('project:', proj)
    project_id = proj.get('id')

# poll for completion
start = time.time()
out_url = None
while time.time() - start < 180:
    r = client.get('/api/synthesis_projects')
    arr = r.json()
    p = next((x for x in arr if x.get('id') == project_id), None)
    if p:
        print('project status:', p.get('status'))
        if p.get('status') == 'completed':
            out_url = p.get('output_url')
            break
        if p.get('status') == 'failed':
            print('project failed, note:', p.get('note') or p.get('error'))
            break
    time.sleep(1)

print('output_url:', out_url)
if out_url:
    fetch = client.get(out_url)
    print('fetch status', fetch.status_code, 'bytes', len(fetch.content))
    # write to a test file to inspect
    out_path = project_root / 'local_storage' / 'synthesized-audio' / ('headless_arabic_result' + os.path.splitext(out_url)[1])
    with open(out_path, 'wb') as of:
        of.write(fetch.content)
    print('WROTE', out_path)
else:
    print('No output produced; fetching clone-debug...')
    dbg = client.get('/api/clone-debug')
    try:
        dbgj = dbg.json()
        print('clone-debug entries:', len(dbgj))
        if dbgj:
            print(dbgj[0])
    except Exception:
        print('Failed to fetch clone-debug', dbg.text)
