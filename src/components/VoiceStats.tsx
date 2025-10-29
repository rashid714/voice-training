import { BarChart3, Clock, Disc3 } from 'lucide-react';
import { VoiceProfile, AudioSample } from '../lib/supabase';

interface VoiceStatsProps {
  profile: VoiceProfile;
  samples: AudioSample[];
}

export default function VoiceStats({ profile: _profile, samples }: VoiceStatsProps) {
  const totalDuration = samples.reduce((acc, sample) => acc + sample.duration, 0);
  const totalSize = samples.reduce((acc, sample) => acc + sample.file_size, 0);
  const averageDuration = samples.length > 0 ? totalDuration / samples.length : 0;

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}m ${secs}s`;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const getQualityScore = () => {
    if (samples.length === 0) return 0;
    if (samples.length < 3) return 30;
    if (samples.length < 5) return 50;
    if (samples.length < 10) return 70;
    if (samples.length < 20) return 85;
    return 95;
  };

  const qualityScore = getQualityScore();

  const getQualityColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-100';
    if (score >= 60) return 'text-blue-600 bg-blue-100';
    if (score >= 40) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  const getQualityLabel = (score: number) => {
    if (score >= 80) return 'Excellent';
    if (score >= 60) return 'Good';
    if (score >= 40) return 'Fair';
    return 'Poor';
  };

  return (
    <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl border border-blue-200 p-6">
      <div className="flex items-center gap-2 mb-4">
        <BarChart3 size={20} className="text-blue-600" />
        <h3 className="font-semibold text-gray-900">Voice Profile Statistics</h3>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center gap-2 text-gray-600 text-sm mb-1">
            <Disc3 size={16} />
            <span>Total Samples</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{samples.length}</div>
        </div>

        <div className="bg-white rounded-lg p-4 border border-gray-200">
          <div className="flex items-center gap-2 text-gray-600 text-sm mb-1">
            <Clock size={16} />
            <span>Total Duration</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{formatDuration(totalDuration)}</div>
        </div>
      </div>

      <div className="bg-white rounded-lg p-4 border border-gray-200 mb-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-gray-600">Voice Quality</span>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${getQualityColor(qualityScore)}`}>
            {getQualityLabel(qualityScore)}
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-blue-500 to-indigo-500 transition-all duration-500"
            style={{ width: `${qualityScore}%` }}
          ></div>
        </div>
        <p className="text-xs text-gray-500 mt-2">
          {samples.length === 0 && 'Add audio samples to improve voice quality'}
          {samples.length > 0 && samples.length < 5 && 'Add more samples for better quality'}
          {samples.length >= 5 && samples.length < 10 && 'Good progress! Keep adding samples'}
          {samples.length >= 10 && 'Excellent voice data collection!'}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 text-sm">
        <div className="bg-white rounded-lg p-3 border border-gray-200">
          <div className="text-gray-600 mb-1">Avg. Duration</div>
          <div className="font-semibold text-gray-900">{formatDuration(averageDuration)}</div>
        </div>
        <div className="bg-white rounded-lg p-3 border border-gray-200">
          <div className="text-gray-600 mb-1">Total Size</div>
          <div className="font-semibold text-gray-900">{formatFileSize(totalSize)}</div>
        </div>
      </div>
    </div>
  );
}
