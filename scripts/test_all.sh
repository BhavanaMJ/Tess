#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER_DIR="$ROOT_DIR/flutter_app"
LOG_DIR="$ROOT_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/test_all.log"

STRICT_FORMAT=false
WITH_MAESTRO=false

for arg in "$@"; do
  case "$arg" in
    --strict-format) STRICT_FORMAT=true ;;
    --with-maestro) WITH_MAESTRO=true ;;
    *)
      echo "Unknown option: $arg"
      echo "Usage: $0 [--strict-format] [--with-maestro]"
      exit 2
      ;;
  esac
done

exec > >(tee "$LOG_FILE") 2>&1

echo "========================================"
echo "TESS Full Test & Quality Suite"
echo "Timestamp: $(date -Iseconds)"
echo "========================================"

if [ "$STRICT_FORMAT" = true ]; then
  "$ROOT_DIR/scripts/analyze.sh" --strict-format
else
  "$ROOT_DIR/scripts/analyze.sh"
fi

cd "$FLUTTER_DIR"
echo ""
echo "=== [3/3] Running Full Flutter Test Suite ==="
flutter test --reporter=compact

if [ "$WITH_MAESTRO" = true ]; then
  echo ""
  echo "=== [Optional] Running Maestro Smoke Suite ==="
  "$ROOT_DIR/scripts/test_maestro.sh" smoke
fi

echo ""
echo "SUCCESS: Full test suite completed. Log saved to $LOG_FILE"

