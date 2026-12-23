# TESS Automated Testing Guidelines

## 1. Directory Structure

```text
flutter_app/
  test/
    unit/          # Fast pure-Dart & repository/service unit tests
    widget/        # Screen and component widget tests
    database/      # sqflite_common_ffi schema, migration & CRUD tests
    integration/   # Cross-component headless integration tests
    fixtures/      # Deterministic test data (test_fixtures.dart)
    helpers/       # Reusable test wrappers & mocktail re-exports (pump_app.dart)
    *_test.dart    # Existing module test suites (preserved)
  integration_test/
    app_smoke_test.dart
.maestro/
  smoke/           # App launch smoke flows
  flows/           # End-to-end UI navigation flows
scripts/
  analyze.sh       # Formatting report & flutter analyze
  test_feature.sh  # Feature-scoped format, analyze & test runner
  test_all.sh      # Full regression suite runner
  test_maestro.sh  # Maestro device/emulator UI runner
docs/testing/
  ENVIRONMENT_AUDIT.md
  TESTING_GUIDELINES.md
  FEATURE_TEST_TEMPLATE.md
  TEST_RESULTS.md
  GITHUB_PROJECT_SETUP.md
```

---

## 2. Required 16-Step Feature Testing Workflow

Every TESS feature must follow this exact sequence:

1. Inspect existing implementation.
2. Understand feature requirements.
3. Prepare implementation plan.
4. Identify affected files and database tables.
5. Define acceptance criteria.
6. Implement only the approved feature.
7. Run formatting (`dart format`).
8. Run static analysis (`./scripts/analyze.sh`).
9. Run relevant unit tests.
10. Run widget tests where applicable.
11. Run database tests where applicable (`sqflite_common_ffi`).
12. Run integration/UI tests where applicable (`integration_test/` and `.maestro/`).
13. Fix failures.
14. Run regression tests (`./scripts/test_all.sh`).
15. Generate a feature test report using `docs/testing/FEATURE_TEST_TEMPLATE.md`.
16. Commit only after successful verification and approval.

**Hard Rule:** Never proceed to another feature when the current feature has unresolved release-blocking test failures.

---

## 3. Required Test Coverage Per Feature

Each feature test suite should cover, where applicable:
- Successful operation (happy path)
- Invalid input & validation errors
- Empty states
- Duplicate records / uniqueness constraints
- Persistence after application restart
- Update and deletion
- Database errors / constraint failures
- Offline operation / fallback behavior
- Permission failures (camera, storage, etc.)
- Regression scenarios

---

## 4. Automated Test Commands

```bash
# 1. Static analysis & format check
./scripts/analyze.sh

# 2. Feature-specific tests (format + analyze + matching *_test.dart)
./scripts/test_feature.sh <feature_name>
./scripts/test_feature.sh <feature_name> --with-integration --with-maestro

# 3. Full regression suite
./scripts/test_all.sh

# 4. Maestro UI tests (requires connected Android device or running emulator)
./scripts/test_maestro.sh smoke
./scripts/test_maestro.sh login_to_signup_navigation
```

---

## 5. Android Emulator & Device Setup

- **Physical Device:** Currently connected via ADB (`RZCT80EQGAH`, Samsung SM M536B, Android 12 API 31). Ready for Maestro and `flutter run`.
- **Optional Emulator Setup (not auto-downloaded to preserve bandwidth):**
  ```bash
  ~/Android/Sdk/cmdline-tools/latest/bin/sdkmanager "emulator" "system-images;android-34;google_apis;x86_64"
  ~/Android/Sdk/cmdline-tools/latest/bin/avdmanager create avd -n tess_api34 -k "system-images;android-34;google_apis;x86_64" -d "pixel_6"
  ```

