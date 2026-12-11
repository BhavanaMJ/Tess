# Document 5: Future Module Development Checklist

> Use this checklist as a mandatory **Definition of Done** gate before merging any new TESS module (e.g., **Piggy**, **Legal Assistant**, **Personal Knowledge Management**, **Personal Growth**).

---

## 1. Module Structure & Boundaries
- [ ] Module resides in its own isolated package (`backend/app/modules/<module_name>/` or equivalent isolated `api/`, `services/`, `schemas/`, `repositories/` structure).
- [ ] Module has **zero imports** from other domain modules' internal files, private variables, or `api/` routers.
- [ ] Cross-module interactions use only explicit public interfaces (`shared/contracts/` DTOs or `platform/events`).
- [ ] No module-specific database/business logic is placed inside `app/core/`.

## 2. API & Contracts
- [ ] Module exposes all routes under a single versioned namespace: `/api/v1/<module_name>/`.
- [ ] Router prefixes are consistent (relative sub-paths in module router, root prefix mounted in `main.py`).
- [ ] All inputs and outputs use module-specific Pydantic schemas (never raw DB rows or `dict` leaks).
- [ ] All protected endpoints use `Depends(get_current_user)` and `get_user_id(user)` from `app/core/auth.py` (no duplicated auth logic).
- [ ] Authorization checks verify `user_id` ownership on every resource read/write/delete.

## 3. Database & Data Ownership
- [ ] All tables are prefixed or clearly namespaced to the module (e.g., `piggy_transactions`, `legal_documents`).
- [ ] Schema is defined in a numbered, idempotent migration file (`backend/migrations/...`).
- [ ] Database queries live in the module's repository/service layer—never inside `api/` route handlers.
- [ ] Zero direct `.table("<other_module_table>")` reads or writes.
- [ ] No cross-module SQL foreign keys that would block future database extraction.
- [ ] Works in local-first development mode (SQLite or local PostgreSQL) without requiring paid cloud services.

## 4. Platform Integration
- [ ] AI/LLM/Vision calls go through `platform/ai_gateway` (supporting Ollama local-first + OpenRouter), not custom `requests` clients.
- [ ] Core non-AI CRUD/domain workflows function cleanly even when the TESS AI engine is offline or disabled.
- [ ] File/document/media storage uses `platform/storage` abstraction rather than hardcoded `__file__`-relative paths.
- [ ] Notifications use `platform/notifications` rather than module-local stubs.
- [ ] Module-specific configuration is documented in `.env.example` and typed via `pydantic-settings`.

## 5. Testing & Quality
- [ ] **Unit tests** cover core business logic and validation rules without network or DB dependencies.
- [ ] **Repository/DB tests** verify CRUD, filtering, and user isolation.
- [ ] **API integration tests** cover happy paths, validation errors (422), auth failures (401/403), and not-found (404).
- [ ] **Boundary check** confirms no forbidden cross-module imports or table accesses.
- [ ] **Full regression suite** (`pytest`) passes after adding the module.

## 6. Extraction Readiness
- [ ] All dependencies are declared in `backend/requirements.txt` (or module extras).
- [ ] Frontend feature slice (e.g., `flutter_app/lib/features/<module_name>/`) communicates strictly via `/api/v1/<module_name>/*` and can be pointed to a standalone base URL.

