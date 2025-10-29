import { useState, useEffect } from 'react';
import { Trash2, Clock, Sparkles } from 'lucide-react';
import { supabase, SynthesisProject } from '../lib/supabase';
import AudioPlayer from './AudioPlayer';

interface ProjectHistoryProps {
  voiceProfileId: string | null;
  refreshTrigger?: number;
}

export default function ProjectHistory({ voiceProfileId, refreshTrigger }: ProjectHistoryProps) {
  const [projects, setProjects] = useState<SynthesisProject[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedProject, setExpandedProject] = useState<string | null>(null);

  useEffect(() => {
    loadProjects();
  }, [voiceProfileId, refreshTrigger]);

  const loadProjects = async () => {
    setLoading(true);
    try {
      let query = supabase
        .from('synthesis_projects')
        .select('*')
        .order('created_at', { ascending: false });

      if (voiceProfileId) {
        query = query.eq('voice_profile_id', voiceProfileId);
      }

      const { data, error } = await query;

      if (error) throw error;
      setProjects(data || []);
    } catch (error) {
      console.error('Error loading projects:', error);
    } finally {
      setLoading(false);
    }
  };

  const deleteProject = async (id: string) => {
    try {
      const { error } = await supabase
        .from('synthesis_projects')
        .delete()
        .eq('id', id);

      if (error) throw error;
      setProjects(projects.filter(p => p.id !== id));
    } catch (error) {
      console.error('Error deleting project:', error);
      alert('Failed to delete project');
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800';
      case 'processing': return 'bg-blue-100 text-blue-800';
      case 'failed': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center">
        <div className="animate-spin w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-3"></div>
        <p className="text-gray-500">Loading projects...</p>
      </div>
    );
  }

  if (projects.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-8 text-center">
        <Clock size={48} className="mx-auto text-gray-300 mb-3" />
        <p className="text-gray-500">No synthesis projects yet.</p>
        <p className="text-sm text-gray-400 mt-1">Create your first voice synthesis above!</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center gap-3 mb-4">
        <Sparkles size={20} className="text-blue-600" />
        <h3 className="text-lg font-semibold text-gray-900">Project History</h3>
        <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
          {projects.length}
        </span>
      </div>

      <div className="space-y-3">
        {projects.map((project) => (
          <div
            key={project.id}
            className="border border-gray-200 rounded-lg overflow-hidden hover:border-gray-300 transition-colors"
          >
            <div
              className="p-4 cursor-pointer hover:bg-gray-50 transition-colors"
              onClick={() => setExpandedProject(expandedProject === project.id ? null : project.id)}
            >
              <div className="flex items-start justify-between mb-2">
                <div className="flex-1">
                  <h4 className="font-medium text-gray-900">{project.title}</h4>
                  <p className="text-sm text-gray-600 mt-1 line-clamp-2">{project.input_text}</p>
                </div>
                <span className={`px-2 py-1 text-xs rounded-full ${getStatusColor(project.status)} ml-3 flex-shrink-0`}>
                  {project.status}
                </span>
              </div>

              <div className="flex items-center justify-between mt-3 pt-3 border-t border-gray-100">
                <span className="text-xs text-gray-500">
                  {new Date(project.created_at).toLocaleString()}
                </span>

                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    if (confirm('Are you sure you want to delete this project?')) {
                      deleteProject(project.id);
                    }
                  }}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                  title="Delete"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>

            {expandedProject === project.id && project.output_url && (
              <div className="px-4 pb-4 border-t border-gray-100 pt-4 bg-gray-50">
                <AudioPlayer url={project.output_url} title={project.title} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
