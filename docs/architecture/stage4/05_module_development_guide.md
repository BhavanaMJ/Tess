# 05 — Module Development Guide

Every new TESS module lives under `backend/app/modules/<module_name>/` with strict isolation:

```text
backend/app/modules/<module_name>/
  __init__.py          # Exports ModuleDescriptor
  config.py            # Module-scoped BaseSettings (env_prefix="<MODULE>_")
  README.md            # Endpoints, tables, manual registration snippet
  api/router.py        # FastAPI APIRouter (Depends(get_current_user), get_user_id)
  domain/entities.py   # Pure dataclasses / domain rules
  repositories/        # Base<Module>Repository + SQLite/InMemory implementations
  services/            # Business logic + platform event publishing
  schemas/             # Pydantic v2 request/response models
  tests/               # Unit + API isolation tests
```

## Mandatory Rules
1. **API Namespace:** Mount at `/api/v1/<module_name>` via `ModuleDescriptor` + `ModuleRegistry`.
2. **Database Ownership:** Prefix all tables `<module_name>_*`; never query another module's `.table(...)`.
3. **Authentication:** Always use `app.core.auth.get_current_user` and `get_user_id`.
4. **Testing:** Include unit tests, API CRUD tests, and multi-tenant user isolation tests.

