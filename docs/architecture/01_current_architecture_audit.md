# Document 1: Current Architecture Audit

> **Status:** Stage 1 Architectural Assessment (Read-Only Inspection)  
> **Scope:** `backend/`, `flutter_app/`, `desktop/`, `mobile/`, `scripts/`, `docs/`

---

## 1. Existing Architecture Overview

TESS is currently a **FastAPI monolith** (`backend/app/main.py`) backed by **Supabase (PostgreSQL + Auth + RLS)** and a **local SQLite database** (`backend/app/data/wardrobe.sqlite3` managed by `LocalWardrobeDB` in `backend/app/core/local_db.py`), serving three client codebases:

1. **Flutter App (`flutter_app/`)**: Primary cross-platform client with feature-sliced structure under `lib/features/` (including `wardrobe`, `futures`, `agent`, `tasks`, `interventions`, `voice`, `auth`, `profile`).
2. **Desktop App (`desktop/`)**: Tauri 2 + React 18 + TypeScript + Vite workstation + floating mascot (`desktop/src/mascot/FloatingMascotWindow.tsx`), with 8 panels (`Home`, `Chat`, `Tasks`, `Futures`, `Interventions`, `Agent Activity`, `Memory`, `Settings`). Does **not** include Smart Wardrobe UI.
3. **Mobile App (`mobile/`)**: React Native + Expo (`package.json` present) — legacy/early mobile shell alongside the newer `flutter_app/`.

**Deployment & Runtime:**
- No `Dockerfile` or `docker-compose.yml` exists in the repository.
- Local-first startup is managed via `scripts/start_backend.sh`, `scripts/stop_backend.sh`, `scripts/healthcheck.sh`, `scripts/backup_db.sh`, and `scripts/restore_db.sh`.
- There are **no background task queues** (no Celery, APScheduler, Redis, or FastAPI `BackgroundTasks` in `backend/app/`). Long-running operations such as Smart Capture (`WardrobeCaptureService`) and Bulk Import (`BulkWardrobeImportService`) execute synchronously within HTTP request handlers.

---

## 2. Actual Module Structure

### Implemented Backend Modules (`backend/app/`)
| Module | API Router(s) | Service Layer | Schemas | Storage |
| :--- | :--- | :--- | :--- | :--- |
| **Core / Chat / Memory / Devices** | `api/endpoints.py` (`/api/v1`) | `services/db.py` (`DBService`) | `schemas/chat.py`, `schemas/domain.py` | Supabase: `conversations`, `messages`, `memories`, `user_devices`, `profiles` |
| **Smart Wardrobe** | `api/wardrobe.py`, `wardrobe_capture.py`, `wardrobe_import.py`, `wardrobe_laundry.py`, `wardrobe_outfit.py`, `wardrobe_calendar.py`, `wardrobe_insights.py`, `wardrobe_wishlist.py` | `services/wardrobe/` (16 files: `service.py`, `capture_service.py`, `bulk_import_service.py`, `import_service.py`, `catalogue_pack_importer.py`, `laundry_service.py`, `outfit_service.py`, `calendar_service.py`, `weather_service.py`, `insights_service.py`, `wishlist_service.py`, `vision_provider.py`, `segmentation_service.py`, `detector.py`, `color_analyzer.py`, `catalogue_generator.py`) | `schemas/wardrobe.py`, `wardrobe_capture.py`, `wardrobe_import.py`, `laundry.py`, `outfit.py`, `calendar.py`, `insights.py`, `wishlist.py` | Dual-mode: Supabase (`wardrobe_*`, `laundry_*`, `outfit*`, `weather_cache`, `wishlist_items`) + **Local SQLite** (`LocalWardrobeDB`) + JSON/in-memory stores (`_SESSION_WARDROBE_STORE`, `_SESSION_CALENDAR_WEAR_STORE`) + local disk (`backend/app/media/wardrobe/`) |
| **Productivity Intelligence** | `api/productivity.py` (`/api/v1/productivity`) | `services/productivity/` (`service.py`, `base.py`, `openproject.py`) | `schemas/productivity.py` | Supabase: `productivity_connections`, `productivity_tasks`, `productivity_events` |
| **Future Intelligence** | `api/future.py` (`/api/v1/future`) | `services/future/` (12 files: `service.py`, `signals.py`, `pattern_engine.py`, `scenario_engine.py`, `scenario_simulator.py`, `counterfactual_engine.py`, `behavioral_model.py`, `forecaster.py`, `multiple_futures.py`, `evaluation.py`, `intervention_effectiveness.py`, `confidence.py`) | `schemas/future.py` | Supabase: `future_predictions`, `future_events`, `future_scenarios`, `scenario_events`, `counterfactuals`, `behavioral_snapshots`, `prediction_evaluations`, `forecast_model_versions`, `intervention_evaluations` |
| **Proactive Interventions** | `api/proactive.py` (`/api/v1/proactive`) | `services/proactive/` (`intervention_service.py`, `decision_engine.py`, `value_scorer.py`, `cooldown.py`, `notification_service.py`) | `schemas/proactive.py` | Supabase: `interventions` (plus reads `profiles`) |
| **Living Companion** | `api/companion.py` (`/api/v1/companion`) | `services/companion/` (`service.py`, `personality.py`, `routine_engine.py`, `memory_continuity.py`) | `schemas/companion.py` | Supabase: `companion_preferences`, `companion_routines`, `companion_milestones`, `companion_activity` (plus reads/writes `memories`) |
| **Autonomous Agent & Tools** | `api/agent.py` (`/api/v1/agent`) | `services/agent/` (`service.py`, `planner.py`, `executor.py`, `confirmation.py`) & `services/tools/` (`registry.py`, `router.py`, `permissions.py`, `base.py`, `builtin/*`) | `schemas/agent.py` | Supabase: `agent_plans`, `agent_steps`, `action_confirmations` (plus writes `productivity_events`) |
| **Voice & Screen** | `api/voice.py` (`/api/v1/voice`), `api/screen.py` (`/api/v1/screen`) | `services/voice/service.py`, `services/screen/service.py` | Inline / `endpoints` | Stateless / uses `get_ai_provider()` |

