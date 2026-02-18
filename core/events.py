"""
Event definitions for the MohMaya simulation kernel.

All inter-engine communication flows through events.
Events are immutable data carriers — they describe what happened,
not what should happen.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(str, Enum):
    """All recognized event types in the simulation."""

    # -- Tick events --
    TICK_STARTED = "TICK_STARTED"
    TICK_ENDED = "TICK_ENDED"

    # -- Core agent events --
    AGENT_CREATED = "AGENT_CREATED"
    AGENT_NEEDS_UPDATED = "AGENT_NEEDS_UPDATED"

    # -- World events --
    WORLD_UPDATED = "WORLD_UPDATED"
    WORLD_RESOURCES_UPDATED = "WORLD_RESOURCES_UPDATED"
    BIRTH_CONDITION_MET = "BIRTH_CONDITION_MET"
    BIRTH_OCCURRED = "BIRTH_OCCURRED"
    DEATH_OCCURRED = "DEATH_OCCURRED"

    # -- Agent lifecycle events --
    AGENT_BORN = "AGENT_BORN"
    AGENT_AGED = "AGENT_AGED"
    AGENT_STARVING = "AGENT_STARVING"
    AGENT_DIED = "AGENT_DIED"

    # -- Survival events --
    HUNGER_CRITICAL = "HUNGER_CRITICAL"
    HUNGER_RECOVERED = "HUNGER_RECOVERED"

    # -- Survival / world interaction events --
    FOOD_CONSUMED = "FOOD_CONSUMED"
    FOOD_UNAVAILABLE = "FOOD_UNAVAILABLE"
    FOOD_PRODUCED = "FOOD_PRODUCED"          # Phase 2.5

    # -- Reproduction events (Phase 2.8) --
    REPRODUCTION_INITIATED = "REPRODUCTION_INITIATED"
    PREGNANCY_STARTED = "PREGNANCY_STARTED"
    CHILD_BORN = "CHILD_BORN"

    # -- Economy events --
    ECONOMY_UPDATED = "ECONOMY_UPDATED"

    # -- Memory & cognition events --
    MEMORY_RECORDED = "MEMORY_RECORDED"
    COGNITION_REQUESTED = "COGNITION_REQUESTED"
    INTENT_PRODUCED = "INTENT_PRODUCED"


@dataclass(frozen=True)
class Event:
    """
    Base event for all simulation communication.

    Attributes:
        type: The kind of event (from EventType enum).
        tick: The simulation tick when this event was created.
        source: Name of the engine that emitted this event.
        payload: Arbitrary data associated with the event.
    """

    type: EventType
    tick: int
    source: str
    payload: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"[tick={self.tick}] {self.type.value} from {self.source}"
