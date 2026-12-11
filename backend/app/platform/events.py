"""Lightweight in-process domain event bus for TESS Modular Monolith.

Implements the standardized event envelope defined in ADR-004 and
docs/architecture/02_tess_architecture_standard.md without requiring
external message brokers (RabbitMQ, Kafka, NATS, Redis Streams).
"""

from collections import defaultdict
from datetime import datetime, timezone
import logging
from typing import Any, Callable, DefaultDict, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class DomainEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_name: str
    event_version: str = "1.0"
    source_module: str
    user_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payload: Dict[str, Any] = Field(default_factory=dict)


EventHandler = Callable[[DomainEvent, Optional[Dict[str, Any]]], None]


class InProcessEventBus:
    """Synchronous in-process publish/subscribe bus."""

    def __init__(self) -> None:
        self._subscribers: DefaultDict[str, List[EventHandler]] = defaultdict(list)

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        if handler not in self._subscribers[event_name]:
            self._subscribers[event_name].append(handler)

    def publish(self, event: DomainEvent, context: Optional[Dict[str, Any]] = None) -> None:
        for handler in self._subscribers.get(event.event_name, ()):
            try:
                handler(event, context)
            except Exception as exc:
                logger.warning(
                    "[EventBus] Handler %s failed for %s (%s): %s",
                    getattr(handler, "__name__", str(handler)),
                    event.event_name,
                    event.event_id,
                    exc,
                )


event_bus = InProcessEventBus()
