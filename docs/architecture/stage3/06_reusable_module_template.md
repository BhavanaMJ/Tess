# Deliverable 6: Reusable Module Development Standard (Reference Template)

Reference blueprint for all new TESS modules (e.g., **Piggy**, **Legal Assistant**, **Personal Knowledge Management**, **Personal Growth**):

## 1. Backend Directory Layout
```text
backend/app/
  api/<module>.py                  # Thin FastAPI router (relative paths, Pydantic I/O)
  schemas/<module>.py              # Request/Response Pydantic v2 models (ConfigDict)
  services/<module>/
    __init__.py
    local_db.py                    # Module-owned SQLite persistence (local-first)
    repository.py                  # Storage/DB abstraction (SQLite + optional Supabase)
    service.py                     # Pure business logic + domain rules (no FastAPI imports)
    event_handlers.py              # Optional subscribers to platform.events.event_bus
  tests/
    test_<module>_unit.py          # Business logic & validation (no DB/network)
    test_<module>_api.py           # FastAPI TestClient + auth + multi-tenant isolation
backend/migrations/
  NNN_<module>_init.sql            # Numbered, idempotent SQL migration
```

## 2. Standard Integration Rules
- **Router Mounting (`backend/app/main.py`):** Mount with `prefix="/api/v1/<module>"`.
- **Authentication:** Use `user: Any = Depends(get_current_user)` and `user_id = get_user_id(user)` from `app.core.auth`.
- **Database Ownership:** Prefix all tables `<module>_*` (e.g., `piggy_transactions`, `piggy_budgets`). Zero `.table()` access to other modules' tables.
- **AI Independence:** Inject `BaseAIProvider` optionally; core CRUD/analytics must work when `Ollama`/`OpenRouter` are offline.
- **Events:** Publish `DomainEvent(event_name="<module>.<entity>.<verb>", source_module="<module>", user_id=user_id, payload={...})` via `app.platform.events.event_bus`.
- **Configuration & Docs:** Document env vars in `.env.example` and complete [05_future_module_checklist.md](file:///home/bhavanamj/Desktop/Tess/docs/architecture/05_future_module_checklist.md).

## 3. Frontend Integration (`flutter_app/lib/features/<module>/`)
```text
flutter_app/lib/features/<module>/
  domain/{entities,repositories}/
  data/{models,repositories,services}/   # Uses core/network/ApiClient -> /api/v1/<module>/*
  presentation/{controllers,screens,widgets}/
```
Keep all feature API calls scoped to `/api/v1/<module>/*` so the feature slice can target a standalone service URL via `AppConfig`.

