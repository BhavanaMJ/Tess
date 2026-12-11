# ADR-002: Independent Domain Ownership

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** Audit of `backend/app/` revealed direct cross-module database access: `agent/service.py` writes to `productivity_events`, `future/behavioral_model.py` and `evaluation.py` read `productivity_tasks`, `interventions`, and `agent_plans`, and `companion/service.py` shares the `memories` table with `DBService`. Additionally, `LocalWardrobeDB` resides in `app/core/local_db.py`.
- **Decision:** Each domain module owns its domain models, business logic, repositories, schemas, and database tables exclusively. A module must never directly read or write another module's internal tables or import its private module-level state (e.g., `_SESSION_WARDROBE_STORE`).
- **Consequences:**
  - Schema changes inside a module (e.g., Wardrobe or Piggy) cannot silently break another module.
  - Existing cross-module queries (`future` -> `productivity`, `agent` -> `productivity_events`) must be migrated over time to explicit service interfaces or domain events.
  - `LocalWardrobeDB` must be relocated from `app/core/` into the Wardrobe module.

