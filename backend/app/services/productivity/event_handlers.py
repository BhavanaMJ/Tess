"""Productivity module event subscribers.

Listens to domain events from other modules (such as Agent) and records
them in productivity_events so other modules never write directly to
Productivity's internal database tables.
"""

from typing import Any, Dict, Optional
from app.platform.events import DomainEvent, event_bus

_EVENT_TYPE_MAP = {
    "agent.plan.completed": "ACTION_COMPLETED",
    "agent.plan.failed": "ACTION_FAILED",
}


def handle_agent_plan_event(event: DomainEvent, context: Optional[Dict[str, Any]] = None) -> None:
    supabase = (context or {}).get("supabase")
    if supabase is None:
        return
    event_type = _EVENT_TYPE_MAP.get(event.event_name, event.event_name.upper())
    supabase.table("productivity_events").insert({
        "user_id": event.user_id,
        "source": "tess_agent",
        "event_type": event_type,
        "payload": event.payload,
    }).execute()


def register_productivity_event_handlers() -> None:
    event_bus.subscribe("agent.plan.completed", handle_agent_plan_event)
    event_bus.subscribe("agent.plan.failed", handle_agent_plan_event)


register_productivity_event_handlers()