### Planned Modules (Not Yet Implemented)
- **Piggy (Personal Finance)**: Does **not** exist anywhere in `backend/`, `flutter_app/`, `desktop/`, or `mobile/`.
- **Legal Assistant**: Does **not** exist in the codebase.
- **Personal Knowledge Management**: Only basic `memories` CRUD (`DBService`, `CompanionService`) exists; no dedicated PKM module.
- **Personal Growth**: Does **not** exist in the codebase.

---

## 3. Current Coupling Problems

Inspection of `from app.` imports and `.table(` calls reveals concrete boundary violations:

1. **API-to-API Dependencies:**
   - `backend/app/api/endpoints.py` imports `get_companion_service` (`app.api.companion`), `get_prod_service` (`app.api.productivity`), and `get_future_service` (`app.api.future`).
   - `backend/app/api/proactive.py` imports `get_future_service` (`app.api.future`).
2. **Service-to-Service / Internal Import Coupling:**
   - `backend/app/api/endpoints.py` directly imports `PersonalityEngine` and `MemoryContinuityEngine` from `app.services.companion.*` instead of going through a single `CompanionService` interface.
   - `backend/app/api/future.py` imports `ProductivityService` directly; `app/services/future/service.py` and `signals.py` import `app.schemas.productivity` (`ProductivitySummary`, `ProductivityTask`).
   - `backend/app/services/tools/builtin/openproject.py` imports `OpenProjectProvider` directly from `app.services.productivity.openproject`.
3. **Intra-Wardrobe Private State Leakage:**
   - `backend/app/services/wardrobe/insights_service.py` imports private module-level dicts `_SESSION_WARDROBE_STORE` (from `wardrobe/service.py`) and `_SESSION_CALENDAR_WEAR_STORE` (from `wardrobe/calendar_service.py`).
   - `backend/app/services/wardrobe/wishlist_service.py` imports `_SESSION_WARDROBE_STORE` and `_normalize_color` / `COLOR_GROUPS` from `insights_service.py`, and inserts directly into `wardrobe_items` instead of calling `WardrobeService`.
4. **Empty Layer Directories:**
   - `backend/app/models/` and `backend/app/repositories/` exist as empty directories; data access is embedded directly inside `services/*` via `self.supabase.table(...)` and `self.local_db`.

---

## 4. Database Ownership Problems

1. **Cross-Module Direct Table Writes & Reads:**
   - `agent/service.py` (lines 175, 195) directly inserts `ACTION_COMPLETED` and `ACTION_FAILED` rows into `productivity_events`.
   - `future/behavioral_model.py`, `future/evaluation.py`, and `future/intervention_effectiveness.py` directly query `productivity_tasks`, `productivity_events`, `interventions`, and `agent_plans` tables via `self.supabase.table(...)`.
   - `companion/service.py` directly reads and writes `memories`, overlapping with `services/db.py` (`DBService`).
   - `proactive/intervention_service.py` directly queries `profiles` (`proactive_enabled`, `minimum_intervention_priority`).
   - `api/endpoints.py` (lines 186, 198) queries `user_devices` directly in the API router, and `api/future.py` (line 128) queries `future_scenarios` directly in the API router.
2. **Misplaced Domain Database in `core/`:**
   - `backend/app/core/local_db.py` (834 lines) is `LocalWardrobeDB`, containing 100% Wardrobe-specific tables (`wardrobe_categories`, `wardrobe_items`, `wardrobe_capture_jobs`, `wardrobe_garment_candidates`, `wardrobe_bulk_import_batches`, `wardrobe_bulk_import_files`, `outfit_plans`, `outfit_calendar_wear_records`, `weather_cache`). It lives in `app/core/` alongside `config.py` and `auth.py`.
