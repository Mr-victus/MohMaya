"""
Economy engine — stub economy for the MohMaya simulation.

Tracks simple prices and a job market.
Reacts to TICK_STARTED by updating economic state
and emitting ECONOMY_UPDATED.
"""

import random

from core.event_bus import EventBus
from core.events import Event, EventType
from pressureParameters import INITIAL_PRICES, JOBS, PRICE_JITTER


class EconomyEngine:
    """
    Stub economy that tracks commodity prices and job availability.

    Each tick, prices fluctuate slightly and a snapshot is emitted
    as an ECONOMY_UPDATED event.
    """

    def __init__(self, event_bus: EventBus, seed: int = 42) -> None:
        self._bus = event_bus
        self._rng = random.Random(seed)
        self._prices: dict[str, float] = dict(INITIAL_PRICES)
        self._available_jobs: list[str] = list(JOBS)

        self._bus.subscribe(EventType.TICK_STARTED, self._on_tick_started)

    # ── Public read-only access ──────────────────────────────

    @property
    def prices(self) -> dict[str, float]:
        return dict(self._prices)

    @property
    def available_jobs(self) -> list[str]:
        return list(self._available_jobs)

    # ── Event handlers ───────────────────────────────────────

    def _on_tick_started(self, event: Event) -> None:
        """Update prices with small random jitter each tick."""
        for commodity in self._prices:
            delta = self._rng.uniform(-PRICE_JITTER, PRICE_JITTER)
            self._prices[commodity] = max(1.0, self._prices[commodity] + delta)

        self._bus.emit(Event(
            type=EventType.ECONOMY_UPDATED,
            tick=event.tick,
            source="EconomyEngine",
            payload={
                "prices": {k: round(v, 2) for k, v in self._prices.items()},
                "jobs": self._available_jobs,
            },
        ))
