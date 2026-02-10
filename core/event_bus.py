"""
In-process event bus for the MohMaya simulation kernel.

All engines communicate exclusively through this bus.
Engines subscribe to event types and the bus dispatches
events synchronously in subscription order.
"""

from collections import defaultdict
from typing import Callable

from core.events import Event, EventType
from core.logger import log_event


# Type alias for an event handler: a callable that accepts an Event
EventHandler = Callable[[Event], None]


class EventBus:
    """
    Simple synchronous publish/subscribe event bus.

    Engines register handlers for specific event types.
    When an event is emitted, all matching handlers are called
    in the order they were registered.
    """

    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._event_log: list[Event] = []
        self._pending: list[Event] = []

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Register a handler for a specific event type."""
        self._subscribers[event_type].append(handler)

    def emit(self, event: Event) -> None:
        """
        Queue an event for dispatch.

        Events are collected during a tick phase and dispatched
        together via flush(), or can be dispatched immediately
        via dispatch().
        """
        self._pending.append(event)

    def dispatch(self, event: Event) -> None:
        """
        Immediately dispatch a single event to all subscribers.

        Also logs the event for observability and records it
        in the event log.
        """
        log_event(event)
        self._event_log.append(event)
        for handler in self._subscribers.get(event.type, []):
            handler(event)

    def flush(self) -> None:
        """
        Dispatch all pending events in FIFO order.

        Handlers may emit new events during dispatch; those
        are collected and flushed in a subsequent pass to
        prevent infinite loops within a single flush.
        """
        max_passes = 10  # safety limit to prevent runaway cascades
        pass_count = 0

        while self._pending and pass_count < max_passes:
            # Swap out the current pending queue so new events
            # emitted by handlers land in a fresh list.
            batch = self._pending
            self._pending = []
            for event in batch:
                self.dispatch(event)
            pass_count += 1

        if self._pending:
            print(f"  [WARNING] Event cascade exceeded {max_passes} passes; "
                  f"{len(self._pending)} events dropped.")
            self._pending.clear()

    @property
    def total_events(self) -> int:
        """Total number of events dispatched so far."""
        return len(self._event_log)

    @property
    def event_log(self) -> list[Event]:
        """Full ordered log of all dispatched events."""
        return list(self._event_log)
