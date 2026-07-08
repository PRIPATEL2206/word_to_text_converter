"""Tests for the event bus."""
import pytest
import asyncio

from src.domain.events.event_bus import EventBus, Event, Events


class TestEventBus:
    """Tests for EventBus."""

    def test_subscribe_and_publish(self):
        bus = EventBus()
        received = []

        def handler(event: Event):
            received.append(event)

        bus.subscribe("test.event", handler)
        bus.publish(Event(name="test.event", data={"key": "value"}))

        assert len(received) == 1
        assert received[0].data["key"] == "value"

    def test_multiple_subscribers(self):
        bus = EventBus()
        results = []

        bus.subscribe("test", lambda e: results.append("a"))
        bus.subscribe("test", lambda e: results.append("b"))
        bus.publish(Event(name="test"))

        assert results == ["a", "b"]

    def test_unsubscribe(self):
        bus = EventBus()
        results = []

        def handler(e):
            results.append(1)

        bus.subscribe("test", handler)
        bus.publish(Event(name="test"))
        assert len(results) == 1

        bus.unsubscribe("test", handler)
        bus.publish(Event(name="test"))
        assert len(results) == 1  # No new events received

    def test_publish_no_subscribers(self):
        bus = EventBus()
        # Should not raise
        bus.publish(Event(name="no.subscribers"))

    def test_publish_sync_convenience(self):
        bus = EventBus()
        received = []

        bus.subscribe("test", lambda e: received.append(e.data))
        bus.publish_sync("test", message="hello")

        assert received[0]["message"] == "hello"

    def test_clear(self):
        bus = EventBus()
        results = []

        bus.subscribe("test", lambda e: results.append(1))
        bus.clear()
        bus.publish(Event(name="test"))

        assert len(results) == 0

    def test_handler_error_doesnt_crash(self):
        bus = EventBus()
        results = []

        def bad_handler(e):
            raise ValueError("oops")

        def good_handler(e):
            results.append("ok")

        bus.subscribe("test", bad_handler)
        bus.subscribe("test", good_handler)
        bus.publish(Event(name="test"))

        # Good handler still ran despite bad handler error
        assert results == ["ok"]
