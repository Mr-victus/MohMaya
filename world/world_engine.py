"""
World engine -- owns the global state of the simulated world.

Tracks population, food supply, housing capacity, and the
current season. Evaluates birth conditions each tick and
adjusts population in response to birth/death events.
"""

from core.event_bus import EventBus
from core.events import Event, EventType
from pressureParameters import (
    BIRTH_FOOD_THRESHOLD_MULTIPLIER,
    FOOD_PER_AGENT_PER_TICK,
    FOOD_REGEN_RATE,
    HOUSING_CAPACITY,
    INITIAL_FOOD_SUPPLY,
    SEASONS,
    TICKS_PER_SEASON,
)


class WorldEngine:
    """
    Manages the shared world state that all agents inhabit.

    State includes population, food supply, housing capacity,
    and current season. All updates happen in response to events.
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus
        self._population: int = 0
        self._food_supply: float = INITIAL_FOOD_SUPPLY
        self._housing_capacity: int = HOUSING_CAPACITY
        self._season: str = SEASONS[0]
        self._food_at_tick_start: float = self._food_supply

        # React to ticks
        self._bus.subscribe(EventType.TICK_STARTED, self._on_tick_started)
        self._bus.subscribe(EventType.TICK_ENDED, self._on_tick_ended)

        # Track population changes
        self._bus.subscribe(EventType.AGENT_CREATED, self._on_agent_created)
        self._bus.subscribe(EventType.AGENT_BORN, self._on_agent_born)
        self._bus.subscribe(EventType.DEATH_OCCURRED, self._on_death_occurred)

        # React to agent food consumption (Phase 2.0)
        self._bus.subscribe(EventType.FOOD_CONSUMED, self._on_food_consumed)

        # React to agent food production (Phase 2.5)
        self._bus.subscribe(EventType.FOOD_PRODUCED, self._on_food_produced)

    # ── Public read-only access ──────────────────────────────

    @property
    def population(self) -> int:
        return self._population

    @property
    def food_supply(self) -> float:
        return self._food_supply

    @property
    def housing_capacity(self) -> int:
        return self._housing_capacity

    @property
    def season(self) -> str:
        return self._season

    # ── Event handlers ───────────────────────────────────────

    def _on_tick_started(self, event: Event) -> None:
        """Update world state each tick."""
        tick = event.tick

        # Snapshot food at tick start for safety-guard delta check
        self._food_at_tick_start = self._food_supply

        # 1. Advance season
        season_index = (tick // TICKS_PER_SEASON) % len(SEASONS)
        self._season = SEASONS[season_index]

        # 2. Regenerate food (slower in Winter)
        regen = FOOD_REGEN_RATE
        if self._season == "Winter":
            regen *= 0.5
        self._food_supply += regen

        # NOTE: Food consumption is handled exclusively via FOOD_CONSUMED
        # events emitted by AgentEngine. No blanket deduction here.

        # 3. Emit resource update
        self._bus.emit(Event(
            type=EventType.WORLD_RESOURCES_UPDATED,
            tick=tick,
            source="WorldEngine",
            payload={
                "food_supply": round(self._food_supply, 1),
                "housing_capacity": self._housing_capacity,
                "population": self._population,
                "season": self._season,
            },
        ))

        # 4. Evaluate birth conditions
        food_threshold = (
            self._population
            * BIRTH_FOOD_THRESHOLD_MULTIPLIER
            * FOOD_PER_AGENT_PER_TICK
        )
        birth_possible = (
            self._food_supply > food_threshold
            and self._population < self._housing_capacity
        )

        if birth_possible:
            self._bus.emit(Event(
                type=EventType.BIRTH_CONDITION_MET,
                tick=tick,
                source="WorldEngine",
                payload={
                    "food_supply": round(self._food_supply, 1),
                    "food_threshold": round(food_threshold, 1),
                    "population": self._population,
                    "housing_capacity": self._housing_capacity,
                },
            ))

    def _on_tick_ended(self, event: Event) -> None:
        """End-of-tick safety guards and persistent state snapshot."""
        tick = event.tick

        # Defensive: food supply must never be negative
        if self._food_supply < 0:
            print(f"  [WARNING] food_supply is negative ({self._food_supply:.1f}) "
                  f"at end of tick {tick} — clamping to 0")
            self._food_supply = 0.0

        # Warn if food changed by more than ±50 in a single tick
        delta = self._food_supply - self._food_at_tick_start
        if abs(delta) > 50:
            print(f"  [WARNING] food_supply changed by {delta:+.1f} "
                  f"in tick {tick} (start={self._food_at_tick_start:.1f}, "
                  f"end={self._food_supply:.1f})")

        # Emit end-of-tick resource snapshot for persistence verification
        self._bus.emit(Event(
            type=EventType.WORLD_RESOURCES_UPDATED,
            tick=tick,
            source="WorldEngine",
            payload={
                "food_supply": round(self._food_supply, 1),
                "housing_capacity": self._housing_capacity,
                "population": self._population,
                "season": self._season,
            },
        ))

    def _on_agent_created(self, event: Event) -> None:
        """Track population when initial agents are created."""
        self._population += 1

    def _on_agent_born(self, event: Event) -> None:
        """Increment population when a new agent is born."""
        self._population += 1

    def _on_death_occurred(self, event: Event) -> None:
        """Decrement population when an agent dies."""
        self._population = max(0, self._population - 1)

    def _on_food_consumed(self, event: Event) -> None:
        """Deplete food supply when an agent eats (Phase 2.0)."""
        amount = event.payload.get("amount", 0.0)
        self._food_supply = max(0.0, self._food_supply - amount)

        self._bus.emit(Event(
            type=EventType.WORLD_RESOURCES_UPDATED,
            tick=event.tick,
            source="WorldEngine",
            payload={
                "food_supply": round(self._food_supply, 1),
                "housing_capacity": self._housing_capacity,
                "population": self._population,
                "season": self._season,
            },
        ))

    def _on_food_produced(self, event: Event) -> None:
        """Increase food supply when an agent produces food (Phase 2.5)."""
        amount = event.payload.get("amount", 0.0)
        self._food_supply += amount

        self._bus.emit(Event(
            type=EventType.WORLD_RESOURCES_UPDATED,
            tick=event.tick,
            source="WorldEngine",
            payload={
                "food_supply": round(self._food_supply, 1),
                "housing_capacity": self._housing_capacity,
                "population": self._population,
                "season": self._season,
            },
        ))
