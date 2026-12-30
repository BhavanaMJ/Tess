# Integrated candidate

Combined all three review branches on the common sprint baseline in a new
review branch; no main or original feature branches are overwritten.
The shared files were compared by blob hash before combining module-owned changes.
Default standalone Android configurations remain local as before. TESS home
launches Piggy via its API-backed shell and Orna via its configured adapter.

Hosted builds are opt-in with TESS_HOSTED_PIGGY, TESS_HOSTED_ATTIRE and
TESS_HOSTED_ORNA set to true, plus identical explicit HTTPS BACKEND_URL,
SUPABASE_URL and SUPABASE_ANON_KEY in all builds. Use the same signed-in account.
Attire hosted mode rejects local device image paths, and legacy remote
repositories surface network errors instead of falling back to sample data.
Do not enable hosted mode for daily use until the live acceptance gates pass.
Attire hosted image upload and full server-side persistence need verification;
no offline merge is implemented.

Keep local data untouched until an explicit migration/backup plan is accepted.
The current Docker candidate expects persistence for default SQLite and media
locations. A free ephemeral host alone cannot safely hold these files.
See HOSTED_ORNA_AND_BACKUP.md and SHARED_SYNC_ACCEPTANCE.md for release gates.
