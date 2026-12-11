# 01 — Platform Architecture

## Overview
`backend/app/platform/` provides shared, domain-agnostic technical capabilities consumed by TESS domain modules while keeping `backend/app/core/` strictly focused on configuration, authentication, and logging.

## Platform Components
| Component | Module Path | Responsibility |
| :--- | :--- | :--- |
| **AI Gateway** | `app/platform/ai_gateway.py` | Provider-independent routing (`ollama` local-first, optional `openrouter`), fallback handling, latency logging. |
| **Storage Abstraction** | `app/platform/storage.py` | User-scoped file upload/retrieval/deletion/metadata with `LocalDiskStorage` default and `BaseStorageBackend` cloud adapter interface. |
| **Notifications** | `app/platform/notifications.py` | In-app notification store, categories, priorities, read/unread state, and optional `BasePushProvider` adapter. |
| **Event Bus** | `app/platform/events.py` | Standardized `DomainEvent` envelope, FIFO delivery, `event_id` deduplication, `publish_async`. |
| **Module Registry** | `app/platform/module_registry.py` | Declarative `ModuleDescriptor` mounting onto FastAPI with `enabled` toggle support. |

## Dependency Rules
- `modules/*` -> `core/*`, `platform/*` (allowed).
- `platform/*` -> `core/*`, `services/ai/*` (allowed).
- `platform/*` -> `modules/*` (**forbidden** — platform never contains domain business logic).

