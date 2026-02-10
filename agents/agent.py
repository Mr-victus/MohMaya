"""
Agent data model for the MohMaya simulation.

An agent is a simple entity with an identity, location,
age, and a set of needs that decay over time.
"""

from dataclasses import dataclass, field

from pressureParameters import (
    DECAY_RATE_ENERGY,
    DECAY_RATE_HUNGER,
    DECAY_RATE_SAFETY,
    DECAY_RATE_STATUS,
    DEFAULT_NEED_ENERGY,
    DEFAULT_NEED_HUNGER,
    DEFAULT_NEED_SAFETY,
    DEFAULT_NEED_STATUS,
    MAX_AGENT_AGE,
)


@dataclass
class Needs:
    """
    Basic need levels for an agent.

    Each need ranges from 0.0 (critical) to 100.0 (fully satisfied).
    """

    hunger: float = DEFAULT_NEED_HUNGER
    energy: float = DEFAULT_NEED_ENERGY
    safety: float = DEFAULT_NEED_SAFETY
    status: float = DEFAULT_NEED_STATUS

    def decay(self, rates: dict[str, float] | None = None) -> None:
        """
        Reduce all needs by their decay rates.

        Args:
            rates: Optional per-need decay amounts.
                   Defaults to standard rates if not provided.
        """
        defaults: dict[str, float] = {
            "hunger": DECAY_RATE_HUNGER,
            "energy": DECAY_RATE_ENERGY,
            "safety": DECAY_RATE_SAFETY,
            "status": DECAY_RATE_STATUS,
        }
        r = rates or defaults

        self.hunger = max(0.0, self.hunger - r.get("hunger", 0.0))
        self.energy = max(0.0, self.energy - r.get("energy", 0.0))
        self.safety = max(0.0, self.safety - r.get("safety", 0.0))
        self.status = max(0.0, self.status - r.get("status", 0.0))

    def to_dict(self) -> dict[str, float]:
        return {
            "hunger": round(self.hunger, 1),
            "energy": round(self.energy, 1),
            "safety": round(self.safety, 1),
            "status": round(self.status, 1),
        }


@dataclass
class Agent:
    """
    A single agent in the simulation.

    Agents are created by the AgentEngine and their needs
    are updated each tick. Agents are mortal — they die of
    old age or starvation.
    """

    id: str
    name: str
    age: int = 0
    max_age: int = MAX_AGENT_AGE
    location: str = "village_center"
    alive: bool = True
    needs: Needs = field(default_factory=Needs)

    # Tracks whether agent is currently in hunger-critical state,
    # used for detecting HUNGER_RECOVERED transitions.
    was_hungry_critical: bool = False

    # Cognition gating: sticky intent and cooldown tracking.
    current_intent: str | None = None
    last_cognition_tick: int = -9999

    def summary(self) -> dict:
        """Return a compact dict summary of this agent."""
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "max_age": self.max_age,
            "alive": self.alive,
            "location": self.location,
            "needs": self.needs.to_dict(),
            "intent": self.current_intent,
        }
