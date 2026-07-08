"""Domain events for loose coupling between components."""
from src.domain.events.event_bus import EventBus, Event

__all__ = ["EventBus", "Event"]
