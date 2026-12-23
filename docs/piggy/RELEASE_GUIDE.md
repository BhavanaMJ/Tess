# Piggy — Production Readiness, Setup, Backup & Release Guide

## 1. Architecture Overview
- **Frontend**: Independent Flutter application (`flutter_app/lib/main_piggy.dart`) using the Piggy Pastel design system.
- **Backend**: TESS modular monolith (`backend/app/modules/piggy/`) exposed under `/api/v1/piggy/*`.
- **Database**: Local-first SQLite (`migrations/009_*.sql` through `022_*.sql`), with strict `user_id` isolation.

## 2. Running Locally
- **Backend**:
  ```bash
  cd backend && uvicorn app.main:app --reload --port 8000
  ```
- **Flutter Web**:
  ```bash
  cd flutter_app && flutter run -d chrome -t lib/main_piggy.dart
  ```
- **Flutter Web Release Build**:
  ```bash
  cd flutter_app && flutter build web --no-pub -t lib/main_piggy.dart
  ```

## 3. Database Migrations (009–022)
Migrations `009` through `022` are applied idempotently on `PiggySQLiteRepository` initialization. All Piggy tables are registered in `backend/tests/test_architecture_boundaries.py`.

## 4. Safe SQLite Backup & Restore
Never copy an active SQLite file directly if WAL mode is active. Use SQLite's online backup API:
- **Backup**:
  ```bash
  sqlite3 /path/to/piggy.sqlite3 ".backup '/path/to/piggy_backup_$(date +%F).sqlite3'"
  ```
- **Integrity Check**:
  ```bash
  sqlite3 /path/to/piggy_backup.sqlite3 "PRAGMA integrity_check;"
  ```
- **Restore**: Stop the backend, verify `PRAGMA integrity_check;` returns `ok`, replace the target database file, and restart `uvicorn`.

## 5. Known Limitations
1. **Recurring Transactions (Feature 07)**: Due occurrences are processed on demand via `POST /api/v1/piggy/recurring/process-due` (max `12` occurrences per schedule per call); no automatic background scheduler is active.
2. **Optional AI Explanations (Feature 08)**: Uses local Ollama when configured and available; falls back to deterministic explanations when unavailable.

## 6. Pre-Release Checklist
- [x] All 43 backend & architecture-boundary tests pass.
- [x] `flutter analyze` reports 0 issues.
- [x] All 23 Piggy Flutter widget tests pass.
- [x] `flutter build web --no-pub -t lib/main_piggy.dart` succeeds.
- [ ] Configure production `API_BASE_URL` and TLS reverse proxy before public hosting.

