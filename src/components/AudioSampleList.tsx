import { useState } from 'react';
import { Trash2, Download, Disc3 } from 'lucide-react';
import { AudioSample } from '../lib/supabase';
import AudioPlayer from './AudioPlayer';

interface AudioSampleListProps {
  samples: AudioSample[];
  onDelete: (id: string) => void;
}

export default function AudioSampleList({ samples, onDelete }: AudioSampleListProps) {
  const [expandedSample, setExpandedSample] = useState<string | null>(null);

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  if (samples.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center">
        <Disc3 size={48} className="mx-auto text-gray-300 mb-3" />
        <p className="text-gray-500">No audio samples yet. Record or upload to get started.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">Audio Samples</h3>
        <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
          {samples.length} sample{samples.length !== 1 ? 's' : ''}
        </span>
      </div>

      <div className="space-y-3">
        {samples.map((sample) => (
          <div
            key={sample.id}
            className="border border-gray-200 rounded-lg overflow-hidden hover:border-gray-300 transition-colors"
          >
            <div
              className="flex items-center justify-between p-4 cursor-pointer hover:bg-gray-50 transition-colors"
              onClick={() => setExpandedSample(expandedSample === sample.id ? null : sample.id)}
            >
              <div className="flex-1">
                <h4 className="font-medium text-gray-900">{sample.file_name}</h4>
                <div className="flex gap-4 mt-1 text-sm text-gray-500">
                  <span>{formatDuration(sample.duration)}</span>
                  <span>{formatFileSize(sample.file_size)}</span>
                  <span>{new Date(sample.uploaded_at).toLocaleDateString()}</span>
                </div>
              </div>

              <div className="flex gap-2">
                <a
                  href={sample.file_url}
                  download
                  onClick={(e) => e.stopPropagation()}
                  className="p-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                  title="Download"
                >
                  <Download size={18} />
                </a>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    if (confirm('Are you sure you want to delete this sample?')) {
                      onDelete(sample.id);
                    }
                  }}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                  title="Delete"
                >
                  <Trash2 size={18} />
                </button>
              </div>
            </div>

            {expandedSample === sample.id && (
              <div className="px-4 pb-4 border-t border-gray-100 pt-4 bg-gray-50">
                <AudioPlayer url={sample.file_url} title={sample.file_name} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
