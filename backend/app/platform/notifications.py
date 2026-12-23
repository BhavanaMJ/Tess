"""Reusable Notification Infrastructure for TESS.

Supports in-app notification history, categories, priorities, read/unread state,
and optional external push adapters (e.g., FCM) without requiring paid services
in local development.
"""

from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import datetime, timezone
from enum import Enum
import logging
from typing import Any, DefaultDict, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class NotificationCategory(str, Enum):
    SYSTEM = "SYSTEM"
    FINANCE = "FINANCE"
    WARDROBE = "WARDROBE"
    LEGAL = "LEGAL"
    PRODUCTIVITY = "PRODUCTIVITY"
    PROACTIVE = "PROACTIVE"
    SECURITY = "SECURITY"


class NotificationPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class NotificationCreate(BaseModel):
    user_id: str
    title: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=2000)
    category: NotificationCategory = NotificationCategory.SYSTEM
    priority: NotificationPriority = NotificationPriority.MEDIUM
    metadata: Dict[str, Any] = Field(default_factory=dict)


class NotificationRecord(BaseModel):
    id: str = Field(default_factory=lambda: f"notif_{uuid.uuid4().hex[:12]}")
    user_id: str
    title: str
    message: str
    category: NotificationCategory
    priority: NotificationPriority
    is_read: bool = False
    delivery_status: str = "IN_APP_ONLY"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class BasePushProvider(ABC):
    """Optional external push delivery adapter (e.g., FCM)."""

    @abstractmethod
    def dispatch(self, record: NotificationRecord) -> bool:
        pass


class PlatformNotificationService:
    """User-scoped in-app notification service with optional push adapter."""

    def __init__(self, push_provider: Optional[BasePushProvider] = None) -> None:
        self._push_provider = push_provider
        self._store: DefaultDict[str, List[NotificationRecord]] = defaultdict(list)

    def send(self, payload: NotificationCreate) -> NotificationRecord:
        record = NotificationRecord(
            user_id=payload.user_id,
            title=payload.title,
            message=payload.message,
            category=payload.category,
            priority=payload.priority,
            metadata=payload.metadata,
        )
        if self._push_provider is not None:
            try:
                ok = self._push_provider.dispatch(record)
                record.delivery_status = "PUSH_SENT" if ok else "PUSH_FAILED_IN_APP_SAVED"
            except Exception as exc:
                logger.warning("[Notifications] Push adapter failed for %s: %s", record.id, exc)
                record.delivery_status = "PUSH_ERROR_IN_APP_SAVED"

        self._store[payload.user_id].insert(0, record)
        masked_user = f"{payload.user_id[:6]}***" if len(payload.user_id) > 6 else "***"
        logger.info(
            "[Notifications] user=%s id=%s category=%s priority=%s status=%s",
            masked_user,
            record.id,
            record.category.value,
            record.priority.value,
            record.delivery_status,
        )
        return record

    def list_for_user(
        self,
        user_id: str,
        unread_only: bool = False,
        category: Optional[NotificationCategory] = None,
    ) -> List[NotificationRecord]:
        items = self._store.get(user_id, [])
        if unread_only:
            items = [n for n in items if not n.is_read]
        if category is not None:
            items = [n for n in items if n.category == category]
        return list(items)

    def mark_read(self, user_id: str, notification_id: str) -> NotificationRecord:
        for item in self._store.get(user_id, []):
            if item.id == notification_id:
                item.is_read = True
                return item
        raise KeyError(f"Notification '{notification_id}' not found for user.")


_DEFAULT_NOTIFICATION_SERVICE = PlatformNotificationService()


def get_notification_service() -> PlatformNotificationService:
    return _DEFAULT_NOTIFICATION_SERVICE

