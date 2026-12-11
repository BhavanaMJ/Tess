"""Lightweight in-process domain event bus for TESS Modular Monolith.

Implements the standardized event envelope defined in ADR-004 and
docs/architecture/02_tess_architecture_standard.md without requiring
external message brokers (RabbitMQ, Kafka, NATS, Redis Streams).
"""

from collections import defaultdict, deque
from datetime import datetime, timezone
import inspect
import logging
from typing import Any, Callable, DefaultDict, Deque, Dict, List, Optional, Set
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


class EventPublishResult(BaseModel):
    event_id: str
    event_name: str
    handlers_invoked: int = 0
    handlers_succeeded: int = 0
    handlers_failed: int = 0
    deduplicated: bool = False
    errors: List[str] = Field(default_factory=list)


EventHandler = Callable[[DomainEvent, Optional[Dict[str, Any]]], Any]


class InProcessEventBus:
    """In-process publish/subscribe bus with ordering, deduplication, and observability."""

    def __init__(self, max_seen_ids: int = 2048) -> None:
        self._subscribers: DefaultDict[str, List[EventHandler]] = defaultdict(list)
        self._seen_queue: Deque[str] = deque(maxlen=max_seen_ids)
        self._seen_set: Set[str] = set()

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        if handler not in self._subscribers[event_name]:
            self._subscribers[event_name].append(handler)

    def _mark_seen(self, event_id: str) -> bool:
        """Returns True if event_id was already processed (duplicate)."""
        if event_id in self._seen_set:
            return True
        if len(self._seen_queue) == self._seen_queue.maxlen:
            evicted = self._seen_queue.popleft()
            self._seen_set.discard(evicted)
        self._seen_queue.append(event_id)
        self._seen_set.add(event_id)
        return False

    def publish(
        self,
        event: DomainEvent,
        context: Optional[Dict[str, Any]] = None,
        *,
        deduplicate: bool = True,
        raise_on_error: bool = False,
    ) -> EventPublishResult:
        if deduplicate and self._mark_seen(event.event_id):
            logger.info("[EventBus] Duplicate event %s (%s) skipped.", event.event_name, event.event_id)
            return EventPublishResult(
                event_id=event.event_id,
                event_name=event.event_name,
                deduplicated=True,
            )

        result = EventPublishResult(event_id=event.event_id, event_name=event.event_name)
        for handler in self._subscribers.get(event.event_name, ()):
            result.handlers_invoked += 1
            try:
                if inspect.iscoroutinefunction(handler):
                    raise RuntimeError(
                        f"Async handler {getattr(handler, '__name__', handler)} requires publish_async()"
                    )
                handler(event, context)
                result.handlers_succeeded += 1
            except Exception as exc:
                result.handlers_failed += 1
                err_msg = f"{getattr(handler, '__name__', str(handler))}: {exc}"
                result.errors.append(err_msg)
                logger.error(
                    "[EventBus] Handler failure for %s (%s): %s",
                    event.event_name,
                    event.event_id,
                    err_msg,
                )
                if raise_on_error:
                    raise
        return result

    async def publish_async(
        self,
        event: DomainEvent,
        context: Optional[Dict[str, Any]] = None,
        *,
        deduplicate: bool = True,
        raise_on_error: bool = False,
    ) -> EventPublishResult:
        if deduplicate and self._mark_seen(event.event_id):
            logger.info("[EventBus] Duplicate event %s (%s) skipped.", event.event_name, event.event_id)
            return EventPublishResult(
                event_id=event.event_id,
                event_name=event.event_name,
                deduplicated=True,
            )

        result = EventPublishResult(event_id=event.event_id, event_name=event.event_name)
        for handler in self._subscribers.get(event.event_name, ()):
            result.handlers_invoked += 1
            try:
                if inspect.iscoroutinefunction(handler):
                    await handler(event, context)
                else:
                    handler(event, context)
                result.handlers_succeeded += 1
            except Exception as exc:
                result.handlers_failed += 1
                err_msg = f"{getattr(handler, '__name__', str(handler))}: {exc}"
                result.errors.append(err_msg)
                logger.error(
                    "[EventBus] Async handler failure for %s (%s): %s",
                    event.event_name,
                    event.event_id,
                    err_msg,
                )
                if raise_on_error:
                    raise
        return result


event_bus = InProcessEventBus()
