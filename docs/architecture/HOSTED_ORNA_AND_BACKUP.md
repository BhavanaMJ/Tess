# Hosted Orna candidate and persistence requirements

Reviewed standalone default stays local. The hosted candidate uses the existing
authenticated FastAPI catalogue/photo/wear endpoints, not another sync database.

## Configuration (do not commit credentials)
Build both TESS and Orna against the same HTTPS URL and Supabase project:
```bash
flutter build apk --release -t lib/main_orna.dart \
  --dart-define=TESS_HOSTED_ORNA=true \
  --dart-define=BACKEND_URL=https://YOUR-APP-HOST \
  --dart-define=SUPABASE_URL=https://YOUR-SUPABASE-PROJECT \
  --dart-define=SUPABASE_ANON_KEY=YOUR-PUBLISHABLE-KEY
```
Use the same defines with lib/main.dart for TESS. Configure separate app IDs
with the existing standalone build property. Use stable release signing and
never put a service-role key in Flutter. Hosted mode requires real sign-in
and network; the local catalogue is not silently migrated. Reopen/refresh the
catalogue to see edits from the other client. There is no offline outbox,
automatic merge, push notification or conflict-resolution mechanism.

Photo CRUD involves multiple server calls. If a photo operation fails after
metadata commits, reopen the saved item before retrying. Private photos are
fetched with a bearer token into temporary local files; the hosted repository
clears its temporary directory when closed.

## Deployment candidate
The Dockerfile and compose.hosted.yml are for a **single-instance** persistent
Linux host, with local bind port behind a separately configured HTTPS proxy.
They are not permission to deploy. Set SUPABASE_URL and SUPABASE_ANON_KEY
in the private host environment. Keep TESS_ALLOW_DEV_TOKENS=0. Three named
volumes preserve server SQLite and app media. Do not use ephemeral free
container disks for actual catalogues. Confirm the image builds, health,
authentication, isolation and data persistence after restart on staging
before production. No hosted provider or database has been provisioned.

## Backup candidate
Stop **all** API and other data writers. Run the backup tool in the backend
working directory with read access to the mounted data volumes and a private
encrypted destination:
```bash
python scripts/tess_backup.py create --root . --output /PRIVATE/tess-backup.zip --writers-stopped
python scripts/tess_backup.py verify /PRIVATE/tess-backup.zip
```
Archives include the default server data and media roots, use SQLite's backup
API, and contain checksums. No automatic restoration or overwriting occurs.
Test restoration using a fresh isolated instance, not live data. Separately
back up any Supabase-hosted tables/storage and on-device data; this script does
not export them or any authentication credentials. Custom storage roots must
be handled explicitly.

Required release gates: test with two genuinely authenticated clients; verify
catalogue create/edit/delete in both directions, private photo upload/view/
delete, grouped wear history corrections and isolation between accounts;
restart server and verify data still exists; verify a backup and restore in a
disposable environment. Existing SQLite records require a planned migration
with ID mapping, review, deduplication and rollback. Piggy and Attire still
need shared hosted integration and full canonical persistence validation.
