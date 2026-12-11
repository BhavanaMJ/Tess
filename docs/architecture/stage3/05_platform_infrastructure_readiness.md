# Deliverable 5: Platform Infrastructure Readiness Assessment

| Capability | Existing Implementation | Readiness | Minimum Missing Interface for New Modules |
| :--- | :--- | :---: | :--- |
| **Authentication & Authorization** | `app/core/auth.py` (`get_current_user`, `get_user_id`, `get_optional_user_id`, `get_supabase_client`) | **Ready** | None for monolith. Gate dev-token bypass behind `ENVIRONMENT=development` before production deployment. |
| **Configuration Management** | `app/core/config.py` (`Settings` via `pydantic-settings`) | **Ready** | Add optional nested config groups per new module (e.g., `PiggySettings`, `LegalSettings`) without coupling core `Settings`. |
| **Event Infrastructure** | `app/platform/events.py` (`DomainEvent`, `InProcessEventBus`, `event_bus`) | **Ready** | None for in-process monolith; swap `InProcessEventBus` for outbox/broker only upon extraction. |
| **AI Provider Gateway** | `app/services/ai/` (`BaseAIProvider`, `get_ai_provider()`, `OllamaProvider`, `OpenRouterProvider`) + `wardrobe/vision_provider.py` | **Partial** | Define `BaseVisionProvider` / `AIModelRouter` interface in `platform/` so future modules (e.g., Legal document OCR/LLM) reuse one gateway; **must remain optional** so non-AI modules (Piggy CRUD) run without AI. |
| **File Storage Abstraction** | Hardcoded `MEDIA_ROOT` in `wardrobe/capture_service.py` | **Gap** | Introduce a minimal `StorageBackend` protocol (`save`, `open`, `delete`, `url`) with `LocalDiskStorage` default for Legal Assistant / PKM document uploads. |
| **Notification Infrastructure** | `app/services/proactive/notification_service.py` (log-only stub) | **Gap** | Promote a thin `NotificationDispatcher` interface to `app/platform/notifications.py` so Piggy (`budget.exceeded`) and Wardrobe can emit alerts without importing `proactive/`. |

