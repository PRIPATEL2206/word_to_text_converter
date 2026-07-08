"""Event bus for decoupled communication between components."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Coroutine
from loguru import logger


@dataclass
class Event:
    """Base event class."""
    name: str
    data: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


# Event name constants
class Events:
    """Event name constants."""
    # Listening state
    LISTENING_STARTED = "listening.started"
    LISTENING_STOPPED = "listening.stopped"
    LISTENING_PAUSED = "listening.paused"
    LISTENING_RESUMED = "listening.resumed"
    LISTENING_ERROR = "listening.error"

    # Transcription
    TRANSCRIPTION_STARTED = "transcription.started"
    TRANSCRIPTION_PARTIAL = "transcription.partial"
    TRANSCRIPTION_COMPLETE = "transcription.complete"
    TRANSCRIPTION_ERROR = "transcription.error"

    # Clipboard
    CLIPBOARD_UPDATED = "clipboard.updated"
    CLIPBOARD_ERROR = "clipboard.error"

    # Paste
    PASTE_EXECUTED = "paste.executed"
    PASTE_ERROR = "paste.error"

    # Audio
    AUDIO_DEVICE_CHANGED = "audio.device_changed"
    AUDIO_DEVICE_LOST = "audio.device_lost"
    AUDIO_LEVEL_UPDATE = "audio.level_update"

    # Settings
    SETTINGS_CHANGED = "settings.changed"
    MODE_CHANGED = "mode.changed"
    PROVIDER_CHANGED = "provider.changed"

    # Application
    APP_STARTED = "app.started"
    APP_SHUTDOWN = "app.shutdown"


EventHandler = Callable[[Event], Coroutine[Any, Any, None]] | Callable[[Event], None]


class EventBus:
    """Publish-subscribe event bus for decoupled communication.

    Supports both sync and async handlers.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """Subscribe to an event.

        Args:
            event_name: Event name to subscribe to.
            handler: Callback function (sync or async).
        """
        if event_name not in self._handlers:
            self._handlers[event_name] = []
        self._handlers[event_name].append(handler)
        logger.debug(f"Subscribed {handler.__name__} to {event_name}")

    def unsubscribe(self, event_name: str, handler: EventHandler) -> None:
        """Unsubscribe from an event."""
        if event_name in self._handlers:
            self._handlers[event_name] = [
                h for h in self._handlers[event_name] if h != handler
            ]

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers.

        Handles both sync and async handlers.
        """
        handlers = self._handlers.get(event.name, [])
        if not handlers:
            return

        logger.debug(f"Publishing {event.name} to {len(handlers)} handlers")

        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        asyncio.ensure_future(handler(event))
                    else:
                        loop.run_until_complete(handler(event))
                else:
                    handler(event)
            except Exception as e:
                logger.error(f"Error in event handler {handler.__name__} for {event.name}: {e}")

    def publish_sync(self, event_name: str, **data: Any) -> None:
        """Convenience method to publish an event synchronously."""
        self.publish(Event(name=event_name, data=data))

    def clear(self) -> None:
        """Remove all subscriptions."""
        self._handlers.clear()
