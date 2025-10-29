import express from 'express';
import multer from 'multer';
import fs from 'fs';
import path from 'path';
import cors from 'cors';

const app = express();
app.use(cors());
app.use(express.json());

const STORAGE_ROOT = path.resolve(process.cwd(), 'local_storage');
const AUDIO_SAMPLES = path.join(STORAGE_ROOT, 'audio-samples');
const SYNTHESIZED = path.join(STORAGE_ROOT, 'synthesized-audio');
const DATA_DIR = path.join(STORAGE_ROOT, 'data');

const ensureDirs = () => {
  if (!fs.existsSync(STORAGE_ROOT)) fs.mkdirSync(STORAGE_ROOT);
  if (!fs.existsSync(AUDIO_SAMPLES)) fs.mkdirSync(AUDIO_SAMPLES);
  if (!fs.existsSync(SYNTHESIZED)) fs.mkdirSync(SYNTHESIZED);
  if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR);

  const files = {
    'voice_profiles.json': [],
    'audio_samples.json': [],
    'synthesis_projects.json': []
  };

  for (const [name, init] of Object.entries(files)) {
    const full = path.join(DATA_DIR, name);
    if (!fs.existsSync(full)) fs.writeFileSync(full, JSON.stringify(init, null, 2));
  }
};

ensureDirs();

app.use('/local_storage', express.static(STORAGE_ROOT));

const upload = multer({ dest: path.join(STORAGE_ROOT, 'tmp') });

// helper read/write data files
const readJSON = (name) => {
  const p = path.join(DATA_DIR, name);
  return JSON.parse(fs.readFileSync(p, 'utf-8'));
};

const writeJSON = (name, data) => {
  const p = path.join(DATA_DIR, name);
  fs.writeFileSync(p, JSON.stringify(data, null, 2));
};

// Voice profiles
app.get('/api/voice_profiles', (req, res) => {
  const data = readJSON('voice_profiles.json');
  // support ordering/filtering by query params
  const { _order_field, _order_dir } = req.query;
  let out = data;
  if (req.query.id) {
    out = out.filter(p => p.id === String(req.query.id));
  }
  if (_order_field) {
    out = out.sort((a, b) => {
      if (a[_order_field] < b[_order_field]) return _order_dir === 'asc' ? -1 : 1;
      if (a[_order_field] > b[_order_field]) return _order_dir === 'asc' ? 1 : -1;
      return 0;
    });
  }
  res.json(out);
});

app.post('/api/voice_profiles', (req, res) => {
  const { name, description } = req.body;
  if (!name) return res.status(400).json({ error: 'name required' });
  const data = readJSON('voice_profiles.json');
  const id = String(Date.now());
  const item = { id, name, description: description || '', sample_count: 0, created_at: new Date().toISOString(), updated_at: new Date().toISOString() };
  data.unshift(item);
  writeJSON('voice_profiles.json', data);
  res.json(item);
});

app.delete('/api/voice_profiles/:id', (req, res) => {
  const id = req.params.id;
  let data = readJSON('voice_profiles.json');
  data = data.filter(d => d.id !== id);
  writeJSON('voice_profiles.json', data);

  // also remove associated audio samples and synth projects
  let samples = readJSON('audio_samples.json');
  const toRemove = samples.filter(s => s.voice_profile_id === id);
  for (const s of toRemove) {
    try { fs.unlinkSync(path.join(STORAGE_ROOT, s.file_url.replace('/local_storage/', ''))); } catch (e) {}
  }
  samples = samples.filter(s => s.voice_profile_id !== id);
  writeJSON('audio_samples.json', samples);

  let projects = readJSON('synthesis_projects.json');
  projects = projects.filter(p => p.voice_profile_id !== id);
  writeJSON('synthesis_projects.json', projects);

  res.status(204).end();
});

app.put('/api/voice_profiles/:id', (req, res) => {
  const id = req.params.id;
  const data = readJSON('voice_profiles.json');
  const idx = data.findIndex(d => d.id === id);
  if (idx === -1) return res.status(404).json({ error: 'not found' });
  data[idx] = { ...data[idx], ...req.body };
  writeJSON('voice_profiles.json', data);
  res.json(data[idx]);
});

