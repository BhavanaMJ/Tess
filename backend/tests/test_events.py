"""Tests for in-process domain event bus and AgentService decoupling."""

from app.platform.events import DomainEvent, InProcessEventBus, event_bus
import app.services.productivity.event_handlers  # noqa: F401
from tests.test_agent import MockSupabaseClient


def test_in_process_event_bus_publish_subscribe():
    bus = InProcessEventBus()
    received = []

    def handler(ev: DomainEvent, ctx=None):
        received.append((ev.event_name, ev.source_module, ev.payload, ctx))

    bus.subscribe("piggy.transaction.created", handler)
    event = DomainEvent(
        event_name="piggy.transaction.created",
        source_module="piggy",
        user_id="user-1",
        payload={"amount": 42.0},
    )
    bus.publish(event, context={"trace": "ok"})

    assert len(received) == 1
    assert received[0][0] == "piggy.transaction.created"
    assert received[0][1] == "piggy"
    assert received[0][2] == {"amount": 42.0}
    assert received[0][3] == {"trace": "ok"}


def test_agent_events_persisted_via_productivity_subscriber():
    supabase = MockSupabaseClient()
    ev = DomainEvent(
        event_name="agent.plan.completed",
        source_module="agent",
        user_id="user-123",
        payload={"plan_id": "plan-1", "results": []},
    )
    event_bus.publish(ev, context={"supabase": supabase})

    rows = supabase.table("productivity_events").select("*").execute().data
    assert len(rows) == 1
    assert rows[0]["event_type"] == "ACTION_COMPLETED"
    assert rows[0]["source"] == "tess_agent"
    assert rows[0]["payload"]["plan_id"] == "plan-1"
