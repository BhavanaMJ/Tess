#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAESTRO_DIR="$ROOT_DIR/.maestro"
export PATH="$PATH:$HOME/.maestro/bin"

if ! command -v maestro >/dev/null 2>&1; then
  echo "ERROR: Maestro CLI not found. Install from https://maestro.mobile.dev/"
  exit 1
fi

if ! command -v adb >/dev/null 2>&1; then
  echo "ERROR: adb not found in PATH."
  exit 1
fi

CONNECTED_DEVICES=$(adb devices | awk 'NR>1 && $2=="device" {print $1}')
if [ -z "$CONNECTED_DEVICES" ]; then
  echo "ERROR: No connected Android device or running emulator found via 'adb devices'."
  exit 1
fi

TARGET="${1:-smoke}"
if [ "$TARGET" = "smoke" ]; then
  FLOW_PATH="$MAESTRO_DIR/smoke"
elif [ -e "$MAESTRO_DIR/flows/${TARGET}.yaml" ]; then
  FLOW_PATH="$MAESTRO_DIR/flows/${TARGET}.yaml"
elif [ -e "$MAESTRO_DIR/${TARGET}" ]; then
  FLOW_PATH="$MAESTRO_DIR/${TARGET}"
else
  echo "ERROR: Maestro flow or directory not found for target '$TARGET'."
  exit 1
fi

echo "Running Maestro against connected device(s):"
echo "$CONNECTED_DEVICES"
maestro test "$FLOW_PATH"

