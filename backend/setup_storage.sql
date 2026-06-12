-- VoiceForge v2 Storage Buckets Setup
-- Run this SQL in your Supabase Dashboard → SQL Editor

-- 1. Create storage buckets
INSERT INTO storage.buckets (id, name, public, file_size_limit)
VALUES 
  ('raw-uploads', 'raw-uploads', false, 524288000),
  ('clean-samples', 'clean-samples', false, 524288000),
  ('generated-audio', 'generated-audio', true, 524288000)
ON CONFLICT (id) DO NOTHING;

-- 2. Storage policies
-- Allow public read access to generated audio (needed for audio playback in browser)
CREATE POLICY "Public read generated audio" ON storage.objects
  FOR SELECT USING (bucket_id = 'generated-audio');

-- Allow all operations on raw-uploads (backend uses service_role key which bypasses RLS anyway)
CREATE POLICY "Allow all raw-uploads" ON storage.objects
  FOR ALL USING (bucket_id = 'raw-uploads') WITH CHECK (bucket_id = 'raw-uploads');

-- Allow all operations on clean-samples
CREATE POLICY "Allow all clean-samples" ON storage.objects
  FOR ALL USING (bucket_id = 'clean-samples') WITH CHECK (bucket_id = 'clean-samples');

-- Allow all operations on generated-audio 
CREATE POLICY "Allow all generated-audio" ON storage.objects
  FOR ALL USING (bucket_id = 'generated-audio') WITH CHECK (bucket_id = 'generated-audio');
