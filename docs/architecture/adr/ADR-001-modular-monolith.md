# ADR-001: Modular Monolith as the Current Architecture

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** TESS is evolving from a single-purpose AI companion into a Personal AI Operating System spanning Smart Wardrobe, Productivity, Future Intelligence, Proactive Interventions, Autonomous Agent, and upcoming modules (Piggy, Legal Assistant, Personal Knowledge Management, Personal Growth). Currently, `backend/app/main.py` runs as a single FastAPI process with shared Supabase/SQLite access and no container orchestration or message broker.
- **Decision:** Adopt a **Modular Monolith** as TESS's primary backend architecture. All domain modules run in one FastAPI deployment (`backend/app/main.py`) with strict internal package, API, and database boundaries.
- **Alternatives Considered:**
  - *Immediate Microservices:* Rejected due to premature operational overhead (service discovery, distributed tracing, cross-service transactions, multiple deployments) for a local-first system without scaling bottlenecks.
  - *Unstructured Monolith (Status Quo):* Rejected because cross-module `.table()` queries (`agent/service.py` -> `productivity_events`, `future/` -> `productivity_tasks`) and API-to-API imports (`endpoints.py` -> `api/future.py`) will cause severe coupling as TESS scales to 10–20 modules.
- **Consequences:**
  - Simple local-first startup (`scripts/start_backend.sh`) and single-command testing (`pytest`).
  - Enforces discipline through module boundaries and dependency rules without distributed-systems tax.

