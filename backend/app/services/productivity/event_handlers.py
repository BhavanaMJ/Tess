"""Productivity module event subscribers.

Listens to domain events from other modules (such as Agent) and records
them in productivity_events so other modules never write directly to
Productivity's internal database tables.
"""

import logging
from typing import Any, Dict, Optional
from app.platform.events import DomainEvent, event_bus

logger = logging.getLogger(__name__)

_EVENT_TYPE_MAP = {
    "agent.plan.completed": "ACTION_COMPLETED",
    "agent.plan.failed": "ACTION_FAILED",
}


def handle_agent_plan_event(event: DomainEvent, context: Optional[Dict[str, Any]] = None) -> None:
    supabase = (context or {}).get("supabase")
    if supabase is None:
        logger.warning(
            "[ProductivityEvents] Missing supabase client in context for %s (%s); event not persisted.",
            event.event_name,
            event.event_id,
        )
        return
    event_type = _EVENT_TYPE_MAP.get(event.event_name, event.event_name.upper())
    try:
        supabase.table("productivity_events").insert({
            "user_id": event.user_id,
            "source": "tess_agent",
            "event_type": event_type,
            "payload": event.payload,
        }).execute()
    except Exception as exc:
        logger.error(
            "[ProductivityEvents] Failed to persist %s (%s) for user %s: %s",
            event.event_name,
            event.event_id,
            event.user_id,
            exc,
        )
        raise


def register_productivity_event_handlers() -> None:
    event_bus.subscribe("agent.plan.completed", handle_agent_plan_event)
    event_bus.subscribe("agent.plan.failed", handle_agent_plan_event)


register_productivity_event_handlers()
