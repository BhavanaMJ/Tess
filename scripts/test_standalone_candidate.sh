#!/usr/bin/env bash
# Install and smoke-test one correctly identified debug candidate. Never clear
# data, uninstall an app, or accept an unexpected package name.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
module="${1:?Usage: scripts/test_standalone_candidate.sh attire|piggy|orna /path/to/debug.apk}"
apk="${2:?Specify the downloaded APK}"
case "$module" in attire|piggy|orna) ;; *) echo "Unknown module: $module" >&2; exit 2;; esac
package="ai.tess.companion.flutter.$module"
flow="$root/.maestro/standalone/${module}_launch.yaml"
[[ -f "$apk" && -f "$flow" ]] || { echo "Missing APK or module smoke flow" >&2; exit 2; }
export PATH="$PATH:$HOME/.maestro/bin:${ANDROID_HOME:-$HOME/Android/Sdk}/platform-tools"
command -v adb >/dev/null
command -v maestro >/dev/null
sdk="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-$HOME/Android/Sdk}}"
aapt="$(command -v aapt || true)"
if [[ -z "$aapt" ]]; then
  aapt="$(find "$sdk/build-tools" -name aapt -type f 2>/dev/null | sort -V | tail -1)"
fi
[[ -x "$aapt" ]] || { echo "Android aapt missing; cannot verify the package" >&2; exit 2; }
badging="$("$aapt" dump badging "$apk")"
grep -Fq "package: name='$package'" <<< "$badging" || { echo "Incorrect APK package: expected $package" >&2; exit 2; }
mapfile -t devices < <(adb devices | awk '$2=="device" {print $1}')
[[ "${#devices[@]}" == 1 ]] || { echo "Connect exactly one authorized Android device" >&2; exit 2; }
serial="${devices[0]}"
log_dir="$(mktemp -d "$HOME/tess-$module-smoke.XXXXXXXX")"
echo "Device: $serial | Package: $package | Evidence: $log_dir"
adb -s "$serial" install -r "$apk" | tee "$log_dir/install.log"
# A signing conflict is deliberately a hard stop. Do not uninstall to bypass it.
adb -s "$serial" shell pm path "$package" | tee "$log_dir/package.log"
maestro test "$flow" | tee "$log_dir/maestro.log"
adb -s "$serial" exec-out screencap -p > "$log_dir/launch.png"
echo "Smoke passed; evidence: $log_dir"
