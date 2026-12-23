#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <feature_name> [--with-integration] [--with-maestro]"
  exit 2
fi

FEATURE_NAME="$1"
shift

WITH_INTEGRATION=false
WITH_MAESTRO=false

for arg in "$@"; do
  case "$arg" in
    --with-integration) WITH_INTEGRATION=true ;;
    --with-maestro) WITH_MAESTRO=true ;;
    *)
      echo "Unknown option: $arg"
      exit 2
      ;;
  esac
done

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER_DIR="$ROOT_DIR/flutter_app"
LOG_DIR="$ROOT_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/test_feature_${FEATURE_NAME}.log"

exec > >(tee "$LOG_FILE") 2>&1

echo "========================================"
echo "TESS Feature Verification: $FEATURE_NAME"
echo "Timestamp: $(date -Iseconds)"
echo "========================================"

cd "$FLUTTER_DIR"

mapfile -t TEST_FILES < <(find test -type f -name "*${FEATURE_NAME}*_test.dart" | sort)

if [ "${#TEST_FILES[@]}" -eq 0 ]; then
  echo "ERROR: No test files found matching '*${FEATURE_NAME}*_test.dart' under flutter_app/test/."
  exit 1
fi

echo "Discovered ${#TEST_FILES[@]} test file(s):"
printf '  - %s\n' "${TEST_FILES[@]}"

echo ""
echo "=== [1/4] Dart Format Check (feature test files) ==="
dart format --output=none --set-exit-if-changed "${TEST_FILES[@]}"

echo ""
echo "=== [2/4] Static Analysis (feature test files) ==="
flutter analyze --no-fatal-infos "${TEST_FILES[@]}"

echo ""
echo "=== [3/4] Running Feature Tests ==="
flutter test --reporter=expanded "${TEST_FILES[@]}"

if [ "$WITH_INTEGRATION" = true ]; then
  echo ""
  echo "=== [4/4] Running Integration Tests ==="
  mapfile -t INT_FILES < <(find integration_test -type f -name "*${FEATURE_NAME}*_test.dart" 2>/dev/null | sort)
  if [ "${#INT_FILES[@]}" -eq 0 ]; then
    echo "ERROR: No integration test files found matching '*${FEATURE_NAME}*_test.dart'."
    exit 1
  fi
  flutter test "${INT_FILES[@]}"
else
  echo ""
  echo "=== [4/4] Integration Tests Skipped (pass --with-integration to run) ==="
fi

if [ "$WITH_MAESTRO" = true ]; then
  echo ""
  echo "=== [Optional] Running Maestro Flows ==="
  "$ROOT_DIR/scripts/test_maestro.sh" "$FEATURE_NAME"
fi

echo ""
echo "SUCCESS: Feature '$FEATURE_NAME' verified. Log saved to $LOG_FILE"

