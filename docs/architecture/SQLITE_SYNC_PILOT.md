# SQLite sync pilot — explicit opt-in, not production release

Existing local modes and hosted routes are unchanged in standard builds. This
candidate adds a startup-only synchronization gate for Piggy journal and Orna
wear history. Neither financial transactions nor wardrobe aggregates nor photos
are published by the pilot. Do not use the sync-only service as BACKEND_URL.

The pilot uses a bounded, atomic aggregate snapshot (48 KB client limit,
64 KB server limit) on the existing sync RPC. It stores an immutable pending
operation ID and payload transactionally; if the HTTP response is lost, retries
reuse the ID. Account binding is durable. Local rows are filtered by owner;
incoming owner ID is mapped to the explicit local partition. Incoming changes
and baseline are committed together. Concurrent divergent local and cloud data
stop rather than selecting a winner. There is deliberately no destructive reset
or conflict-resolution override. Existing photos, inventory, financial ledger
and other users' rows are left untouched. Large scopes require row-level/aggregate
sync in a future implementation.

## Pilot build

Use dummy data on separate test devices or fresh debug app installations only.
Compile Piggy or Orna with:
- TESS_SNAPSHOT_SYNC_PILOT=true
- TESS_SYNC_URL=https://tess-sync-staging.onrender.com
- SUPABASE_URL and SUPABASE_ANON_KEY set to the existing project's public URL
  and publishable key (never use a service role key).
- distinct Android standalone package IDs via existing Gradle property.

Launch, choose Connect account, sign in to the same test account, explicitly
confirm Sync now, then Open app offline. Repeat after restarting to transfer
changes. Verify updates and deletes with a second clean device. Normal builds
do not activate this experimental UI.

## Remaining release gates
- Complete Attire consistency groups and media transfer; Piggy financial
  ledger, balances, jars, budgets and other tools must synchronize atomically;
  Orna full catalogue/photos; TESS integrated local data adapters.
- Conflict resolution and larger dataset strategy.
- Verify authenticated live sync on dedicated test account, backup/restore and
  cross-app end-to-end on physical phone. Debug APKs are not production releases.

## Independent recovery
The existing encrypted cloud export can now be recovered offline without
writing anything to Supabase:
`python backend/cloud_sync/backup.py recover-offline /path/to/archive --destination /new/private/location`.
It verifies the encrypted envelope and checksums, refuses existing destinations
and unsafe media paths, then extracts separate module record JSON and media.
This is offline data recovery, not an application database import or a scheduled
backup. Keep the recovered plaintext directory private.

For independent on-device **debug** SQLite backup with USB debugging on:
```bash
# First stop all three apps and leave them stopped during backup.
adb devices
python backend/cloud_sync/android_backup.py create ~/tess-2026-12-31.tessdb \
  --serial YOUR_DEVICE_SERIAL --apps-stopped
python backend/cloud_sync/android_backup.py verify ~/tess-2026-12-31.tessdb
python backend/cloud_sync/android_backup.py recover-offline ~/tess-2026-12-31.tessdb \
  --destination ~/tess-recovery
```
The tool checks for stopped processes, reads each database and sidecar twice,
consolidates WAL/journal using SQLite's backup API on a temporary laptop copy,
checks integrity, encrypts, verifies, and never writes to the phone. It includes
only standalone SQLite databases (not photos, auth sessions, or TESS shell
records). The USB/ADB flow must still be validated on the actual device.

TESS pilot build: use the same three Dart defines and public auth configuration.
The home screen provides a separate **Piggy journal · Sync pilot** tile with an
account-specific test database (the original hosted Piggy is untouched). Orna's
local catalogue opens the same explicit wear-history sync gate with the signed-in
TESS user's partition mapped to the standalone's local partition. Both pilot
routes guard account changes. This covers only these two data scopes; it does
not synchronize full TESS modules, and the physical two-app transfer must be tested.

### Optional daily laptop automation
After **successful real phone backup and recovery**, use the provided
`scripts/backup_tess_android.sh`. It needs ADB, Python dependencies from
`requirements-backup.txt`, and an unlocked Linux Secret Service keyring
(`secret-tool`). Create a strong passphrase in your desktop keyring once:
`secret-tool store --label="TESS Android backup" app tess purpose android-backup`.
Enter the passphrase interactively; record it independently in a password
manager. Do not put it into Git, systemd, or a shell command argument.

Set `TESS_DEVICE_SERIAL`, `TESS_BACKUP_DIR` (private path outside repo), and
optionally `TESS_BACKUP_PYTHON` to the dedicated environment interpreter.
Run `bash scripts/backup_tess_android.sh` manually once. For automation, create
a user systemd oneshot service with these non-secret Environment values and
`ExecStart=/bin/bash /absolute/repo/scripts/backup_tess_android.sh`, and a
matching timer with `OnCalendar=*-*-* 23:30:00`, `Persistent=true`; enable
the timer only after the manual rehearsal. The laptop must be running, USB
debugging authorized, apps stopped, and keyring unlocked at execution time.
If not, the command fails safely. Do not use a timer to stop the apps or delete
old backups automatically. This is an automation-ready script; no actual
timer, phone configuration, or secret was created by the implementation.
