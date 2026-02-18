"""
Agent engine -- manages the agent registry and lifecycle.

Creates agents at startup, decays their needs each tick,
handles aging, death (old age / starvation), hunger-pressure
tracking, and reflexive survival actions (Phase 2.0).

Phase 2.1 adds scarcity coordination: when food cannot feed
all hungry agents, a seeded RNG lottery decides who eats.

Phase 2.5 adds reflexive food production: agents with enough
energy produce food when the world supply is low, spending
energy as a cost.

Phase 2.6 adds self-preserving production: a producing agent
that is starving may immediately eat from the food it just
produced, bypassing the scarcity lottery. Producers are
excluded from the lottery for that tick.

Phase 2.8 adds biological reproduction: gendered agents pair,
mate probabilistically, undergo pregnancy (with penalties),
and produce offspring with lineage tracking.

Phase 2.8.1 removes ecological (world-driven) births.
All births now originate exclusively from biological
reproduction. Housing capacity is a hard population cap.
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from agents.agent import Agent, Needs, random_age
from core.event_bus import EventBus
from core.events import Event, EventType
from core.logger import _output
from MohMayaValues import (
    BIRTH_NAME_POOL,
    COGNITION_COOLDOWN_TICKS,
    CRITICAL_NEED_THRESHOLD,
    DEFAULT_AGENTS,
    EAT_HUNGER_THRESHOLD,
    ENERGY_COST_PER_PRODUCTION,
    ENERGY_RESTORE_PER_MEAL,
    FOOD_PER_EAT,
    FOOD_PRODUCED_PER_ACTION,
    HUNGER_CRITICAL_THRESHOLD,
    HUNGER_DECAY_PER_TICK,
    HUNGER_RECOVERY_PER_EAT,
    MAX_AGENT_AGE,
    PREGNANCY_ENERGY_DRAIN,
    PREGNANCY_HUNGER_PENALTY,
    PREGNANCY_TICKS,
    PRODUCE_FOOD_ENERGY_THRESHOLD,
    PRODUCE_FOOD_HUNGER_THRESHOLD,
    REPRO_ENERGY_COST_FEMALE,
    REPRO_ENERGY_COST_MALE,
    REPRO_COOLDOWN_TICKS,
    REPRO_ENERGY_THRESHOLD,
    REPRO_HUNGER_THRESHOLD,
    REPRO_MAX_AGE,
    REPRO_MIN_AGE,
    REPRO_PROBABILITY,
)

if TYPE_CHECKING:
    from world.world_engine import WorldEngine


class AgentEngine:
    """
    Manages all agents in the simulation.

    Responsibilities:
      - Create initial agents and emit AGENT_CREATED
      - Age agents each tick and emit AGENT_AGED
      - Decay agent needs each tick
      - Biological reproduction: pairing, mating, pregnancy, birth (Phase 2.8)
      - Enforce housing capacity as hard population cap (Phase 2.8.1)
      - Reflexive production: produce food when supply is low (Phase 2.5)
      - Self-preserving eat: producers may eat immediately (Phase 2.6)
      - Scarcity coordination: random selection when food is scarce (Phase 2.1)
      - Track hunger state transitions (critical / recovered)
      - Handle agent death (old age or starvation)
      - Record memory snapshots each tick
      - Request cognition when any need is critical
    """

    def __init__(
        self,
        event_bus: EventBus,
        rng: random.Random,
        world_engine: WorldEngine | None = None,
    ) -> None:
        self._bus = event_bus
        self._world_engine = world_engine
        self._agents: dict[str, Agent] = {}
        self._dead_agents: list[Agent] = []
        self._next_agent_id: int = 13  # starts after agent_12
        self._rng = rng

        self._bus.subscribe(EventType.TICK_STARTED, self._on_tick_started)
        self._bus.subscribe(EventType.INTENT_PRODUCED, self._on_intent_produced)

    # ── Public API ───────────────────────────────────────────

    @property
    def agents(self) -> dict[str, Agent]:
        """Read-only view of the active (alive) agent registry."""
        return dict(self._agents)

    @property
    def dead_agents(self) -> list[Agent]:
        """List of agents that have died during the simulation."""
        return list(self._dead_agents)

    def create_initial_agents(self) -> None:
        """Populate the world with the default set of agents (Phase 2.8.5)."""
        n = len(DEFAULT_AGENTS)

        # Phase 2.8.5: Balanced gender initialization
        genders = ["male"] * (n // 2) + ["female"] * (n - n // 2)
        self._rng.shuffle(genders)

        for i, spec in enumerate(DEFAULT_AGENTS):
            agent = Agent(
                id=spec["id"],
                name=spec["name"],
                location=spec["location"],
                age=random_age(self._rng),
                max_age=MAX_AGENT_AGE,
                needs=Needs(),
                gender=genders[i],
            )
            self._agents[agent.id] = agent

            self._bus.dispatch(Event(
                type=EventType.AGENT_CREATED,
                tick=0,
                source="AgentEngine",
                payload=agent.summary(),
            ))

        # Phase 2.8.5: Initialization logging
        ages = [a.age for a in self._agents.values()]
        male_count = sum(1 for a in self._agents.values() if a.gender == "male")
        female_count = sum(1 for a in self._agents.values() if a.gender == "female")
        _output(f"  [Init] population={len(self._agents)}")
        _output(f"  [Init] age_distribution={ages}")
        _output(f"  [Init] male_count={male_count}")
        _output(f"  [Init] female_count={female_count}")

    # ── Event handlers ───────────────────────────────────────

    def _on_tick_started(self, event: Event) -> None:
        """Process all agents for this tick: age, decay, eat, death."""
        tick = event.tick
        died_this_tick: list[str] = []

        # Snapshot available food for this tick so multiple agents
        # cannot over-consume beyond what the world actually has.
        available_food: float = (
            self._world_engine.food_supply
            if self._world_engine is not None
            else 0.0
        )

        # ── Phase 2.1: Scarcity coordination via random selection ──
        # Compute how many agents the current food supply can feed.
        max_eaters = int(available_food // FOOD_PER_EAT) if self._world_engine else 0

        # Identify all agents that will be hungry AFTER this tick's
        # needs decay (hunger drops by HUNGER_DECAY_PER_TICK each tick).
        hungry_agents = [
            a for a in self._agents.values()
            if max(0.0, a.needs.hunger - HUNGER_DECAY_PER_TICK) < EAT_HUNGER_THRESHOLD
        ]
        scarcity = len(hungry_agents) > max_eaters

        if scarcity:
            # More mouths than food — lottery decides who eats.
            shuffled = list(hungry_agents)
            self._rng.shuffle(shuffled)
            allowed_eaters: set[str] = {a.id for a in shuffled[:max_eaters]}
        else:
            # Enough food for everyone who is hungry.
            allowed_eaters = {a.id for a in hungry_agents}

        # ── Phase 2.8: Biological reproduction ────────────────
        self._process_reproduction(tick)
        self._process_pregnancies(tick)

        # Snapshot the agent list so we can safely remove during iteration
        for agent in list(self._agents.values()):
            # 1. Age the agent
            agent.age += 1
            self._bus.emit(Event(
                type=EventType.AGENT_AGED,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "name": agent.name,
                    "age": agent.age,
                    "max_age": agent.max_age,
                },
            ))

            # 2. Decay needs
            agent.needs.decay()

            # 3. Reflexive food production (Phase 2.6)
            #    Production is evaluated BEFORE lottery eating.
            #    A producer who is starving may immediately self-eat
            #    from the food they just added to the world.
            produced_this_tick = False

            if (
                self._world_engine is not None
                and self._world_engine.food_supply < (self._world_engine.population * 2.0)
                and agent.needs.energy >= PRODUCE_FOOD_ENERGY_THRESHOLD
                and agent.needs.hunger <= PRODUCE_FOOD_HUNGER_THRESHOLD
            ):
                energy_before = agent.needs.energy
                agent.needs.energy = max(
                    0.0, agent.needs.energy - ENERGY_COST_PER_PRODUCTION
                )
                produced_this_tick = True

                self._bus.emit(Event(
                    type=EventType.FOOD_PRODUCED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": agent.id,
                        "name": agent.name,
                        "amount": FOOD_PRODUCED_PER_ACTION,
                        "energy_before": round(energy_before, 1),
                        "energy_after": round(agent.needs.energy, 1),
                    },
                ))

                # Phase 2.6: Self-preserving immediate eat.
                # After producing, if the agent is starving and
                # the world now has enough food, eat immediately.
                if (
                    agent.needs.hunger < EAT_HUNGER_THRESHOLD
                    and self._world_engine.food_supply >= FOOD_PER_EAT
                ):
                    hunger_before = agent.needs.hunger
                    agent.needs.hunger = min(
                        100.0, agent.needs.hunger + HUNGER_RECOVERY_PER_EAT
                    )

                    # Phase 2.8.4: Energy recovery from food consumption
                    energy_before_meal = agent.needs.energy
                    agent.needs.energy = min(
                        100.0, agent.needs.energy + ENERGY_RESTORE_PER_MEAL
                    )
                    _output(
                        f"  [EnergyGain] agent_id={agent.id} "
                        f"energy_before={round(energy_before_meal, 1)} "
                        f"energy_after={round(agent.needs.energy, 1)}"
                    )

                    self._bus.emit(Event(
                        type=EventType.FOOD_CONSUMED,
                        tick=tick,
                        source="AgentEngine",
                        payload={
                            "agent_id": agent.id,
                            "name": agent.name,
                            "amount": FOOD_PER_EAT,
                            "hunger_before": round(hunger_before, 1),
                            "hunger_after": round(agent.needs.hunger, 1),
                            "reason": "self_produced",
                        },
                    ))
                    self._bus.emit(Event(
                        type=EventType.HUNGER_RECOVERED,
                        tick=tick,
                        source="AgentEngine",
                        payload={
                            "agent_id": agent.id,
                            "name": agent.name,
                            "hunger": round(agent.needs.hunger, 1),
                        },
                    ))

            # 3b. Reflexive eat via scarcity lottery (Phase 2.0 + 2.1)
            #     Only non-producers participate in the lottery.
            if not produced_this_tick:
                was_hungry = (
                    self._world_engine is not None
                    and agent.needs.hunger < EAT_HUNGER_THRESHOLD
                )
                if was_hungry:
                    if agent.id in allowed_eaters and available_food >= FOOD_PER_EAT:
                        # Agent won the lottery (or no scarcity) — eat.
                        hunger_before = agent.needs.hunger
                        agent.needs.hunger = min(
                            100.0, agent.needs.hunger + HUNGER_RECOVERY_PER_EAT
                        )
                        available_food -= FOOD_PER_EAT

                        # Phase 2.8.4: Energy recovery from food consumption
                        energy_before_meal = agent.needs.energy
                        agent.needs.energy = min(
                            100.0, agent.needs.energy + ENERGY_RESTORE_PER_MEAL
                        )
                        _output(
                            f"  [EnergyGain] agent_id={agent.id} "
                            f"energy_before={round(energy_before_meal, 1)} "
                            f"energy_after={round(agent.needs.energy, 1)}"
                        )

                        self._bus.emit(Event(
                            type=EventType.FOOD_CONSUMED,
                            tick=tick,
                            source="AgentEngine",
                            payload={
                                "agent_id": agent.id,
                                "name": agent.name,
                                "amount": FOOD_PER_EAT,
                                "hunger_before": round(hunger_before, 1),
                                "hunger_after": round(agent.needs.hunger, 1),
                                "scarcity": scarcity,
                                "reason": "scarcity_lottery",
                            },
                        ))
                        self._bus.emit(Event(
                            type=EventType.HUNGER_RECOVERED,
                            tick=tick,
                            source="AgentEngine",
                            payload={
                                "agent_id": agent.id,
                                "name": agent.name,
                                "hunger": round(agent.needs.hunger, 1),
                            },
                        ))
                    else:
                        # Hungry but denied — determine reason.
                        reason = (
                            "random_selection"
                            if agent.id not in allowed_eaters
                            else "insufficient_supply"
                        )
                        self._bus.emit(Event(
                            type=EventType.FOOD_UNAVAILABLE,
                            tick=tick,
                            source="AgentEngine",
                            payload={
                                "agent_id": agent.id,
                                "name": agent.name,
                                "hunger": round(agent.needs.hunger, 1),
                                "food_supply": round(available_food, 1),
                                "reason": reason,
                            },
                        ))

            # 4. Emit needs update ONCE (reflects final post-eat/produce state)
            self._bus.emit(Event(
                type=EventType.AGENT_NEEDS_UPDATED,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "name": agent.name,
                    **agent.needs.to_dict(),
                },
            ))

            # 5. Death check (old age or starvation)
            cause = self._check_death(agent)
            if cause is not None:
                agent.alive = False
                died_this_tick.append(agent.id)

                self._bus.emit(Event(
                    type=EventType.AGENT_DIED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": agent.id,
                        "name": agent.name,
                        "age": agent.age,
                        "cause": cause,
                    },
                ))
                self._bus.emit(Event(
                    type=EventType.DEATH_OCCURRED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": agent.id,
                        "cause": cause,
                    },
                ))
                self._bus.emit(Event(
                    type=EventType.MEMORY_RECORDED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": agent.id,
                        "type": "death",
                        "cause": cause,
                        "age": agent.age,
                    },
                ))
                continue  # skip further processing for dead agents

            # 6. Hunger state tracking (only for alive agents)
            self._track_hunger(agent, tick)

            # 7. Record a memory of this tick's state
            self._bus.emit(Event(
                type=EventType.MEMORY_RECORDED,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "type": "needs_snapshot",
                    "data": agent.needs.to_dict(),
                },
            ))

            # 8. Request cognition only if gating conditions are met
            needs_critical = self._has_critical_need(agent)
            no_intent = agent.current_intent is None
            cooldown_elapsed = (tick - agent.last_cognition_tick) >= COGNITION_COOLDOWN_TICKS

            if needs_critical and no_intent and cooldown_elapsed:
                self._bus.emit(Event(
                    type=EventType.COGNITION_REQUESTED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": agent.id,
                        "critical_needs": self._get_critical_needs(agent),
                    },
                ))

        # Remove dead agents from the active registry
        for agent_id in died_this_tick:
            dead_agent = self._agents.pop(agent_id)
            self._dead_agents.append(dead_agent)

    def _on_intent_produced(self, event: Event) -> None:
        """Store the intent returned by CognitionEngine on the agent."""
        agent_id = event.payload.get("agent_id", "")
        intent = event.payload.get("intent")

        agent = self._agents.get(agent_id)
        if agent is None:
            return  # agent may have died before intent arrived

        agent.current_intent = intent
        agent.last_cognition_tick = event.tick

    # ── Reproduction helpers (Phase 2.8) ────────────────────

    def _process_reproduction(self, tick: int) -> None:
        """
        Pair eligible males and females and attempt mating.

        Eligibility: alive, age in [REPRO_MIN_AGE, REPRO_MAX_AGE],
        energy >= REPRO_ENERGY_THRESHOLD, hunger >= REPRO_HUNGER_THRESHOLD.
        Females must not already be pregnant.
        Skipped entirely if population is at housing capacity (Phase 2.8.1).
        """
        # Phase 2.8.1: Hard capacity check — skip reproduction if full
        if (
            self._world_engine is not None
            and len(self._agents) >= self._world_engine.housing_capacity
        ):
            _output(
                f"  !! REPRO BLOCKED !! population at capacity "
                f"({len(self._agents)}/{self._world_engine.housing_capacity})"
            )
            return

        eligible_males = [
            a for a in self._agents.values()
            if a.alive
            and a.gender == "male"
            and REPRO_MIN_AGE <= a.age <= REPRO_MAX_AGE
            and a.needs.energy >= REPRO_ENERGY_THRESHOLD
            and a.needs.hunger >= REPRO_HUNGER_THRESHOLD
            and (tick - a.last_reproduction_tick) >= REPRO_COOLDOWN_TICKS
        ]
        eligible_females = [
            a for a in self._agents.values()
            if a.alive
            and a.gender == "female"
            and not a.is_pregnant
            and REPRO_MIN_AGE <= a.age <= REPRO_MAX_AGE
            and a.needs.energy >= REPRO_ENERGY_THRESHOLD
            and a.needs.hunger >= REPRO_HUNGER_THRESHOLD
            and (tick - a.last_reproduction_tick) >= REPRO_COOLDOWN_TICKS
        ]

        self._rng.shuffle(eligible_males)
        self._rng.shuffle(eligible_females)

        pairs = min(len(eligible_males), len(eligible_females))
        successes = 0
        for i in range(pairs):
            male = eligible_males[i]
            female = eligible_females[i]

            if self._rng.random() < REPRO_PROBABILITY:
                successes += 1

                # Deduct energy costs
                male.needs.energy = max(
                    0.0, male.needs.energy - REPRO_ENERGY_COST_MALE
                )
                female.needs.energy = max(
                    0.0, female.needs.energy - REPRO_ENERGY_COST_FEMALE
                )

                # Start pregnancy and set cooldown
                female.is_pregnant = True
                female.father_id = male.id
                female.pregnancy_tick_counter = 0
                male.last_reproduction_tick = tick
                female.last_reproduction_tick = tick

                self._bus.emit(Event(
                    type=EventType.REPRODUCTION_INITIATED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "male_id": male.id,
                        "male_name": male.name,
                        "female_id": female.id,
                        "female_name": female.name,
                    },
                ))
                self._bus.emit(Event(
                    type=EventType.PREGNANCY_STARTED,
                    tick=tick,
                    source="AgentEngine",
                    payload={
                        "agent_id": female.id,
                        "name": female.name,
                        "father_id": male.id,
                    },
                ))

        # Phase 2.8.2: Per-tick reproduction diagnostics
        _output(
            f"  [ReproDebug] eligible_males={len(eligible_males)} "
            f"eligible_females={len(eligible_females)} "
            f"pairs={pairs} successes={successes}"
        )

    def _process_pregnancies(self, tick: int) -> None:
        """
        Advance pregnancy for all pregnant females.

        Each tick: increment counter, apply hunger/energy penalties.
        When counter reaches PREGNANCY_TICKS, deliver the child.
        """
        for agent in list(self._agents.values()):
            if not agent.alive or not agent.is_pregnant:
                continue

            agent.pregnancy_tick_counter += 1

            # Pregnancy penalties
            agent.needs.hunger = max(
                0.0, agent.needs.hunger - PREGNANCY_HUNGER_PENALTY
            )
            agent.needs.energy = max(
                0.0, agent.needs.energy - PREGNANCY_ENERGY_DRAIN
            )

            # Check if pregnancy is due
            if agent.pregnancy_tick_counter >= PREGNANCY_TICKS:
                self._deliver_child(agent, tick)

    def _deliver_child(self, mother: Agent, tick: int) -> None:
        """Create a child agent and reset the mother's pregnancy state."""
        # Phase 2.8.1: Re-check capacity before finalizing birth
        if (
            self._world_engine is not None
            and len(self._agents) >= self._world_engine.housing_capacity
        ):
            _output(
                f"  !! BIRTH BLOCKED !! housing full "
                f"({len(self._agents)}/{self._world_engine.housing_capacity}), "
                f"mother={mother.id}"
            )
            mother.is_pregnant = False
            mother.pregnancy_tick_counter = 0
            mother.father_id = None
            return

        child_id = f"agent_{self._next_agent_id:02d}"
        self._next_agent_id += 1
        child_name = self._rng.choice(BIRTH_NAME_POOL)
        child_gender = self._rng.choice(["male", "female"])

        child = Agent(
            id=child_id,
            name=child_name,
            age=0,
            max_age=MAX_AGENT_AGE,
            location=mother.location,
            gender=child_gender,
            mother_id=mother.id,
            father_id=mother.father_id,
            needs=Needs(
                hunger=self._rng.uniform(70.0, 90.0),
                energy=self._rng.uniform(80.0, 95.0),
                safety=self._rng.uniform(60.0, 80.0),
                status=self._rng.uniform(40.0, 60.0),
            ),
        )

        self._agents[child.id] = child

        stored_father_id = mother.father_id

        # Reset mother's pregnancy state
        mother.is_pregnant = False
        mother.pregnancy_tick_counter = 0
        mother.father_id = None

        self._bus.emit(Event(
            type=EventType.CHILD_BORN,
            tick=tick,
            source="AgentEngine",
            payload={
                "child_id": child.id,
                "child_name": child.name,
                "gender": child_gender,
                "mother_id": mother.id,
                "mother_name": mother.name,
                "father_id": stored_father_id,
            },
        ))
        self._bus.emit(Event(
            type=EventType.AGENT_BORN,
            tick=tick,
            source="AgentEngine",
            payload=child.summary(),
        ))

    # ── Internal helpers ─────────────────────────────────────

    @staticmethod
    def _check_death(agent: Agent) -> str | None:
        """
        Determine if an agent should die this tick.

        Returns the cause of death string, or None if the agent lives.
        """
        if agent.needs.hunger <= 0.0:
            return "starvation"
        if agent.age >= agent.max_age:
            return "old_age"
        return None

    def _track_hunger(self, agent: Agent, tick: int) -> None:
        """Emit hunger state transition events."""
        hunger = agent.needs.hunger

        if hunger < HUNGER_CRITICAL_THRESHOLD and not agent.was_hungry_critical:
            # Entering critical hunger
            agent.was_hungry_critical = True
            self._bus.emit(Event(
                type=EventType.HUNGER_CRITICAL,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "name": agent.name,
                    "hunger": round(hunger, 1),
                },
            ))
            self._bus.emit(Event(
                type=EventType.AGENT_STARVING,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "name": agent.name,
                    "hunger": round(hunger, 1),
                },
            ))
        elif hunger >= HUNGER_CRITICAL_THRESHOLD and agent.was_hungry_critical:
            # Recovered from critical hunger
            agent.was_hungry_critical = False
            self._bus.emit(Event(
                type=EventType.HUNGER_RECOVERED,
                tick=tick,
                source="AgentEngine",
                payload={
                    "agent_id": agent.id,
                    "name": agent.name,
                    "hunger": round(hunger, 1),
                },
            ))

    @staticmethod
    def _has_critical_need(agent: Agent) -> bool:
        """Check if any need has dropped below the critical threshold."""
        needs = agent.needs
        return any(
            v < CRITICAL_NEED_THRESHOLD
            for v in [needs.hunger, needs.energy, needs.safety, needs.status]
        )

    @staticmethod
    def _get_critical_needs(agent: Agent) -> list[str]:
        """Return a list of need names that are below the critical threshold."""
        result: list[str] = []
        for name, value in agent.needs.to_dict().items():
            if value < CRITICAL_NEED_THRESHOLD:
                result.append(name)
        return result
