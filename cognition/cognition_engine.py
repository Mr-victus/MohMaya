"""
Cognition engine — STUB for future LLM-based reasoning.

Listens for COGNITION_REQUESTED events and produces
dummy INTENT_PRODUCED events. No actual intelligence here;
this is a placeholder to prove the event wiring works.

In the future, this is the ONLY place where LLM calls will live.
"""

from core.event_bus import EventBus
from core.events import Event, EventType
from pressureParameters import DEFAULT_INTENT


class CognitionEngine:
    """
    Stub cognition engine.

    Receives COGNITION_REQUESTED events and responds with
    a dummy INTENT_PRODUCED event. Real reasoning will be
    added in a later phase.
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus
        self._requests_processed: int = 0

        self._bus.subscribe(EventType.COGNITION_REQUESTED, self._on_cognition_requested)

    @property
    def requests_processed(self) -> int:
        return self._requests_processed

    # ── Event handlers ───────────────────────────────────────

    def _on_cognition_requested(self, event: Event) -> None:
        """
        Respond to a cognition request with a dummy intent.

        Future implementation will call an LLM here.
        """
        agent_id = event.payload.get("agent_id", "unknown")
        self._requests_processed += 1

        self._bus.emit(Event(
            type=EventType.INTENT_PRODUCED,
            tick=event.tick,
            source="CognitionEngine",
            payload={
                "agent_id": agent_id,
                "intent": DEFAULT_INTENT,
                "reasoning": "stub -- no LLM connected",
            },
        ))
