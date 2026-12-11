# 07 — Platform Integration Guide

## 1. Backend Consumption
Modules inject platform services via FastAPI `Depends(...)` or constructor injection:
- **Auth:** `from app.core.auth import get_current_user, get_user_id`
- **AI:** `from app.platform.ai_gateway import get_ai_gateway, AIRequest`
- **Storage:** `from app.platform.storage import get_storage_backend`
- **Notifications:** `from app.platform.notifications import get_notification_service, NotificationCreate`
- **Events:** `from app.platform.events import event_bus, DomainEvent`

## 2. Frontend & Standalone Coexistence
- **Inside TESS (Flutter):** Each module adds a feature slice under `flutter_app/lib/features/<module>/` (`domain/`, `data/`, `presentation/`) communicating exclusively via `core/network/ApiClient` to `/api/v1/<module>/*` and sharing `core/auth/AuthService` + `shared/widgets/*`.
- **Inside TESS (Desktop):** Feature panels under `desktop/src/screens/` consume the same `/api/v1/<module>/*` endpoints via `desktop/src/services/api.ts`.
- **Standalone Extraction:** Because every module's frontend feature slice only depends on `/api/v1/<module>/*` and standard Bearer JWTs, pointing `AppConfig` to an extracted service URL enables standalone deployment without rewriting UI or domain logic.

