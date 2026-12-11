# Document 2: TESS Architecture Standard

> **Architecture Style:** Modular Monolith with Microservices Extraction Readiness  
> **Applies To:** All existing and future TESS backend modules (`backend/app/`)

---

## 1. Modular Monolith Principles

1. **Single Primary Deployment:** TESS runs as one FastAPI application (`backend/app/main.py`) with isolated internal domain modules.
2. **Strict Module Ownership:** Each domain module owns its API routes, schemas/contracts, domain models, business services, repositories/data access, module-specific configuration, and tests.
3. **No Premature Distribution:** Do not introduce separate microservices, distributed databases, or external message brokers (RabbitMQ, Kafka, Redis Streams) until scale, team, or deployment isolation requirements justify them.
4. **Local-First & Zero-Cost Default:** Every module must support local development without paid cloud dependencies (SQLite/local Postgres + Ollama/local ML models where applicable).

---

## 2. Target Logical Backend Organization

Adapted to the existing `backend/app/` layout (preserving working code until explicitly refactored):

```text
backend/app/
  core/                   # Cross-cutting kernel: config, auth, security, logging, exceptions
  platform/               # Shared platform capabilities (AI gateway, storage, notifications, events)
  modules/                # Isolated domain modules
    wardrobe/             # api/, domain/, services/, repositories/, schemas/, tests/
    piggy/                # (Planned) Personal Finance
    legal/                # (Planned) Legal Assistant
    productivity/         # Productivity Intelligence
    future/               # Future Intelligence & Behavioral Modeling
    proactive/            # Proactive Decision & Intervention Engine
    companion/            # Living Companion & Memory Continuity
    agent/                # Autonomous Agent & Tool Execution
    knowledge/            # (Planned) Personal Knowledge Management
  shared/                 # Versioned cross-module DTO contracts & pure utilities
  main.py                 # Composition root: wires core, platform, and module routers
```

---

## 3. Dependency Rules

1. **Allowed Dependencies:**
   - `modules/<name>` -> `core/*`
   - `modules/<name>` -> `platform/*`
   - `modules/<name>` -> `shared/*`
   - `modules/<A>` -> `modules/<B>.public` (explicit public service interface or DTO contract only)
2. **Forbidden Dependencies:**
   - **No API-to-API imports** (e.g., `api/endpoints.py` must never import `get_future_service` from `api/future.py`).
   - **No cross-module internal imports** (never import another module's private helpers, `_SESSION_*` stores, or internal repositories).
   - **No cross-module database access** (never call `.table("<other_module_table>")` directly).
   - **No circular dependencies** between modules.
   - **No `core/` -> `modules/` imports** (`core/` must never host module-specific logic like `LocalWardrobeDB`).
   - **No business logic in `platform/` or `shared/`** (prevent dumping-ground anti-pattern).

---

## 4. API Conventions

1. **Consistent Namespacing:** Every module owns a single root prefix mounted in `main.py`:
   - `/api/v1/wardrobe/*`
   - `/api/v1/piggy/*`
   - `/api/v1/legal/*`
   - `/api/v1/productivity/*`
   - `/api/v1/future/*`
   - `/api/v1/proactive/*`
   - `/api/v1/companion/*`
   - `/api/v1/agent/*`
   - `/api/v1/knowledge/*`
2. **Router Prefix Rule:** Module routers must define relative sub-paths (e.g., `/outfits`, `/laundry`), and `main.py` mounts the module root prefix (`/api/v1/<module>`). Do not mix full `/api/v1/...` prefixes inside sub-routers.
3. **Contract Isolation:** API routes must accept and return Pydantic request/response schemas—never raw database rows or internal ORM/dict structures.
4. **Auth & Authorization:** All protected routes must use `Depends(get_current_user)` and `get_user_id(user)` from `app/core/auth.py`. Never duplicate token parsing in module routers.

---

## 5. Database Ownership & Migration Standard

1. **Table Ownership:** Every table belongs to exactly one module (or `core` for `profiles`, `user_devices`, `device_tokens`).
2. **Repository Boundary:** Database queries (Supabase or SQLite) must live in module repositories/services—never inside `app/api/` route handlers.
3. **No Cross-Module Writes or Joins:** Module A must never `INSERT`, `UPDATE`, `DELETE`, or `SELECT` Module B's tables directly. Cross-module data is fetched via Module B's public application service interface or cached from domain events.
4. **Migrations:** All schema changes (Supabase PostgreSQL and local SQLite) must be tracked as numbered, idempotent SQL migration files (`backend/migrations/<module>/001_init.sql` or `NNN_<module>_<desc>.sql`).
5. **PostgreSQL Extraction Readiness:** Avoid cross-module SQL foreign keys (store `user_id` and external entity IDs as UUID/TEXT references rather than hard cross-domain FK constraints where extraction is planned).

---

## 6. Shared Platform Infrastructure

| Platform Component | Responsibility |
| :--- | :--- |
| `core/auth` | JWT verification, `get_current_user`, `get_user_id`, environment-guarded dev-token bypass. |
| `core/config` | Base `Settings` + module-scoped nested settings (`WardrobeSettings`, `PiggySettings`, etc.). |
| `core/logging` | `SensitiveDataMasker` and structured logging. |
| `platform/ai_gateway` | Unified text + vision + embedding gateway (`Ollama`, `OpenRouter`, local neural fallback) with model routing and retry/timeout handling via `httpx`. |
| `platform/storage` | Abstracted media/document storage (`LocalDiskStorage` for local-first, `SupabaseStorage` / S3-compatible for cloud). |
| `platform/notifications` | Unified push/desktop/in-app notification dispatcher (promoted out of `proactive/`). |
| `platform/events` | Lightweight in-process typed event bus for decoupled async workflows. |

---

## 7. Event Communication Standard

Start with **in-process synchronous service calls** for immediate queries and an **in-process async event bus** for side effects. Every domain event must conform to:

```json
{
  "event_id": "uuid-v4",
  "event_name": "piggy.transaction.created",
  "event_version": "1.0",
  "source_module": "piggy",
  "user_id": "uuid",
  "timestamp": "2026-12-11T15:42:00Z",
  "payload": {}
}
```

**Naming Convention:** `<module>.<entity>.<past_tense_verb>` (e.g., `wardrobe.garment.created`, `wardrobe.outfit.created`, `piggy.transaction.created`, `piggy.budget.exceeded`, `productivity.task.completed`, `agent.plan.completed`).

**Future Broker Path:** Because events are already serialized JSON envelopes with `event_id`, `event_version`, and `source_module`, swapping the in-process `EventBus` implementation for Redis Streams, NATS, or RabbitMQ later requires zero changes to domain publishers/subscribers.

---

## 8. Testing Requirements

Every module must maintain:
1. **Unit Tests:** Pure business logic without network or DB dependencies.
2. **Repository / DB Tests:** CRUD and query behavior against SQLite or mocked/test DB.
3. **API Integration Tests:** FastAPI `TestClient` tests covering auth, validation, and status codes.
4. **Contract Tests:** Verification of cross-module public interface schemas and event payloads.
5. **Boundary Tests:** Static import checks verifying no forbidden cross-module imports or `.table()` accesses.
6. **Regression Gate:** Existing module tests must pass after any change.

