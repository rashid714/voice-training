// Lightweight local replacement for Supabase used during local development.
// The app expects a `supabase.from(table)` chainable API that returns a promise
// resolving to `{ data, error }`. We implement the minimal surface the app uses
// and forward requests to a local REST API under `/api` (served by `server/index.js`).

export interface VoiceProfile {
  id: string;
  name: string;
  description: string;
  sample_count: number;
  created_at: string;
  updated_at: string;
  // per-profile preference: the default local TTS model handle to use for this profile
  default_model?: string | null;
  // whether this profile opts into using the local cloning flow by default
  use_local_clone?: boolean;
}

export interface AudioSample {
  id: string;
  voice_profile_id: string;
  file_name: string;
  file_url: string;
  duration: number;
  file_size: number;
  uploaded_at: string;
}

export interface SynthesisProject {
  id: string;
  voice_profile_id: string;
  title: string;
  input_text: string;
  output_url: string | null;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  created_at: string;
  completed_at: string | null;
}

// Point to the local API server started with `npm run start:server`.
export const apiBase = 'http://localhost:3001';

const makeResponse = async (res: Response) => {
  const contentType = res.headers.get('content-type') || '';
  let data = null;
  try {
    if (contentType.includes('application/json')) data = await res.json();
    else data = await res.text();
  } catch (e) {
    data = null;
  }
  if (!res.ok) return { data: null, error: { message: data || res.statusText } };
  return { data, error: null };
};

export const supabase = {
  from: (table: string) => {
    const q: any = {
      _table: table,
      _method: 'get',
      _filters: {},
      _order: null,
      _payload: null,
      _single: false,
      select() { return this; },
      order(field: string, { ascending }: { ascending: boolean }) { this._order = { field, ascending }; return this; },
      eq(field: string, value: any) { this._filters[field] = value; return this; },
      insert(payload: any) { this._method = 'insert'; this._payload = payload; return this; },
      delete() { this._method = 'delete'; return this; },
      update(payload: any) { this._method = 'update'; this._payload = payload; return this; },
      single() { this._single = true; return this; },
      async then(resolve: any, reject: any) {
        try {
          // Build URL
          let url = `${apiBase}/api/${this._table}`;
          const params = new URLSearchParams();
          for (const k of Object.keys(this._filters)) {
            params.append(k, String(this._filters[k]));
          }
          if (this._order) {
            params.append('_order_field', this._order.field);
            params.append('_order_dir', this._order.ascending ? 'asc' : 'desc');
          }

          if (this._method === 'get') {
            if ([...params].length) url += `?${params.toString()}`;
            const res = await fetch(url);
            const out = await makeResponse(res);
            return resolve(out);
          }

          if (this._method === 'insert') {
            const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this._payload) });
            const out = await makeResponse(res);
            return resolve(out);
          }

          if (this._method === 'delete') {
            const id = this._filters['id'];
            const deleteUrl = id ? `${url}/${encodeURIComponent(id)}` : url;
            const res = await fetch(deleteUrl, { method: 'DELETE' });
            const out = await makeResponse(res);
            return resolve(out);
          }

          if (this._method === 'update') {
            const id = this._filters['id'];
            const updateUrl = id ? `${url}/${encodeURIComponent(id)}` : url;
            const res = await fetch(updateUrl, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this._payload) });
            const out = await makeResponse(res);
            return resolve(out);
          }

          // default
          const res = await fetch(url);
          const out = await makeResponse(res);
          return resolve(out);
        } catch (err) {
          return reject({ data: null, error: { message: String(err) } });
        }
      }
    };

  // allow await supabase.from(...)
  q.catch = () => { /* noop - compatibility for thenable */ };
    return q;
  },
  // storage is unused in the local wrapper; `src/lib/storage.ts` will call local upload endpoints directly.
  storage: {}
};
