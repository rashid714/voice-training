import { useState } from 'react';
import { Sparkles, Loader2 } from 'lucide-react';
import { VoiceProfile } from '../lib/supabase';
import AudioPlayer from './AudioPlayer';
import { useEffect } from 'react';

type Provider = 'google' | 'openai' | 'local';

interface SynthesisStudioProps {
  voiceProfile: VoiceProfile;
  onProjectCreated?: () => void;
}

export default function SynthesisStudio({ voiceProfile, onProjectCreated }: SynthesisStudioProps) {
  const [title, setTitle] = useState('');
  const [inputText, setInputText] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedAudioUrl, setGeneratedAudioUrl] = useState<string | null>(null);
  const [currentProjectTitle, setCurrentProjectTitle] = useState<string>('');
  const [provider, setProvider] = useState<Provider>('google');
  const [referenceFile, setReferenceFile] = useState<File | null>(null);
  const [ttsModels, setTtsModels] = useState<string[]>([]);
  const [selectedModel, setSelectedModel] = useState<string | null>(null);
  const [modelCaps, setModelCaps] = useState<any>(null);
  const [selectedSpeaker, setSelectedSpeaker] = useState<string | null>(null);
  const [selectedLanguage, setSelectedLanguage] = useState<string | null>(null);
  const [prefetching, setPrefetching] = useState(false);
  const [prefetchStatus, setPrefetchStatus] = useState<string | null>(null);
  const [, setPollingProjectId] = useState<string | null>(null);
  const [envStatus, setEnvStatus] = useState<{ has_google?: boolean; has_openai?: boolean; has_torch?: boolean }>({});

  const handleGenerate = async () => {
    if (!inputText.trim() || !title.trim()) {
      alert('Please enter both a title and text to synthesize');
      return;
    }

    setIsGenerating(true);
    setGeneratedAudioUrl(null);

    try {
      // Build form data for server-side synthesis
      const fd = new FormData();
      fd.append('voice_profile_id', voiceProfile.id);
      fd.append('title', title.trim());
      fd.append('input_text', inputText.trim());
      if (referenceFile) fd.append('reference_file', referenceFile, referenceFile.name);
      // include selected local model when using local provider
      if (provider === 'local' && selectedModel) {
        fd.append('model_name', selectedModel);
        if (selectedSpeaker) fd.append('speaker', selectedSpeaker);
        if (selectedLanguage) fd.append('language', selectedLanguage);
      }

  // include the checkbox value for use_rag explicitly
  const useRagEl = document.getElementById('use_rag') as HTMLInputElement | null;
  if (useRagEl && useRagEl.checked) fd.append('use_rag', 'true');

  const res = await fetch('/api/synthesize-model', { method: 'POST', body: fd });
      if (!res.ok) {
        const txt = await res.text();
        console.error('Synthesis request failed:', txt);
        alert('Synthesis request failed: ' + txt);
        setIsGenerating(false);
        return;
      }

      const project = await res.json();
      // Poll for completion
      setPollingProjectId(project.id);
      pollProject(project.id);
    } catch (error) {
      console.error('Error creating synthesis project:', error);
      alert('Failed to create synthesis project');
      setIsGenerating(false);
    }
  };

  // Fetch model capabilities when selectedModel changes
  useEffect(() => {
    let mounted = true;
    const fetchCaps = async () => {
      if (!selectedModel) {
        setModelCaps(null);
        setSelectedSpeaker(null);
        setSelectedLanguage(null);
        return;
      }
      try {
        const safeName = encodeURIComponent(selectedModel);
        const r = await fetch(`/api/models/${safeName}/capabilities`);
        if (!r.ok) {
          setModelCaps(null);
          return;
        }
        const j = await r.json();
        if (!mounted) return;
        setModelCaps(j);
        // auto-select a speaker/language when options exist
        if (Array.isArray(j.speakers) && j.speakers.length > 0) setSelectedSpeaker(j.speakers[0]);
        if (Array.isArray(j.languages) && j.languages.length > 0) setSelectedLanguage(j.languages[0]);
      } catch (e) {
        setModelCaps(null);
      }
    };
    fetchCaps();
    return () => { mounted = false; };
  }, [selectedModel]);

  const pollProject = async (projectId: string) => {
    try {
      const interval = 1500;
      const maxAttempts = 60; // ~90s
      let attempts = 0;
      while (attempts < maxAttempts) {
        const r = await fetch(`/api/synthesis_projects`);
        if (!r.ok) throw new Error('Failed to fetch projects');
        const list = await r.json();
        const p = list.find((x: any) => x.id === projectId);
        if (p) {
          if (p.status === 'completed') {
            setGeneratedAudioUrl(p.output_url);
            setCurrentProjectTitle(p.title || title.trim());
            setTitle('');
            setInputText('');
            if (onProjectCreated) onProjectCreated();
            setIsGenerating(false);
            setPollingProjectId(null);
            return;
          }
          if (p.status === 'failed') {
            alert('Synthesis failed');
            setIsGenerating(false);
            setPollingProjectId(null);
            return;
          }
        }
        attempts++;
        await new Promise((r) => setTimeout(r, interval));
      }
      alert('Synthesis timed out');
      setIsGenerating(false);
      setPollingProjectId(null);
    } catch (e) {
      console.error('Polling error:', e);
      setIsGenerating(false);
      setPollingProjectId(null);
    }
  };

  useEffect(() => {
    let mounted = true;
    const fetchEnv = async () => {
      try {
        const r = await fetch('/api/env');
        if (!r.ok) return;
        const j = await r.json();
        if (mounted) setEnvStatus(j);
        // auto-select available provider if current unavailable
        if (mounted) {
          if (provider === 'google' && !j.has_google && j.has_openai) setProvider('openai');
          if ((provider === 'google' || provider === 'openai') && !j.has_google && !j.has_openai && j.has_torch) setProvider('local');
        }
        // fetch available local TTS models (if any)
        try {
          const rm = await fetch('/api/tts-models');
          if (rm.ok) {
            const mm = await rm.json();
            if (mounted) {
              setTtsModels(Array.isArray(mm) ? mm : []);
              if (!selectedModel && Array.isArray(mm) && mm.length > 0) setSelectedModel(mm[0]);
            }
          }
        } catch (e) {
          // ignore model fetch errors
        }
      } catch (e) {
        // ignore
      }
    };
    fetchEnv();
    const t = setInterval(fetchEnv, 5000);
    return () => { mounted = false; clearInterval(t); };
  }, [provider]);

  // If the voice profile opts into local cloning by default, honor that and hide the provider selector
  useEffect(() => {
    try {
      if ((voiceProfile as any)?.use_local_clone) {
        setProvider('local');
        // also pre-select profile default model if available
        const pm = (voiceProfile as any).default_model;
        if (pm) setSelectedModel(pm);
      }
    } catch (e) {
      // ignore
    }
  }, [voiceProfile]);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
  <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-blue-500 to-indigo-500 rounded-lg">
            <Sparkles size={24} className="text-white" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900">Synthesis Studio</h2>
        </div>
        <div className="flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-700 rounded-lg border border-blue-200">
          <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
          <span className="text-sm font-medium">{voiceProfile.name}</span>
        </div>
      </div>

      <div className="space-y-4">
        <div>
          <label htmlFor="provider" className="block text-sm font-medium text-gray-700 mb-2">Provider</label>
          <div className="flex gap-2 items-center">
            <select id="provider" value={provider} onChange={(e) => setProvider(e.target.value as Provider)} className="w-full px-4 py-2 border border-gray-300 rounded-lg">
              <option value="google">Google TTS</option>
              <option value="openai">OpenAI TTS</option>
              <option value="local">Local Clone (requires model)</option>
            </select>
            <div className="text-xs text-gray-500">
              <span className="mr-2">Status:</span>
              <span className="px-2 py-1 bg-green-50 text-green-700 rounded">Google: {envStatus.has_google ? 'OK' : '—'}</span>
              <span className="ml-2 px-2 py-1 bg-green-50 text-green-700 rounded">OpenAI: {envStatus.has_openai ? 'OK' : '—'}</span>
              <span className="ml-2 px-2 py-1 bg-green-50 text-green-700 rounded">Local: {envStatus.has_torch ? 'Ready' : '—'}</span>
            </div>
          </div>
        </div>

        <div>
          <label htmlFor="reference" className="block text-sm font-medium text-gray-700 mb-2">Reference Audio (for local clone)</label>
          <input id="reference" type="file" accept="audio/*" onChange={(e) => setReferenceFile(e.target.files ? e.target.files[0] : null)} disabled={isGenerating} className="w-full" />
        </div>
        <div className="flex items-center gap-2">
          <input id="use_rag" type="checkbox" onChange={() => { /* intentionally unused parameter */ }} className="h-4 w-4" />
          <label htmlFor="use_rag" className="text-sm text-gray-600">Augment with context (RAG)</label>
        </div>
        {provider === 'local' && (
          <div>
            <label htmlFor="tts_model" className="block text-sm font-medium text-gray-700 mb-2">Local TTS Model</label>
            <select id="tts_model" value={selectedModel || ''} onChange={(e) => setSelectedModel(e.target.value || null)} className="w-full px-4 py-2 border border-gray-300 rounded-lg">
              {ttsModels.length === 0 && <option value="">(no local models detected)</option>}
              {ttsModels.map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
            <p className="text-xs text-gray-500 mt-1">Select a local Coqui/YourTTS model to use for synthesis. If none are listed, the backend will fall back to gTTS or placeholder.</p>
            <div className="mt-2 flex items-center gap-2">
              <button
                onClick={async () => {
                  if (!selectedModel) return alert('Select a model first');
                  try {
                    setPrefetching(true);
                    setPrefetchStatus('queued');
                    const r = await fetch('/api/models/prefetch', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model_name: selectedModel }) });
                    if (!r.ok) throw new Error(await r.text());
                    // poll status
                    const poll = async () => {
                      try {
                        const s = await fetch(`/api/models/status?model=${encodeURIComponent(selectedModel!)}`);
                        if (!s.ok) throw new Error('status fetch failed');
                        const j = await s.json();
                        setPrefetchStatus(j.status || 'queued');
                        if (j.status === 'completed' || j.status === 'failed') {
                          setPrefetching(false);
                          return;
                        }
                        setTimeout(poll, 2000);
                      } catch (e) {
                        setPrefetching(false);
                        setPrefetchStatus('error');
                      }
                    };
                    setTimeout(poll, 1000);
                  } catch (e:any) {
                    setPrefetching(false);
                    alert('Prefetch failed: ' + (e?.message || String(e)));
                  }
                }}
                disabled={!selectedModel || prefetching}
                className="px-3 py-1 bg-indigo-600 text-white rounded disabled:opacity-50"
              >
                {prefetching ? 'Prefetching…' : 'Prefetch model'}
              </button>
              {prefetchStatus && <div className="text-sm text-gray-600">Status: {prefetchStatus}</div>}
            </div>
            {/* Speaker / language selectors when model exposes capabilities */}
            {modelCaps && (
              <div className="mt-3 grid grid-cols-2 gap-3">
                {Array.isArray(modelCaps.speakers) && modelCaps.speakers.length > 0 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Speaker</label>
                    <select value={selectedSpeaker || ''} onChange={(e) => setSelectedSpeaker(e.target.value || null)} className="w-full px-3 py-2 border rounded">
                      {modelCaps.speakers.map((s: string) => <option key={s} value={s}>{s}</option>)}
                    </select>
                    <p className="text-xs text-gray-500 mt-1">Select a speaker preset for this model (if available)</p>
                  </div>
                )}
                {Array.isArray(modelCaps.languages) && modelCaps.languages.length > 0 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Language</label>
                    <select value={selectedLanguage || ''} onChange={(e) => setSelectedLanguage(e.target.value || null)} className="w-full px-3 py-2 border rounded">
                      {modelCaps.languages.map((l: string) => <option key={l} value={l}>{l}</option>)}
                    </select>
                    <p className="text-xs text-gray-500 mt-1">Select the target language for multilingual models</p>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
        <div>
          <label htmlFor="title" className="block text-sm font-medium text-gray-700 mb-2">
            Project Title
          </label>
          <input
            id="title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter a name for this project"
            disabled={isGenerating}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
        </div>

        <div>
          <label htmlFor="text-input" className="block text-sm font-medium text-gray-700 mb-2">
            Text to Synthesize
          </label>
          <textarea
            id="text-input"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Enter the text you want to convert to speech using this voice..."
            rows={6}
            disabled={isGenerating}
            className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
          <div className="flex justify-between items-center mt-2">
            <span className="text-xs text-gray-500">{inputText.length} characters</span>
            <span className="text-xs text-gray-500">~{Math.ceil(inputText.length / 5)} words</span>
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={isGenerating || !inputText.trim() || !title.trim()}
          className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-lg font-medium hover:from-blue-700 hover:to-indigo-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 shadow-md"
        >
          {isGenerating ? (
            <>
              <Loader2 size={20} className="animate-spin" />
              Generating Speech...
            </>
          ) : (
            <>
              <Sparkles size={20} />
              Generate Speech
            </>
          )}
        </button>

        {generatedAudioUrl && (
          <div className="mt-6 p-5 bg-gradient-to-r from-green-50 to-emerald-50 border border-green-200 rounded-lg">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-2 h-2 bg-green-500 rounded-full"></div>
              <h3 className="font-semibold text-green-900">Audio Generated Successfully!</h3>
            </div>
            <AudioPlayer url={generatedAudioUrl} title={currentProjectTitle} />
          </div>
        )}
      </div>
    </div>
  );
}
