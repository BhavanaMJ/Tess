# TESS cloud sync staging — 2026-12-30

## Verified infrastructure

- Existing Supabase Free TESS project active. Forecast registry RLS enabled
  (server-only deliberately; no client owner column), timestamp trigger fixed
  search_path. Leaked-password protection warning remains.
- Applied additive SQL in backend/cloud_sync/sync_v1.sql and media_v1.sql.
  The sync protocol uses private Postgres tables, RPCs, caller authentication,
  stable operation IDs, compare-and-swap revisions, tombstones and pull cursors.
- Rollback-only SQL test exercised create/edit/delete, retry, conflict, pull,
  account isolation; verified zero test records and operations remained.
- Private image bucket has a 5 MiB per-object limit and user/module path policies.
  Storage object upload/download using two real sessions is not yet tested.
- Render Free service tess-sync-staging in Singapore: Python 3.12.12,
  native Python app scoped to backend/cloud_sync, one stateless FastAPI process,
  no disks, no service-role key, auto-deploy disabled. Initial Python 3.14
  build failed due to Pydantic native wheel compatibility; environment pin
  fixed the build. Latest verified deploy at 3ee5ee1ddf0b86a2e7dc534a2e62520f700e848a.
  GET https://tess-sync-staging.onrender.com/health -> HTTP 200, scope sync-only;
  unauthenticated GET /api/v1/sync/piggy/pull -> HTTP 401.
  This endpoint is not the existing full TESS domain API. Do not set existing
  app BACKEND_URL to this endpoint.
- Other Render workspace services were not modified. Free-tier usage is shared
  and availability is not guaranteed.

## Mobile contract
The shared Flutter CloudSyncTransport is inert, opt-in and uses a supplied
Supabase token provider. It does not replace the domain repositories or enable
sync. Each domain must define stable collection/record keys, canonical payload
mapping, user ownership, and a durable SQLite outbox in the SAME transaction
as the local mutation. Do not use a different account's cached outbox.
Persist operation ID and expected revision until confirmed (including retries
after timeouts). On 409 expose a conflict, do not silently overwrite.
Pull pages ordered by revision, apply record/tombstone and cursor atomically.
Honor relation dependencies and media references; never sync device paths or
overwrite real data before a backup/import review. Test each module separately.

## Independent backup (cloud sync data only)
On a trusted laptop, from backend/cloud_sync, create a Python virtualenv and
install requirements-backup.txt. Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY
privately in your shell; use the user's authorized access JWT, NOT a service
role secret. Stop all cloud writers then run:

    python backup.py create /private/tess-cloud-YYYY-MM-DD.tess --writers-stopped
    python backup.py verify /private/tess-cloud-YYYY-MM-DD.tess

Use a long unique passphrase stored separately. The script exports paginated
record state plus private media, encrypts with scrypt-derived AES-256-GCM,
verifies decryption and media checksums, creates exclusively with mode 0600,
and refuses over-limit exports. It does not export auth credentials, existing
legacy tables, or phone-only records; no automatic restoration or scheduler.
Export consistency assumes quiesced writers. Do not call this a full recovery
solution until a restore into an isolated instance and an Android export/import
have actually passed.

## Gates still open
1. Complete local repository/outbox wiring per module and cross-app integration.
2. Add media upload/reconcile and domain validation; migrate any pre-existing
   phone data safely using account binding, backup and explicit review.
3. End-to-end authenticated two-client testing, reconnect, restart/redeploy,
   photo isolation and real restore drill.
4. Build and test standalone APKs and TESS on physical Samsung.
