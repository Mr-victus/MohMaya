"""
Memory engine — records events for future retrieval.

Listens for MEMORY_RECORDED events and stores them in an
in-memory list. No vector DB yet — this is Phase 0 scaffolding.
"""

from core.event_bus import EventBus
from core.events import Event, EventType


class MemoryEngine:
    """
    Simple in-memory event store.

    Stores every MEMORY_RECORDED event payload so that
    future cognition systems can query agent history.
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus
        self._memories: list[dict] = []

        self._bus.subscribe(EventType.MEMORY_RECORDED, self._on_memory_recorded)

    # ── Public read-only access ──────────────────────────────

    @property
    def memories(self) -> list[dict]:
        """Return a copy of all stored memories."""
        return list(self._memories)

    @property
    def count(self) -> int:
        return len(self._memories)

    # ── Event handlers ───────────────────────────────────────

    def _on_memory_recorded(self, event: Event) -> None:
        """Store the event payload as a memory entry."""
        entry = {
            "tick": event.tick,
            "source": event.source,
            **event.payload,
        }
        self._memories.append(entry)
