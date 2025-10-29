// Local storage wrapper: uploads to local Express server endpoints under /api.
const API_BASE = 'http://localhost:3001';

export const uploadAudioSample = async (file: Blob, fileName: string): Promise<string | null> => {
  try {
    const fd = new FormData();
    const uniqueFileName = `${Date.now()}_${fileName}`;
    fd.append('file', file, uniqueFileName);

    const res = await fetch(`${API_BASE}/api/upload-sample`, { method: 'POST', body: fd });
    if (!res.ok) {
      console.error('Upload failed', await res.text());
      return null;
    }
    const data = await res.json();
    return data.publicUrl || null;
  } catch (error) {
    console.error('Error uploading audio sample:', error);
    return null;
  }
};

export const uploadSynthesizedAudio = async (file: Blob, fileName: string): Promise<string | null> => {
  try {
    const fd = new FormData();
    const uniqueFileName = `${Date.now()}_${fileName}`;
    fd.append('file', file, uniqueFileName);

    const res = await fetch(`${API_BASE}/api/upload-synth`, { method: 'POST', body: fd });
    if (!res.ok) {
      console.error('Upload failed', await res.text());
      return null;
    }
    const data = await res.json();
    return data.publicUrl || null;
  } catch (error) {
    console.error('Error uploading synthesized audio:', error);
    return null;
  }
};

export const deleteAudioFile = async (url: string): Promise<boolean> => {
  try {
    const res = await fetch(`${API_BASE}/api/delete-file`, { method: 'POST', body: JSON.stringify({ url }), headers: { 'Content-Type': 'application/json' } });
    if (!res.ok) {
      console.error('Failed to delete file', await res.text());
      return false;
    }
    return true;
  } catch (error) {
    console.error('Error deleting audio file:', error);
    return false;
  }
};
