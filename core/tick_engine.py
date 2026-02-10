"""
Tick engine — the heartbeat of the MohMaya simulation.

Owns the simulation clock and drives the main loop.
Time advances ONLY here. All other engines react to
TICK_STARTED / TICK_ENDED events.
"""

import time

from core.event_bus import EventBus
from core.events import Event, EventType
from core.logger import log_tick_banner
from pressureParameters import DEFAULT_TICK_DELAY


class TickEngine:
    """
    Drives the simulation forward in discrete ticks.

    Each tick:
      1. Emit TICK_STARTED
      2. Flush the event bus (lets other engines react)
      3. Emit TICK_ENDED
      4. Flush again (lets engines react to end-of-tick)
      5. Optionally sleep for real-time pacing
    """

    def __init__(
        self,
        event_bus: EventBus,
        tick_delay: float = DEFAULT_TICK_DELAY,
    ) -> None:
        self._bus = event_bus
        self._tick: int = 0
        self._tick_delay = tick_delay

    @property
    def current_tick(self) -> int:
        """The most recently completed tick number."""
        return self._tick

    def run(self, num_ticks: int) -> None:
        """
        Execute the main simulation loop for `num_ticks` ticks.

        Each tick is a two-phase cycle:
          Phase 1 — TICK_STARTED + flush (engines do their work)
          Phase 2 — TICK_ENDED   + flush (wrap-up / logging)
        """
        for tick in range(1, num_ticks + 1):
            self._tick = tick
            log_tick_banner(tick)

            # Phase 1: start of tick
            self._bus.dispatch(Event(
                type=EventType.TICK_STARTED,
                tick=tick,
                source="TickEngine",
            ))
            self._bus.flush()

            # Phase 2: end of tick
            self._bus.dispatch(Event(
                type=EventType.TICK_ENDED,
                tick=tick,
                source="TickEngine",
            ))
            self._bus.flush()

            # Real-time pacing (optional)
            if self._tick_delay > 0:
                time.sleep(self._tick_delay)
