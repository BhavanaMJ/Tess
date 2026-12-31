#!/usr/bin/env bash
# Optional unattended laptop backup. Never force-stops apps or writes to phone.
set -euo pipefail
umask 077
: "${TESS_DEVICE_SERIAL:?Set the USB device serial}"
: "${TESS_BACKUP_DIR:?Set a private backup directory outside the repo}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python="${TESS_BACKUP_PYTHON:-python3}"
command -v adb >/dev/null
command -v secret-tool >/dev/null
[[ "$TESS_BACKUP_DIR" == /* ]] || { echo "Backup directory must be absolute." >&2; exit 1; }
mkdir -p -- "$TESS_BACKUP_DIR"
target="$TESS_BACKUP_DIR/tess-$(date -u +%Y%m%dT%H%M%SZ).tessdb"
# Keyring must be unlocked; no secret in arguments, environment, git, or logs.
secret-tool lookup app tess purpose android-backup |
  "$python" "$root/backend/cloud_sync/android_backup.py" create "$target" \
    --serial "$TESS_DEVICE_SERIAL" --apps-stopped --password-stdin
