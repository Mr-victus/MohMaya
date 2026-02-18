"""
Agent data model for the MohMaya simulation.

An agent is a simple entity with an identity, location,
age, gender, and a set of needs that decay over time.
Agents may reproduce biologically (Phase 2.8).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Literal, Optional

from MohMayaValues import (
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


def _random_gender() -> Literal["male", "female"]:
    """Return a random gender — used as default_factory fallback."""
    return random.choice(["male", "female"])


def random_age(rng: random.Random) -> int:
    """Random starting age distributed across life stages (Phase 2.8.5)."""
    bucket = rng.randint(1, 3)
    if bucket == 1:       # young
        return rng.randint(0, 20)
    elif bucket == 2:     # adult
        return rng.randint(21, 60)
    else:                 # elderly
        return rng.randint(61, MAX_AGENT_AGE - 1)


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

    # Phase 2.8: Gender and biological reproduction
    gender: Literal["male", "female"] = field(default_factory=_random_gender)
    is_pregnant: bool = False
    pregnancy_tick_counter: int = 0
    father_id: Optional[str] = None
    mother_id: Optional[str] = None
    last_reproduction_tick: int = -999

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
            "gender": self.gender,
            "is_pregnant": self.is_pregnant,
            "mother_id": self.mother_id,
            "father_id": self.father_id,
            "needs": self.needs.to_dict(),
            "intent": self.current_intent,
        }
