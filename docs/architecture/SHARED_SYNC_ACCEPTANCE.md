# TESS shared-backend synchronization acceptance contract

Status: implementation prerequisites only. This is not a claim of working cross-app sync.

- TESS and each standalone application use the same authenticated user identity and canonical module API/data store. Online-first is acceptable; local-only mode remains a separate, explicitly labelled sandbox.
- Do not silently upload local data, merge identities, or overwrite existing cloud records. Provide preview/export/backup and explicit migration approval.
- For optional offline writes, use one versioned mutation contract across modules: stable record ID, client operation ID, base version, server-owned monotonic version, tombstone for deletion. The authenticated server derives the user ID rather than trusting client input.
- Server must atomically apply or reject each operation, persist its idempotency result, return conflicts with current version, and provide a per-user change cursor. Client applies changes transactionally and advances cursor only after commit. Financial balances are derived from the canonical ledger; no last-write-wins on monetary or wear-history mutations.
- Attachments: authenticated content endpoint, scoped object key, checksum, explicit retry; never sync arbitrary local file paths or expose private media URLs publicly.
- No hosted deployment until real JWT validation, TLS, storage durability, database backups, and cross-user isolation pass. Test-only development tokens require explicit TESS_ALLOW_DEV_TOKENS=1; do not enable it on a public server.
- Use the agreed no-paid-service target. Choose a provider and verify persistent disk/database, network limits, backups, and deployment credentials before using private real data.

## Mandatory acceptance

1. Create a record in TESS; retrieve it in standalone app A using the same signed-in account; update it in A, refresh TESS, observe the same record and values.
2. Reverse direction and repeat for each of the three modules, including secure photos, grouped wear history, and transaction edits/deletions.
3. Confirm account B cannot read, mutate, list, or retrieve any account A record or media.
4. Replay the same operation twice: only one business effect. Simulate concurrent edits, interrupted writes, airplane mode, deletion, and restart; no silent data loss or duplicate ledger entries.
5. Verify backup/restore to a disposable database and migration preview before any real personal data moves.
6. Build and install separate debug package IDs without replacing TESS or uninstalling existing apps; test physical device via Maestro and record logs.

Open gaps: hosted database configuration and deployment, full remote adapters for the standalone apps, shared mutation/change-feed implementation and actual conflict-handling integration, device verification. Do not mark synchronized until the end-to-end tests above pass.
