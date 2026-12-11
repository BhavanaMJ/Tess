# ADR-003: Shared Platform Infrastructure

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** Shared capabilities are currently fragmented: `app/services/ai/` handles chat/voice/screen, while `wardrobe/vision_provider.py` implements its own OpenRouter/Ollama/U2-Net vision stack; `wardrobe_capture.py` duplicates `core/auth.py` token validation (`get_optional_user_id`); `NotificationService` is a stub inside `services/proactive/`; and `MEDIA_ROOT` is hardcoded inside `wardrobe/capture_service.py`.
- **Decision:** Centralize cross-cutting technical capabilities in `core/` (config, auth, security, logging) and `platform/` (AI gateway, storage abstraction, notifications, event bus). Domain modules must consume these platform abstractions rather than duplicating infrastructure, while `platform/` must remain strictly free of domain business logic.
- **Consequences:**
  - Eliminates duplicated auth and AI client code.
  - Enables uniform observability, token masking (`SensitiveDataMasker`), and local-vs-cloud switching (e.g., `LocalDiskStorage` vs `SupabaseStorage`).

