import { Mic, Trash2, FileAudio } from 'lucide-react';
import { VoiceProfile } from '../lib/supabase';
import { useEffect, useState } from 'react';

interface VoiceProfileCardProps {
  profile: VoiceProfile;
  onSelect: () => void;
  onDelete: () => void;
  isSelected: boolean;
}

export default function VoiceProfileCard({ profile, onSelect, onDelete, isSelected }: VoiceProfileCardProps) {
  const [modelStatus, setModelStatus] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const dm = (profile as any)?.default_model;
    if (!dm) return;
    (async () => {
      try {
        const r = await fetch(`/api/models/status?model=${encodeURIComponent(dm)}`);
        if (!mounted) return;
        if (!r.ok) {
          setModelStatus(null);
          return;
        }
        const j = await r.json();
        setModelStatus(j?.status || null);
      } catch (e) {
        if (mounted) setModelStatus(null);
      }
    })();
    return () => { mounted = false; };
  }, [profile]);
  return (
    <div
      onClick={onSelect}
      className={`
        bg-white rounded-xl shadow-sm border-2 p-6 cursor-pointer
        transition-all duration-200
        ${isSelected
          ? 'border-blue-500 bg-blue-50'
          : 'border-gray-200 hover:border-gray-300 hover:shadow-md'
        }
      `}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className={`
            p-3 rounded-lg
            ${isSelected ? 'bg-blue-500' : 'bg-gray-100'}
          `}>
            <Mic size={24} className={isSelected ? 'text-white' : 'text-gray-700'} />
          </div>
          <div>
            <h3 className="font-semibold text-gray-900">{profile.name}</h3>
            <p className="text-sm text-gray-500">{profile.description || 'No description'}</p>
          </div>
        </div>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          className="p-2 text-gray-400 hover:text-red-600 transition-colors"
        >
          <Trash2 size={18} />
        </button>
      </div>

      <div className="flex items-center gap-2 text-sm text-gray-600">
        <FileAudio size={16} />
        <span>{profile.sample_count} sample{profile.sample_count !== 1 ? 's' : ''}</span>
      </div>

      {/* Profile badges: local clone opt-in and default model */}
      {(profile as any)?.use_local_clone || (profile as any)?.default_model ? (
        <div className="mt-3 flex items-center gap-2">
          {(profile as any)?.use_local_clone && (
            <span className="px-2 py-1 bg-amber-100 text-amber-800 rounded text-xs font-medium">Local Clone</span>
          )}
          {(profile as any)?.default_model && (
            <span title={(profile as any).default_model} className="px-2 py-1 bg-gray-100 text-gray-800 rounded text-xs flex items-center gap-2">
              <span>{(profile as any).default_model.split('/').pop()}</span>
              {modelStatus === 'completed' && <span className="text-emerald-600 text-xs">● Ready</span>}
              {modelStatus === 'downloading' && <span className="text-orange-600 text-xs">● Downloading</span>}
              {modelStatus === 'queued' && <span className="text-gray-600 text-xs">● Queued</span>}
              {modelStatus === 'failed' && <span className="text-red-600 text-xs">● Failed</span>}
            </span>
          )}
        </div>
      ) : null}

      <div className="mt-2 text-xs text-gray-400">
        Created {new Date(profile.created_at).toLocaleDateString()}
      </div>
    </div>
  );
}
