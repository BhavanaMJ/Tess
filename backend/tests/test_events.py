"""Tests for in-process domain event bus reliability and AgentService decoupling."""

import logging
from unittest.mock import MagicMock
import pytest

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
    res = bus.publish(event, context={"trace": "ok"})

    assert res.handlers_invoked == 1
    assert res.handlers_succeeded == 1
    assert res.handlers_failed == 0
    assert len(received) == 1
    assert received[0][0] == "piggy.transaction.created"
    assert received[0][1] == "piggy"
    assert received[0][2] == {"amount": 42.0}
    assert received[0][3] == {"trace": "ok"}


def test_event_bus_ordering_and_duplicate_deduplication():
    bus = InProcessEventBus()
    order = []
    bus.subscribe("test.ordered", lambda ev, ctx: order.append(("h1", ev.payload["seq"])))
    bus.subscribe("test.ordered", lambda ev, ctx: order.append(("h2", ev.payload["seq"])))

    ev1 = DomainEvent(event_id="evt-1", event_name="test.ordered", source_module="test", user_id="u1", payload={"seq": 1})
    ev2 = DomainEvent(event_id="evt-2", event_name="test.ordered", source_module="test", user_id="u1", payload={"seq": 2})

    r1 = bus.publish(ev1)
    r1_dup = bus.publish(ev1)
    r2 = bus.publish(ev2)

    assert not r1.deduplicated
    assert r1_dup.deduplicated
    assert r1_dup.handlers_invoked == 0
    assert not r2.deduplicated
    assert order == [("h1", 1), ("h2", 1), ("h1", 2), ("h2", 2)]


def test_event_bus_subscriber_exception_isolation_and_raise_mode(caplog):
    bus = InProcessEventBus()
    called = []

    def bad_handler(ev, ctx):
        raise RuntimeError("boom")

    def good_handler(ev, ctx):
        called.append(ev.event_id)

    bus.subscribe("test.err", bad_handler)
    bus.subscribe("test.err", good_handler)

    with caplog.at_level(logging.ERROR):
        res = bus.publish(DomainEvent(event_name="test.err", source_module="test", user_id="u1"))
    assert res.handlers_invoked == 2
    assert res.handlers_failed == 1
    assert res.handlers_succeeded == 1
    assert len(called) == 1
    assert "boom" in res.errors[0]

    with pytest.raises(RuntimeError, match="boom"):
        bus.publish(
            DomainEvent(event_name="test.err", source_module="test", user_id="u1"),
            raise_on_error=True,
        )


@pytest.mark.asyncio
async def test_event_bus_async_publish():
    bus = InProcessEventBus()
    seen = []

    async def async_handler(ev, ctx):
        seen.append(ev.event_name)

    bus.subscribe("test.async", async_handler)
    res = await bus.publish_async(DomainEvent(event_name="test.async", source_module="test", user_id="u1"))
    assert res.handlers_succeeded == 1
    assert seen == ["test.async"]


def test_agent_events_persisted_via_productivity_subscriber():
    supabase = MockSupabaseClient()
    ev = DomainEvent(
        event_name="agent.plan.completed",
        source_module="agent",
        user_id="user-123",
        payload={"plan_id": "plan-1", "results": []},
    )
    res = event_bus.publish(ev, context={"supabase": supabase})
    assert res.handlers_failed == 0

    rows = supabase.table("productivity_events").select("*").execute().data
    assert len(rows) == 1
    assert rows[0]["event_type"] == "ACTION_COMPLETED"
    assert rows[0]["source"] == "tess_agent"
    assert rows[0]["payload"]["plan_id"] == "plan-1"


def test_agent_event_persistence_failure_logged_and_reported(caplog):
    failing_supabase = MagicMock()
    failing_supabase.table.return_value.insert.return_value.execute.side_effect = RuntimeError("DB down")

    ev = DomainEvent(
        event_name="agent.plan.failed",
        source_module="agent",
        user_id="user-123",
        payload={"plan_id": "plan-err"},
    )
    with caplog.at_level(logging.ERROR):
        res = event_bus.publish(ev, context={"supabase": failing_supabase})

    assert res.handlers_failed == 1
    assert "DB down" in res.errors[0]
