# 04 — Notification Standard

## Architecture
`PlatformNotificationService` (`backend/app/platform/notifications.py`) provides a unified notification layer without requiring Firebase or paid push services in local development.

## Capabilities
- **Categories:** `SYSTEM`, `FINANCE`, `WARDROBE`, `LEGAL`, `PRODUCTIVITY`, `PROACTIVE`, `SECURITY`.
- **Priorities:** `LOW`, `MEDIUM`, `HIGH`, `URGENT`.
- **State & History:** Per-user notification store supporting `send()`, `list_for_user(unread_only, category)`, and `mark_read()`.
- **Optional Push Adapter (`BasePushProvider`):** If an external provider (e.g., FCM) is configured and succeeds, `delivery_status` is `PUSH_SENT`. If unconfigured or failing, the notification is still persisted in-app (`IN_APP_ONLY` / `PUSH_ERROR_IN_APP_SAVED`) and logged with masked `user_id`.

