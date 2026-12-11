# Document 4: Microservices Extraction Roadmap

> **Goal:** Maintain a clean Modular Monolith today while ensuring any major module can be extracted into an independent service with minimal business-logic changes.  
> **Rule:** Do **not** extract any module into a microservice until independent scaling, deployment cadence, or team isolation requires it.

---

## 1. Standard 6-Step Extraction Playbook

Extracting any TESS module `<M>` follows six deterministic steps:

1. **Package Isolation:** Move `modules/<M>/` (API, domain, services, repositories, schemas, tests) into its own deployable FastAPI service repository/container.
2. **Database Extraction:** Provision a dedicated PostgreSQL (or SQLite) instance for `<M>`'s owned tables (`wardrobe_*`, `piggy_*`, etc.), migrate schema + data, and keep `user_id` as an external identity reference rather than a cross-DB foreign key.
3. **API Contract Preservation:** Keep `/api/v1/<M>/*` routes and Pydantic request/response schemas identical so Flutter/Desktop clients require only a base URL or API Gateway route update.
4. **Interface Swap:** Replace any in-process service calls to/from `<M>` with typed HTTP/REST clients or asynchronous domain events via the platform event bus.
5. **Platform Gateway & Identity Integration:** Validate JWTs issued by the TESS Identity Provider (`core/auth`) at the API Gateway or inside `<M>`'s auth middleware; route shared AI/Storage/Notification calls through TESS platform endpoints or SDKs.
6. **Standalone Frontend Capability:** Enable `<M>`'s Flutter/web feature slice (e.g., `flutter_app/lib/features/wardrobe/`) to point to `<M>`'s standalone base URL via `AppConfig` without requiring TESS Chat/Companion/Futures.

---

## 2. Module-by-Module Extraction Assessment

### Smart Wardrobe (`wardrobe`) — Complexity: **Low**
- **Repository Evidence:**
  - **Zero cross-domain imports:** `backend/app/services/wardrobe/` and `backend/app/api/wardrobe*.py` do not import `productivity`, `future`, `proactive`, `companion`, or `agent`.
  - **Already has standalone Flutter feature:** `flutter_app/lib/features/wardrobe/` is cleanly separated into `domain/`, `data/`, and `presentation/`.
  - **Self-contained tables:** `wardrobe_*`, `laundry_*`, `outfit*`, `weather_cache`, `wishlist_items`.
- **Blockers to Resolve First:**
  1. Relocate `LocalWardrobeDB` from `backend/app/core/local_db.py` into the `wardrobe` module.
  2. Eliminate private `_SESSION_WARDROBE_STORE` and `_SESSION_CALENDAR_WEAR_STORE` imports in `insights_service.py` and `wishlist_service.py`.
  3. Replace duplicated `get_optional_user_id` in `api/wardrobe_capture.py` with shared JWT verification.
  4. Abstract `MEDIA_ROOT` local disk storage (`app/services/wardrobe/capture_service.py`) behind a storage interface so a standalone container can use mounted volumes or S3/Supabase Storage.

### Productivity Intelligence (`productivity`) — Complexity: **Medium**
- **Repository Evidence:**
  - `services/productivity/` (`service.py`, `base.py`, `openproject.py`) is internally clean and only accesses `productivity_connections`, `productivity_tasks`, `productivity_events`.
- **Blockers to Resolve First:**
  1. `future/behavioral_model.py` and `future/evaluation.py` directly query `productivity_tasks` and `productivity_events`.
  2. `agent/service.py` directly inserts into `productivity_events`.
  3. `tools/builtin/openproject.py` imports `OpenProjectProvider` directly.
  - **Resolution:** Expose a read API/interface on `ProductivityService` and replace `agent/service.py`'s direct table insert with an `agent.plan.completed` / `agent.plan.failed` event.

### Living Companion (`companion`) — Complexity: **Medium**
- **Repository Evidence:**
  - Owns `companion_preferences`, `companion_routines`, `companion_milestones`, `companion_activity`.
- **Blockers to Resolve First:**
  1. `api/endpoints.py` directly imports `PersonalityEngine` and `MemoryContinuityEngine` and calls `get_companion_service`.
  2. `companion/service.py` reads/writes the `memories` table, which is also mutated by `services/db.py` (`DBService`).

### Autonomous Agent & Tools (`agent`, `tools`) — Complexity: **Medium**
- **Repository Evidence:**
  - Owns `agent_plans`, `agent_steps`, `action_confirmations`.
- **Blockers to Resolve First:**
  1. `agent/service.py` (lines 175, 195) writes directly to `productivity_events`.
  2. `future/behavioral_model.py` and `future/intervention_effectiveness.py` query `agent_plans` directly.
  3. `tools/builtin/openproject.py` couples directly to `productivity.openproject`.

### Future Intelligence (`future`) & Proactive (`proactive`) — Complexity: **High**
- **Repository Evidence:**
  - `future` reads across 4 modules' tables (`productivity_tasks`, `productivity_events`, `interventions`, `agent_plans`) and imports `ProductivityService` and `app.schemas.productivity`.
  - `proactive` imports `api.future.get_future_service` and `FutureService`, reads `profiles`, and its `interventions` table is queried directly by `future`.
- **Why High:** Both modules act as **cross-domain intelligence aggregators**. They should remain in the core TESS monolith longest, or consume event-sourced read projections once an event bus is introduced.

### Planned Modules: Piggy, Legal Assistant, PKM — Complexity: **Low (by design)**
- **Design Target:** Built from day one with zero cross-module DB access, isolated `/api/v1/<module>/*` namespaces, `platform/ai_gateway` + `platform/storage` adapters, and event-bus integration.
- **Piggy Extraction Path:**
  1. Move `modules/piggy/` to a standalone FastAPI service.
  2. Migrate `piggy_*` tables (`transactions`, `budgets`, `savings_goals`, `financial_analytics`) to Piggy's dedicated PostgreSQL DB.
  3. Keep `/api/v1/piggy/*` contracts unchanged.
  4. Replace in-process `EventBus.publish("piggy.budget.exceeded", ...)` with HTTP webhook or message broker event for TESS Proactive/Companion consumption.
  5. Reuse TESS JWT auth middleware and standalone Flutter/web Piggy UI.

