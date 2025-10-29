/*
  # Create Storage Buckets for Audio Files

  1. New Storage Buckets
    - `audio-samples` - Stores user-uploaded and recorded audio files for voice training
    - `synthesized-audio` - Stores generated speech audio files from synthesis projects

  2. Security
    - Enable public access for reading files (to allow playback)
    - Allow anyone to upload files (no authentication required)
    - File size limits and type restrictions applied

  3. Important Notes
    - Storage buckets are separate from database tables
    - Files are stored with unique names to prevent collisions
    - Public URLs are generated for easy access and playback
*/

-- Create storage bucket for audio samples
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'audio-samples',
  'audio-samples',
  true,
  52428800,
  ARRAY['audio/wav', 'audio/mpeg', 'audio/mp3', 'audio/ogg', 'audio/webm', 'audio/x-m4a', 'audio/mp4']
)
ON CONFLICT (id) DO NOTHING;

-- Create storage bucket for synthesized audio
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'synthesized-audio',
  'synthesized-audio',
  true,
  52428800,
  ARRAY['audio/wav', 'audio/mpeg', 'audio/mp3', 'audio/ogg', 'audio/webm']
)
ON CONFLICT (id) DO NOTHING;

-- Create policies for audio-samples bucket
CREATE POLICY "Public can view audio samples"
  ON storage.objects FOR SELECT
  USING (bucket_id = 'audio-samples');

CREATE POLICY "Public can upload audio samples"
  ON storage.objects FOR INSERT
  WITH CHECK (bucket_id = 'audio-samples');

CREATE POLICY "Public can update audio samples"
  ON storage.objects FOR UPDATE
  USING (bucket_id = 'audio-samples')
  WITH CHECK (bucket_id = 'audio-samples');

CREATE POLICY "Public can delete audio samples"
  ON storage.objects FOR DELETE
  USING (bucket_id = 'audio-samples');

-- Create policies for synthesized-audio bucket
CREATE POLICY "Public can view synthesized audio"
  ON storage.objects FOR SELECT
  USING (bucket_id = 'synthesized-audio');

CREATE POLICY "Public can upload synthesized audio"
  ON storage.objects FOR INSERT
  WITH CHECK (bucket_id = 'synthesized-audio');

CREATE POLICY "Public can update synthesized audio"
  ON storage.objects FOR UPDATE
  USING (bucket_id = 'synthesized-audio')
  WITH CHECK (bucket_id = 'synthesized-audio');

CREATE POLICY "Public can delete synthesized audio"
  ON storage.objects FOR DELETE
  USING (bucket_id = 'synthesized-audio');