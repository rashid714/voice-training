import { useState, useEffect } from 'react';
import { Plus, Radio } from 'lucide-react';
import { supabase, VoiceProfile, AudioSample } from './lib/supabase';
import { uploadAudioSample } from './lib/storage';
import VoiceProfileCard from './components/VoiceProfileCard';
import VoiceRecorder from './components/VoiceRecorder';
import AudioUploader from './components/AudioUploader';
import AudioSampleList from './components/AudioSampleList';
import SynthesisStudio from './components/SynthesisStudio';
import ProjectHistory from './components/ProjectHistory';
import VoiceStats from './components/VoiceStats';

function App() {
  const [voiceProfiles, setVoiceProfiles] = useState<VoiceProfile[]>([]);
  const [selectedProfile, setSelectedProfile] = useState<VoiceProfile | null>(null);
  const [audioSamples, setAudioSamples] = useState<AudioSample[]>([]);
  const [showCreateProfile, setShowCreateProfile] = useState(false);
  const [newProfileName, setNewProfileName] = useState('');
  const [newProfileDesc, setNewProfileDesc] = useState('');
  const [newProfileUseLocal, setNewProfileUseLocal] = useState(false);
  const [newProfileDefaultModel, setNewProfileDefaultModel] = useState<string | null>(null);
  const [ttsModels, setTtsModels] = useState<string[]>([]);
  const [profileUseLocal, setProfileUseLocal] = useState(false);
  const [profileDefaultModel, setProfileDefaultModel] = useState<string | null>(null);
  const [createConsent, setCreateConsent] = useState(false);
  const [activeTab, setActiveTab] = useState<'record' | 'upload'>('record');
  const [projectRefreshTrigger, setProjectRefreshTrigger] = useState(0);

  useEffect(() => {
    loadVoiceProfiles();
    // fetch available local tts models
    (async () => {
      try {
        const r = await fetch('/api/tts-models');
        if (!r.ok) return;
        const j = await r.json();
        setTtsModels(Array.isArray(j) ? j : []);
        if (j && j.length > 0 && !newProfileDefaultModel) setNewProfileDefaultModel(j[0]);
      } catch (e) {
        // ignore
      }
    })();
  }, []);

  useEffect(() => {
    if (selectedProfile) {
      loadAudioSamples(selectedProfile.id);
    }
  }, [selectedProfile]);

  useEffect(() => {
    if (selectedProfile) {
      setProfileUseLocal(Boolean((selectedProfile as any).use_local_clone));
      setProfileDefaultModel((selectedProfile as any).default_model || null);
    }
  }, [selectedProfile]);

  const loadVoiceProfiles = async () => {
    try {
      const { data, error } = await supabase
        .from('voice_profiles')
        .select('*')
        .order('created_at', { ascending: false });

      if (error) throw error;
      setVoiceProfiles(data || []);
    } catch (error) {
      console.error('Error loading voice profiles:', error);
    }
  };

  const loadAudioSamples = async (profileId: string) => {
    try {
      const { data, error } = await supabase
        .from('audio_samples')
        .select('*')
        .eq('voice_profile_id', profileId)
        .order('uploaded_at', { ascending: false });

      if (error) throw error;
      setAudioSamples(data || []);
    } catch (error) {
      console.error('Error loading audio samples:', error);
    }
  };

  const createVoiceProfile = async () => {
    if (!newProfileName.trim()) {
      alert('Please enter a profile name');
      return;
    }

    if (!createConsent) {
      alert('You must confirm you have permission to use these voice samples');
      return;
    }

    try {
      const { data, error } = await supabase
        .from('voice_profiles')
        .insert({
          name: newProfileName.trim(),
          description: newProfileDesc.trim(),
          default_model: newProfileDefaultModel,
          use_local_clone: newProfileUseLocal,
        })
        .select()
        .single();

      if (error) throw error;

      setVoiceProfiles([data, ...voiceProfiles]);
      setSelectedProfile(data);
      setNewProfileName('');
      setNewProfileDesc('');
  setNewProfileUseLocal(false);
  setNewProfileDefaultModel(null);
      setShowCreateProfile(false);
    } catch (error) {
      console.error('Error creating voice profile:', error);
      alert('Failed to create voice profile');
    }
  };

  const deleteVoiceProfile = async (id: string) => {
    if (!confirm('Are you sure? This will delete all associated audio samples and projects.')) {
      return;
    }

    try {
      const { error } = await supabase
        .from('voice_profiles')
        .delete()
        .eq('id', id);

      if (error) throw error;

      setVoiceProfiles(voiceProfiles.filter(p => p.id !== id));
      if (selectedProfile?.id === id) {
        setSelectedProfile(null);
        setAudioSamples([]);
      }
    } catch (error) {
      console.error('Error deleting voice profile:', error);
      alert('Failed to delete voice profile');
    }
  };

  const handleRecordingComplete = async (audioBlob: Blob, duration: number) => {
    if (!selectedProfile) return;

    const fileName = `recording_${Date.now()}.wav`;

    try {
      const fileUrl = await uploadAudioSample(audioBlob, fileName);

      if (!fileUrl) {
        alert('Failed to upload audio file');
        return;
      }

      const { data, error } = await supabase
        .from('audio_samples')
        .insert({
          voice_profile_id: selectedProfile.id,
          file_name: fileName,
          file_url: fileUrl,
          duration: duration,
          file_size: audioBlob.size,
        })
        .select()
        .single();

      if (error) throw error;

      setAudioSamples([data, ...audioSamples]);

      await supabase
        .from('voice_profiles')
        .update({
          sample_count: selectedProfile.sample_count + 1,
          updated_at: new Date().toISOString()
        })
        .eq('id', selectedProfile.id);

      setSelectedProfile({
        ...selectedProfile,
        sample_count: selectedProfile.sample_count + 1,
      });
    } catch (error) {
      console.error('Error saving audio sample:', error);
      alert('Failed to save audio sample');
    }
  };

  const handleFileSelect = async (file: File) => {
    if (!selectedProfile) return;

    const audio = document.createElement('audio');
    audio.src = URL.createObjectURL(file);

    audio.onloadedmetadata = async () => {
      const duration = audio.duration;

      try {
        const fileUrl = await uploadAudioSample(file, file.name);

        if (!fileUrl) {
          alert('Failed to upload audio file');
          return;
        }

        const { data, error } = await supabase
          .from('audio_samples')
          .insert({
            voice_profile_id: selectedProfile.id,
            file_name: file.name,
            file_url: fileUrl,
            duration: duration,
            file_size: file.size,
          })
          .select()
          .single();

        if (error) throw error;

        setAudioSamples([data, ...audioSamples]);

        await supabase
          .from('voice_profiles')
          .update({
            sample_count: selectedProfile.sample_count + 1,
            updated_at: new Date().toISOString()
          })
          .eq('id', selectedProfile.id);

        setSelectedProfile({
          ...selectedProfile,
          sample_count: selectedProfile.sample_count + 1,
        });
      } catch (error) {
        console.error('Error saving audio sample:', error);
        alert('Failed to save audio sample');
      } finally {
        URL.revokeObjectURL(audio.src);
      }
    };
  };

  const deleteAudioSample = async (id: string) => {
    if (!selectedProfile) return;

    try {
      const { error } = await supabase
        .from('audio_samples')
        .delete()
        .eq('id', id);

      if (error) throw error;

      setAudioSamples(audioSamples.filter(s => s.id !== id));

      await supabase
        .from('voice_profiles')
        .update({
          sample_count: Math.max(0, selectedProfile.sample_count - 1),
          updated_at: new Date().toISOString()
        })
        .eq('id', selectedProfile.id);

      setSelectedProfile({
        ...selectedProfile,
        sample_count: Math.max(0, selectedProfile.sample_count - 1),
      });
    } catch (error) {
      console.error('Error deleting audio sample:', error);
      alert('Failed to delete audio sample');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <div className="max-w-7xl mx-auto px-4 py-8">
        <header className="mb-12 text-center">
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="p-3 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-2xl shadow-lg">
              <Radio size={36} className="text-white" />
            </div>
            <h1 className="text-5xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
              VoiceClone Studio
            </h1>
          </div>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Professional voice cloning technology at your fingertips. Create, train, and synthesize custom voices with studio-quality results.
          </p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <div className="lg:col-span-1">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold text-gray-900">Voice Profiles</h2>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setShowCreateProfile(!showCreateProfile)}
                    className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    <Plus size={20} />
                  </button>
                  <button
                    onClick={async () => {
                      try {
                        const r = await fetch('/api/models/prefetch-all', { method: 'POST' });
                        if (!r.ok) throw new Error(await r.text());
                        const j = await r.json();
                        alert(`Queued ${j.queued?.length || 0} models for prefetch`);
                      } catch (e:any) {
                        alert('Failed to queue prefetch: ' + (e?.message || String(e)));
                      }
                    }}
                    title="Prefetch default models for all profiles"
                    className="px-3 py-2 bg-indigo-50 text-indigo-700 rounded-lg border border-indigo-100 text-sm"
                  >
                    Prefetch all
                  </button>
                </div>
              </div>

              {showCreateProfile && (
                <div className="mb-4 p-4 bg-blue-50 rounded-lg space-y-3">
                  <input
                    type="text"
                    placeholder="Profile name"
                    value={newProfileName}
                    onChange={(e) => setNewProfileName(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <input
                    type="text"
                    placeholder="Description (optional)"
                    value={newProfileDesc}
                    onChange={(e) => setNewProfileDesc(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                    <div className="flex items-start gap-2">
                      <input
                        id="consent"
                        type="checkbox"
                        checked={createConsent}
                        onChange={(e) => setCreateConsent(e.target.checked)}
                        className="mt-1"
                      />
                      <label htmlFor="consent" className="text-sm text-gray-700">I confirm I have permission to use the uploaded voice samples for training and synthesis.</label>
                    </div>
                    <div className="flex items-center gap-2">
                      <input id="use_local" type="checkbox" checked={newProfileUseLocal} onChange={(e) => setNewProfileUseLocal(e.target.checked)} />
                      <label htmlFor="use_local" className="text-sm text-gray-700">Opt into local cloning for this profile</label>
                    </div>
                    {newProfileUseLocal && (
                      <div>
                        <label className="text-sm text-gray-700">Default local model</label>
                        <select value={newProfileDefaultModel || ''} onChange={(e) => setNewProfileDefaultModel(e.target.value || null)} className="w-full px-3 py-2 border border-gray-300 rounded-lg">
                          {ttsModels.length === 0 && <option value="">(no models detected)</option>}
                          {ttsModels.map(m => <option key={m} value={m}>{m}</option>)}
                        </select>
                      </div>
                    )}
                  <div className="flex gap-2">
                    <button
                      onClick={createVoiceProfile}
                      className="flex-1 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
                    >
                      Create
                    </button>
                    <button
                      onClick={() => {
                        setShowCreateProfile(false);
                        setNewProfileName('');
                        setNewProfileDesc('');
                      }}
                      className="flex-1 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors text-sm font-medium"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              <div className="space-y-3 max-h-96 overflow-y-auto">
                {voiceProfiles.length === 0 ? (
                  <p className="text-sm text-gray-500 text-center py-4">
                    No voice profiles yet. Create your first one!
                  </p>
                ) : (
                  voiceProfiles.map((profile) => (
                    <VoiceProfileCard
                      key={profile.id}
                      profile={profile}
                      onSelect={() => setSelectedProfile(profile)}
                      onDelete={() => deleteVoiceProfile(profile.id)}
                      isSelected={selectedProfile?.id === profile.id}
                    />
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="lg:col-span-2 space-y-6">
            {!selectedProfile ? (
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
                <Radio size={64} className="mx-auto text-gray-300 mb-4" />
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  Select or Create a Voice Profile
                </h3>
                <p className="text-gray-500">
                  Choose an existing voice profile or create a new one to get started with voice cloning.
                </p>
              </div>
            ) : (
              <>
                <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                  <h2 className="text-xl font-bold text-gray-900 mb-4">Train Voice Model</h2>

                  <div className="flex gap-2 mb-4">
                    <button
                      onClick={() => setActiveTab('record')}
                      className={`flex-1 py-2 px-4 rounded-lg font-medium transition-colors ${
                        activeTab === 'record'
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                      }`}
                    >
                      Record Audio
                    </button>
                    <button
                      onClick={() => setActiveTab('upload')}
                      className={`flex-1 py-2 px-4 rounded-lg font-medium transition-colors ${
                        activeTab === 'upload'
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                      }`}
                    >
                      Upload File
                    </button>
                  </div>

                  {activeTab === 'record' ? (
                    <VoiceRecorder onRecordingComplete={handleRecordingComplete} />
                  ) : (
                    <AudioUploader onFileSelect={handleFileSelect} />
                  )}
                </div>

                <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                  <h3 className="text-lg font-semibold mb-3">Profile Settings</h3>
                  <div className="flex items-center gap-2 mb-3">
                    <input id="profile_use_local" type="checkbox" checked={profileUseLocal} onChange={(e) => setProfileUseLocal(e.target.checked)} />
                    <label htmlFor="profile_use_local" className="text-sm text-gray-700">Opt into local cloning for this profile</label>
                  </div>
                  {profileUseLocal && (
                    <div className="mb-3">
                      <label className="text-sm text-gray-700">Default local model</label>
                      <select value={profileDefaultModel || ''} onChange={(e) => setProfileDefaultModel(e.target.value || null)} className="w-full px-3 py-2 border border-gray-300 rounded-lg">
                        {ttsModels.length === 0 && <option value="">(no models detected)</option>}
                        {ttsModels.map(m => <option key={m} value={m}>{m}</option>)}
                      </select>
                    </div>
                  )}
                  <div className="flex gap-2">
                    <button
                      onClick={async () => {
                        if (!selectedProfile) return;
                        try {
                          const { data, error } = await supabase
                            .from('voice_profiles')
                            .update({ default_model: profileDefaultModel, use_local_clone: profileUseLocal })
                            .eq('id', selectedProfile.id)
                            .select()
                            .single();
                          if (error) throw error;
                          // update local list and selected
                          setVoiceProfiles(vs => [data, ...vs.filter(v => v.id !== data.id)]);
                          setSelectedProfile(data);
                          alert('Profile updated');
                        } catch (e) {
                          console.error('Failed to update profile', e);
                          alert('Failed to update profile');
                        }
                      }}
                      className="px-3 py-2 bg-green-600 text-white rounded-lg"
                    >
                      Save Settings
                    </button>
                  </div>
                </div>

                <VoiceStats profile={selectedProfile} samples={audioSamples} />

                <AudioSampleList samples={audioSamples} onDelete={deleteAudioSample} />

                {audioSamples.length > 0 && (
                  <SynthesisStudio
                    voiceProfile={selectedProfile}
                    onProjectCreated={() => setProjectRefreshTrigger(prev => prev + 1)}
                  />
                )}

                <ProjectHistory
                  voiceProfileId={selectedProfile.id}
                  refreshTrigger={projectRefreshTrigger}
                />
              </>
            )}
          </div>
        </div>

        <footer className="text-center text-sm text-gray-500 mt-12 pb-4">
          <p>VoiceClone Studio - Professional Voice Synthesis Technology</p>
        </footer>
      </div>
    </div>
  );
}

export default App;
