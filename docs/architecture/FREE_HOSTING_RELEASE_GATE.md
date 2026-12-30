# TESS free hosting release gate

Decision: Android SQLite remains usable independently of hosted availability.
Render Free runs stateless FastAPI. Supabase Free provides Auth, Postgres and
private object storage. Independent encrypted backups protect both cloud and
device data. The existing integrated candidate is not ready for Render.

## Current blockers
- Piggy and Orna server repositories rely on SQLite files. Wardrobe still has
  filesystem/SQLite paths and legacy session state. All persistent writes
  must be migrated and restart-tested; no silent local fallback in cloud mode.
- Orna and Wardrobe photo storage must use private Supabase objects, with
  authorization based on the authenticated owner, not a client-supplied ID.
- Supabase account security warning: inspect Security Advisor and remediate
  affected tables with reviewed RLS policies. Do not run blanket migrations
  before checking existing schemas and backing up.
- Phone SQLite stores are independent Android sandboxes. Shared online API
  access alone does not implement offline-to-online synchronization.
- No paid services, production-data migration or credentials in Git.

## Execution order
1. Verify project ownership and Free plan, restore if paused. Export schema,
   data, auth state as permitted, and storage objects to an encrypted independent
   backup; restore to an isolated test database to prove recoverability.
2. Map existing migrations and repository methods; add versioned Postgres
   adapters with typed values, owner isolation, transactions, constraints,
   stable identifiers, pagination and tombstones. Keep SQLite for standalone
   offline use. Make hosted persistence fail closed on unavailable cloud.
3. Add private photo storage with deterministic object keys and authenticated
   access; reconcile partial uploads/deletes and enforce size limits.
4. Add device outbox, stable operation IDs, server revisions and pull cursor.
   Sync creates/edits/deletes in both directions. Retry without duplicates,
   surface conflicts instead of silently dropping changes, retain backups.
5. Only after steps 1–4 pass, replace the Render startup guard with a durable
   configuration and readiness check. Configure a Free web service from the
   reviewed branch and set its port, secrets and health check privately.
6. Test with synthetic users and data, two clients, disconnect/reconnect,
   process restart/redeploy, user isolation and backup/restore. No real
   personal data until these pass; no merge to main or APK release yet.

The current hosting guard intentionally rejects Render startup because the
current backend can write permanent data to an ephemeral filesystem.
This does not change local development, standalone app data or existing
persistent-host Docker usage outside Render.

## Acceptance
All three modules must pass per-feature database and Flutter regression,
two-way create/edit/delete on separate app instances, offline write + retry,
private media isolation, restart/redeploy persistence, quota failure handling,
and verified recoverable backups. Signed APKs must pass Maestro and actual
Samsung device checks. Cloud free-tier availability is not guaranteed.