// Audio samples metadata
app.get('/api/audio_samples', (req, res) => {
  let data = readJSON('audio_samples.json');
  if (req.query.voice_profile_id) {
    data = data.filter(d => d.voice_profile_id === String(req.query.voice_profile_id));
  }
  const { _order_field, _order_dir } = req.query;
  if (_order_field) {
    data = data.sort((a, b) => {
      if (a[_order_field] < b[_order_field]) return _order_dir === 'asc' ? -1 : 1;
      if (a[_order_field] > b[_order_field]) return _order_dir === 'asc' ? 1 : -1;
      return 0;
    });
  }
  res.json(data);
});

app.post('/api/audio_samples', (req, res) => {
  const { voice_profile_id, file_name, file_url, duration, file_size } = req.body;
  if (!voice_profile_id || !file_url) return res.status(400).json({ error: 'missing fields' });
  const data = readJSON('audio_samples.json');
  const id = String(Date.now());
  const item = { id, voice_profile_id, file_name, file_url, duration: Number(duration || 0), file_size: Number(file_size || 0), uploaded_at: new Date().toISOString() };
  data.unshift(item);
  writeJSON('audio_samples.json', data);
  res.json(item);
});

app.delete('/api/audio_samples/:id', (req, res) => {
  const id = req.params.id;
  let data = readJSON('audio_samples.json');
  const item = data.find(d => d.id === id);
  if (item) {
    try { fs.unlinkSync(path.join(STORAGE_ROOT, item.file_url.replace('/local_storage/', ''))); } catch (e) {}
  }
  data = data.filter(d => d.id !== id);
  writeJSON('audio_samples.json', data);
  res.status(204).end();
});

// upload endpoints
app.post('/api/upload-sample', upload.single('file'), (req, res) => {
  if (!req.file) return res.status(400).send('file required');
  const originalName = req.file.originalname || req.file.filename;
  const ext = path.extname(originalName) || '.wav';
  const destName = `${Date.now()}_${originalName}`;
  const destPath = path.join(AUDIO_SAMPLES, destName);
  fs.renameSync(req.file.path, destPath);
  const publicUrl = `/local_storage/audio-samples/${destName}`;
  res.json({ publicUrl });
});

app.post('/api/upload-synth', upload.single('file'), (req, res) => {
  if (!req.file) return res.status(400).send('file required');
  const originalName = req.file.originalname || req.file.filename;
  const destName = `${Date.now()}_${originalName}`;
  const destPath = path.join(SYNTHESIZED, destName);
  fs.renameSync(req.file.path, destPath);
  const publicUrl = `/local_storage/synthesized-audio/${destName}`;
  res.json({ publicUrl });
});

app.post('/api/delete-file', (req, res) => {
  const { url } = req.body;
  if (!url) return res.status(400).json({ error: 'url required' });
  try {
    const rel = url.replace('/local_storage/', '');
    const p = path.join(STORAGE_ROOT, rel);
    if (fs.existsSync(p)) fs.unlinkSync(p);
    res.status(204).end();
  } catch (e) {
    res.status(500).json({ error: String(e) });
  }
});

// synthesis projects
app.get('/api/synthesis_projects', (req, res) => {
  let data = readJSON('synthesis_projects.json');
  if (req.query.voice_profile_id) {
    data = data.filter(d => d.voice_profile_id === String(req.query.voice_profile_id));
  }
  const { _order_field, _order_dir } = req.query;
  if (_order_field) {
    data = data.sort((a, b) => {
      if (a[_order_field] < b[_order_field]) return _order_dir === 'asc' ? -1 : 1;
      if (a[_order_field] > b[_order_field]) return _order_dir === 'asc' ? 1 : -1;
      return 0;
    });
  }
  res.json(data);
});

app.post('/api/synthesis_projects', (req, res) => {
  const { voice_profile_id, title, input_text, status, output_url, completed_at } = req.body;
  if (!voice_profile_id || !title) return res.status(400).json({ error: 'missing fields' });
  const data = readJSON('synthesis_projects.json');
  const id = String(Date.now());
  const item = { id, voice_profile_id, title, input_text, status: status || 'completed', output_url: output_url || null, created_at: new Date().toISOString(), completed_at: completed_at || null };
  data.unshift(item);
  writeJSON('synthesis_projects.json', data);
  res.json(item);
});

app.delete('/api/synthesis_projects/:id', (req, res) => {
  const id = req.params.id;
  let data = readJSON('synthesis_projects.json');
  data = data.filter(d => d.id !== id);
  writeJSON('synthesis_projects.json', data);
  res.status(204).end();
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
  console.log(`Local API server running at http://localhost:${PORT}`);
});
