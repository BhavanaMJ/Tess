# ADR-004: Explicit Inter-Module Communication

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** Currently, `api/endpoints.py` imports `api/companion.py`, `api/productivity.py`, and `api/future.py` directly, and `api/proactive.py` imports `api/future.py`. Other cross-module interactions happen implicitly via shared database tables.
- **Decision:**
  1. Synchronous cross-module queries must go through explicit application service interfaces and versioned DTOs (`shared/contracts/`), never via API-to-API imports or direct table reads.
  2. Asynchronous side effects and cross-module notifications must use a lightweight in-process event bus with a standardized envelope (`event_id`, `event_name`, `event_version`, `source_module`, `user_id`, `timestamp`, `payload`).
  3. External message brokers (RabbitMQ, Kafka, NATS, Redis Streams) are explicitly deferred until multi-process or multi-service deployment requires them.
- **Consequences:**
  - Decouples `agent` from `productivity_events` and prepares `future`/`proactive` to react to events from upcoming modules like `piggy` (`piggy.transaction.created`, `piggy.budget.exceeded`).
  - Zero new infrastructure dependencies required today.

