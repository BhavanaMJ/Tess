# TESS Development Environment Audit

**Date:** 2026-12-16
**Repository Root:** `/home/bhavanamj/Desktop/Tess`
**Active Branch:** `feature/piggy-financial-journal` (tracking `origin/feature/piggy-financial-journal`)
**Remote:** `origin` -> `git@github.com:BhavanaMJ/Tess.git`

---

## 1. Repository & Git State

- **Flutter Client Directory:** `flutter_app/` (`name: tess`, `version: 1.0.0+1`)
- **Android Application ID:** `ai.tess.companion.flutter` (`flutter_app/android/app/build.gradle`)
- **Working Tree:** Dirty at audit time (modified files in `backend/`, `docs/`, `flutter_app/`, `scripts/`, plus untracked files in `flutter_app/test/piggy_local_*.dart`, `docs/piggy/`, etc.). No existing files were overwritten or committed during this setup.
- **GitHub CLI (`gh`):** Not installed (`gh: command not found`).

---

## 2. SDKs & Toolchain

| Tool | Status | Version / Path | Notes |
|---|---|---|---|
| Flutter | Installed | `3.50.0` (stable) at `/home/bhavanamj/flutter/bin/flutter` | Works cleanly |
| Dart | Installed | `3.14.0` (stable) at `/home/bhavanamj/flutter/bin/dart` | Works cleanly |
| Java / JDK | Installed | OpenJDK `17.0.21.1` at `/usr/bin/java` | Compatible with Gradle & Maestro |
| Android SDK | Installed | `/home/bhavanamj/Android/Sdk` | Platforms: `31, 33, 34, 35, 36`; Build-Tools: `34.0.0, 36.0.0`; `cmdline-tools/latest` |
| ADB | Installed | `/usr/bin/adb` & `~/Android/Sdk/platform-tools/adb` | `flutter doctor` notes 2 `adb` binaries on PATH |
| Physical Android Device | Connected | `SM M536B` (`RZCT80EQGAH`, `android-arm64`, Android 12 / API 31) | Ready for device testing & Maestro |
| Android Emulator | Not Installed | No `emulator/` or `system-images/` in `~/Android/Sdk`; no AVDs in `~/.android/avd` | Available via `sdkmanager`: `emulator` (37.3.10) and `system-images;android-34;google_apis;x86_64` |
| Disk Space | Healthy | `235 GB` free on `/dev/nvme0n1p3` (46% used) | Sufficient for emulator + system image (~4-6 GB) |
| Linux Desktop Toolchain | Incomplete | Missing `clang++`, `cmake`, `ninja` | Not required for Android app development |
| Maestro CLI | Missing (installing) | Checked `maestro` and `~/.maestro/bin/maestro` | Installing to `~/.maestro` in Phase 2 |

---

## 3. Existing Flutter Dependencies & Static Analysis

### `flutter_app/pubspec.yaml`
- **Core dependencies:** `flutter`, `cupertino_icons`, `supabase_flutter`, `http`, `shared_preferences`, `image_picker`, `sqflite`, `path`, `path_provider`, `decimal`
- **Existing `dev_dependencies`:** `flutter_test` (SDK), `flutter_lints: ^3.0.0`, `sqflite_common_ffi: ^2.3.4`
- **Missing `dev_dependencies`:** `integration_test` (SDK), `mocktail` (lightweight mocking without codegen)

### `flutter_app/analysis_options.yaml`
- Includes `package:flutter_lints/flutter.yaml`
- Excludes `build/**`, `android/**`, `web/**`
- Ignores `deprecated_member_use`
- Rules: `prefer_const_constructors: true`, `prefer_const_declarations: true`, `avoid_print: false`

### Baseline Static Analysis (`flutter analyze`)
- 1 warning in `test/wardrobe_phase6_test.dart:124:29` (`dead_null_aware_expression`), 0 errors.

### Baseline Formatting (`dart format --output=none --set-exit-if-changed lib test`)
- 306 lines of unformatted file paths reported across existing `lib/` and `test/`. Per project rules, existing unrelated files are not mass-reformatted; formatting checks in feature scripts target modified/new feature files or run in report mode unless `--strict` is requested.

---

## 4. Existing Tests & CI/CD

- **Test Directory:** `flutter_app/test/` contains 43 `*_test.dart` files + `test_helpers.dart` (`FakeAuthService`).
- **Integration Test Directory:** `flutter_app/integration_test/` did not exist.
- **Baseline Test Suite (`flutter test`):** **271 / 271 tests passed** in 2m 10s.
- **Existing CI Workflows (`.github/workflows/`):**
  - `flutter.yml` (runs `flutter pub get`, `flutter analyze --no-fatal-infos`, `flutter test`, `flutter build web --release --no-tree-shake-icons` on `main`, `staging`, `develop`).
  - `backend.yml`, `desktop.yml` also present.
- **Existing GitHub Templates (`.github/`):**
  - `.github/ISSUE_TEMPLATE/bug_report.md`
  - `.github/ISSUE_TEMPLATE/feature_request.md`
  - `.github/pull_request_template.md`

