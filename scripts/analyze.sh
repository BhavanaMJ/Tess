#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER_DIR="$ROOT_DIR/flutter_app"
STRICT_FORMAT=false

for arg in "$@"; do
  case "$arg" in
    --strict-format) STRICT_FORMAT=true ;;
    *)
      echo "Unknown option: $arg"
      echo "Usage: $0 [--strict-format]"
      exit 2
      ;;
  esac
done

cd "$FLUTTER_DIR"

echo "=== [1/2] Dart Format Check ==="
if [ "$STRICT_FORMAT" = true ]; then
  dart format --output=none --set-exit-if-changed lib test integration_test
else
  UNFORMATTED_COUNT=$(dart format --output=none --set-exit-if-changed lib test integration_test 2>&1 | wc -l || true)
  echo "Format check complete (unformatted files across repo: $UNFORMATTED_COUNT; pass --strict-format to fail on legacy files)."
fi

echo "=== [2/2] Flutter Static Analysis ==="
flutter analyze --no-fatal-infos --no-fatal-warnings
