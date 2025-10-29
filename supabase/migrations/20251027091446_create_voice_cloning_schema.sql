/*
  # Voice Cloning Application Database Schema

  1. New Tables
    - `voice_profiles`
      - `id` (uuid, primary key) - Unique identifier for each voice profile
      - `name` (text) - Name of the voice profile
      - `description` (text) - Description of the voice
      - `sample_count` (integer) - Number of audio samples uploaded
      - `created_at` (timestamptz) - When the profile was created
      - `updated_at` (timestamptz) - Last update timestamp
    
    - `audio_samples`
      - `id` (uuid, primary key) - Unique identifier for each audio sample
      - `voice_profile_id` (uuid, foreign key) - Associated voice profile
      - `file_name` (text) - Original file name
      - `file_url` (text) - URL to the stored audio file
      - `duration` (float) - Duration in seconds
      - `file_size` (integer) - File size in bytes
      - `uploaded_at` (timestamptz) - Upload timestamp
    
    - `synthesis_projects`
      - `id` (uuid, primary key) - Unique identifier for each synthesis project
      - `voice_profile_id` (uuid, foreign key) - Voice profile used
      - `title` (text) - Project title
      - `input_text` (text) - Text to be synthesized
      - `output_url` (text, nullable) - URL to generated audio
      - `status` (text) - Processing status (pending, processing, completed, failed)
      - `created_at` (timestamptz) - Creation timestamp
      - `completed_at` (timestamptz, nullable) - Completion timestamp

  2. Security
    - Enable RLS on all tables
    - All tables are public access (no authentication required per user request)
    - Anyone can read, create, update, and delete records

  3. Important Notes
    - This schema supports storing voice profiles with multiple audio samples
    - Synthesis projects track text-to-speech generation tasks
    - All timestamps use UTC timezone
    - Foreign key constraints ensure data integrity
*/

-- Create voice_profiles table
CREATE TABLE IF NOT EXISTS voice_profiles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  description text DEFAULT '',
  sample_count integer DEFAULT 0,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Create audio_samples table
CREATE TABLE IF NOT EXISTS audio_samples (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  voice_profile_id uuid NOT NULL REFERENCES voice_profiles(id) ON DELETE CASCADE,
  file_name text NOT NULL,
  file_url text NOT NULL,
  duration float DEFAULT 0,
  file_size integer DEFAULT 0,
  uploaded_at timestamptz DEFAULT now()
);

-- Create synthesis_projects table
CREATE TABLE IF NOT EXISTS synthesis_projects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  voice_profile_id uuid NOT NULL REFERENCES voice_profiles(id) ON DELETE CASCADE,
  title text NOT NULL,
  input_text text NOT NULL,
  output_url text,
  status text DEFAULT 'pending',
  created_at timestamptz DEFAULT now(),
  completed_at timestamptz
);

-- Enable RLS on all tables
ALTER TABLE voice_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE audio_samples ENABLE ROW LEVEL SECURITY;
ALTER TABLE synthesis_projects ENABLE ROW LEVEL SECURITY;

-- Public access policies for voice_profiles
CREATE POLICY "Public can view voice profiles"
  ON voice_profiles FOR SELECT
  USING (true);

CREATE POLICY "Public can create voice profiles"
  ON voice_profiles FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Public can update voice profiles"
  ON voice_profiles FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Public can delete voice profiles"
  ON voice_profiles FOR DELETE
  USING (true);

-- Public access policies for audio_samples
CREATE POLICY "Public can view audio samples"
  ON audio_samples FOR SELECT
  USING (true);

CREATE POLICY "Public can create audio samples"
  ON audio_samples FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Public can update audio samples"
  ON audio_samples FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Public can delete audio samples"
  ON audio_samples FOR DELETE
  USING (true);

-- Public access policies for synthesis_projects
CREATE POLICY "Public can view synthesis projects"
  ON synthesis_projects FOR SELECT
  USING (true);

CREATE POLICY "Public can create synthesis projects"
  ON synthesis_projects FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Public can update synthesis projects"
  ON synthesis_projects FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Public can delete synthesis projects"
  ON synthesis_projects FOR DELETE
  USING (true);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_audio_samples_voice_profile ON audio_samples(voice_profile_id);
CREATE INDEX IF NOT EXISTS idx_synthesis_projects_voice_profile ON synthesis_projects(voice_profile_id);
CREATE INDEX IF NOT EXISTS idx_synthesis_projects_status ON synthesis_projects(status);