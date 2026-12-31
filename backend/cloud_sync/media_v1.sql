-- Private module images, separate from existing storage.
INSERT INTO storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
VALUES ('tess-private-media','tess-private-media',false,5242880,
        ARRAY['image/jpeg','image/png','image/webp']);
-- Uploads use <auth.uid()>/<module>/<object-id> (not arbitrary local paths).
CREATE POLICY tess_media_insert ON storage.objects FOR INSERT TO authenticated
WITH CHECK (bucket_id='tess-private-media' AND (storage.foldername(name))[1]=(SELECT auth.uid()::text)
  AND array_length(storage.foldername(name),1)=2
  AND (storage.foldername(name))[2] IN ('piggy','attire','orna')
  AND NOT coalesce((SELECT (auth.jwt()->>'is_anonymous')::boolean),false));
CREATE POLICY tess_media_read ON storage.objects FOR SELECT TO authenticated
USING (bucket_id='tess-private-media' AND owner_id=(SELECT auth.uid()::text)
  AND (storage.foldername(name))[1]=(SELECT auth.uid()::text)
  AND NOT coalesce((SELECT (auth.jwt()->>'is_anonymous')::boolean),false));
CREATE POLICY tess_media_delete ON storage.objects FOR DELETE TO authenticated
USING (bucket_id='tess-private-media' AND owner_id=(SELECT auth.uid()::text)
  AND (storage.foldername(name))[1]=(SELECT auth.uid()::text)
  AND NOT coalesce((SELECT (auth.jwt()->>'is_anonymous')::boolean),false));
-- Immutable objects: replace by uploading a new unique object and syncing its
-- record reference before deleting the old object. No update/upsert policy.