3. **Schema & Migration Fragmentation:**
   - `backend/schema.sql` (897 lines) is a monolithic PostgreSQL/Supabase schema, while `backend/migrations/001_*.sql` through `008_*.sql` only cover Wardrobe migrations. Non-wardrobe modules have no incremental migration files.
   - Wardrobe operates a **split-brain persistence model**: Supabase PostgreSQL + SQLite (`LocalWardrobeDB`) + local JSON (`local_wardrobe_store.json`) + in-memory dicts (`_SESSION_WARDROBE_STORE`).

---

## 5. Shared Infrastructure Assessment

| Capability | Current Location & State | Assessment |
| :--- | :--- | :--- |
| **Auth & Identity** | `app/core/auth.py` (`get_current_user`, `get_user_id`, `get_supabase_client`) | **Duplicated:** `app/api/wardrobe_capture.py` (`get_optional_user_id`) duplicates dev-token bypass and Supabase `auth.get_user()` logic. `api/future.py` (`_extract_user_id`) and `api/proactive.py` duplicate user ID extraction instead of using `get_user_id`. |
| **AI Provider Gateway** | `app/services/ai/` (`BaseAIProvider`, `get_ai_provider`, `OllamaProvider`, `OpenRouterProvider`) | **Bypassed:** Only `endpoints.py`, `voice.py`, and `screen.py` use `get_ai_provider()`. Wardrobe (`services/wardrobe/vision_provider.py`) implements its own `GarmentVisionProvider` hierarchy (`MultimodalVisionProvider`, `OllamaVisionProvider`, `LocalNeuralVisionProvider`) using `requests` directly. |
| **Logging** | `app/core/logging_config.py` (`SensitiveDataMasker`, `setup_logging`) | Solid rotating file logger with token/key masking. |
| **Configuration** | `app/core/config.py` (`Settings` via `pydantic-settings`) | Clean, but lacks module-specific config namespaces and does not declare Wardrobe-specific settings (e.g., `MEDIA_ROOT`, `LOCAL_DB_PATH`). |
| **Notifications** | `app/services/proactive/notification_service.py` | Currently a log-only stub (`NotificationService.send_push_notification`), trapped inside `proactive/` instead of `platform/`. |
| **File / Media Storage** | `MEDIA_ROOT` hardcoded in `app/services/wardrobe/capture_service.py` | No platform storage abstraction; paths are computed relative to `__file__` inside `wardrobe/`. |
| **Dependency Manifest** | `backend/requirements.txt` | **Incomplete:** Lists only 9 core packages (`fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `supabase`, `pytest`, `pytest-asyncio`, `python-dotenv`). Omits runtime dependencies used by Wardrobe (`Pillow`, `numpy`, `requests`, `rembg`, `onnxruntime`, etc.). |

---

## 6. Architectural Risks

1. **Router Prefix Inconsistency (`backend/app/main.py`):** Some routers declare `/api/v1/wardrobe/...` internally (`wardrobe_laundry.py`, `wardrobe_outfit.py`, `wardrobe_calendar.py`, `wardrobe_insights.py`, `wardrobe_wishlist.py`) while others receive prefixes in `main.py` (`wardrobe.py`, `wardrobe_capture.py`, `wardrobe_import.py`). Scaling to 10–20 modules will cause route collisions and inconsistent OpenAPI grouping.
2. **Synchronous Blocking on Heavy ML/IO:** Wardrobe image segmentation (U2-Net) and bulk folder imports run synchronously inside FastAPI handlers, risking worker starvation under concurrent requests.
3. **Cross-Module Schema Lock-in:** Because `future` and `agent` directly query `productivity_tasks`, `productivity_events`, `interventions`, and `agent_plans`, extracting any of those modules into a standalone service will break SQL queries.
4. **Global Mutable In-Memory State:** `_SESSION_WARDROBE_STORE` and `_SESSION_CALENDAR_WEAR_STORE` prevent horizontal scaling (multiple workers) and create hidden coupling between Wardrobe sub-services.
5. **Dev-Token Bypass in Production Code:** `app/core/auth.py` and `wardrobe_capture.py` accept hardcoded `dev-token` / `mock-token` strings unconditionally without an environment guard (`ENVIRONMENT=development`).

---

## 7. Existing Strengths

1. **Smart Wardrobe Isolation:** Despite its internal complexity (16 services, 8 API files), **Wardrobe has zero inbound or outbound dependencies on `productivity`, `future`, `proactive`, `companion`, or `agent`** (aside from shared `app.core.auth` and `app.core.config`).
2. **Clean Flutter Feature Structure:** `flutter_app/lib/features/wardrobe/` already follows Clean Architecture (`domain/entities`, `domain/repositories`, `data/models`, `data/repositories`, `data/services`, `presentation/`).
3. **Strong Test Coverage:** 17 backend test files (`backend/tests/`), 22 Flutter test files (`flutter_app/test/`), and 12 Desktop Vitest files (`desktop/src/test/`) provide a solid regression safety net.
4. **Local-First Resilience:** `LocalWardrobeDB` + `Ollama` + `LocalNeuralVisionProvider` (U2-Net + CIELAB) demonstrate a practical, zero-cost, offline-capable architecture.
5. **Explicit Confirmation Layer:** `AgentService` + `ConfirmationService` enforces deterministic human-in-the-loop approval for risky actions.

