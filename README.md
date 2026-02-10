# MohMaya -- Single-World Artificial Civilization Kernel

> *MohMaya* -- the illusion of a living world.

A Python-based, event-driven simulation kernel that runs a long-living
artificial civilization with mortal agents, resource-driven births,
hunger pressure, reflexive food production, scarcity lotteries,
an economy stub, memory, and a cognition stub.

**Current phase: 2.5.1** -- Agents are born, age, eat reflexively,
produce food when scarce, compete in scarcity lotteries, and die
from starvation or old age.

---

## Quick Start

```bash
# From the MohMaya root directory:
python -m simulation.runner

# Custom tick count:
python -m simulation.runner --ticks 50

# Real-time pacing (0.2s between ticks):
python -m simulation.runner --ticks 30 --delay 0.2
```

**Requirements:** Python 3.10+ (standard library only, zero external dependencies).

---

## What You Will See

Running the simulation produces a tick-by-tick event log. Key events
are marked with visual prefixes so lifecycle changes are obvious:

```
** BIRTH **  [       AgentEngine] AGENT_BORN         | id=agent_09, name=Devi, ...
** EAT **     agent_01 (Arjun) consumed food
** WORK **    agent_11 (Samar) produced food (+12), energy 56.4 -> 36.4
!! DENIED !!  agent_03 (Kavi) food unavailable (random selection)
!! STARVING !![       AgentEngine] HUNGER_CRITICAL    | agent_id=agent_01, hunger=14.0
** DEATH **  [       AgentEngine] AGENT_DIED          | agent_id=agent_01, cause=starvation
```

At the end, a final world state summary is printed with alive agents,
dead agents, food supply, housing capacity, and production statistics.

---

## All Configurable Parameters

Every tunable constant lives at the top of its respective module file.
Change any value and re-run -- no other code changes needed.

### Simulation Runner

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Tick count | `DEFAULT_NUM_TICKS` | `20` | `simulation/runner.py` | Number of ticks to simulate |
| Tick delay | `DEFAULT_TICK_DELAY` | `0.0` | `simulation/runner.py` | Real-time delay between ticks in seconds (0 = max speed) |

Both can also be set via CLI: `--ticks 100 --delay 0.5`

### World State

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Initial food supply | `INITIAL_FOOD_SUPPLY` | `500.0` | `world/world_engine.py` | Starting food in the world at tick 0 |
| Food regen rate | `FOOD_REGEN_RATE` | `8.0` | `world/world_engine.py` | Food added per tick (halved in Winter) |
| Housing capacity | `HOUSING_CAPACITY` | `15` | `world/world_engine.py` | Maximum population before births stop |
| Ticks per season | `TICKS_PER_SEASON` | `10` | `world/world_engine.py` | Season cycle length (Spring, Summer, Autumn, Winter) |
| Season list | `SEASONS` | `["Spring", "Summer", "Autumn", "Winter"]` | `world/world_engine.py` | Ordered season names |
| Food per agent per tick | `FOOD_PER_AGENT_PER_TICK` | `2.0` | `world/world_engine.py` | Used in birth threshold calculation |
| Birth food multiplier | `BIRTH_FOOD_THRESHOLD_MULTIPLIER` | `3.0` | `world/world_engine.py` | Birth requires food > population * this * FOOD_PER_AGENT_PER_TICK |

**Food regen** is the single most impactful world parameter. At `8.0`,
the world comfortably sustains 8-15 agents. At `1.0`, chronic scarcity
and starvation waves are guaranteed.

### Agent Defaults and Lifecycle

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Starting agents | `DEFAULT_AGENTS` | 8 agents | `agents/agent_engine.py` | List of agent specs (id, name, location) spawned at tick 0 |
| Max agent age | `MAX_AGENT_AGE` | `70` | `agents/agent_engine.py` | Age at which an agent dies of old age |
| Birth throttle | `BIRTH_THROTTLE_TICKS` | `5` | `agents/agent_engine.py` | Minimum ticks between births |
| Birth name pool | `BIRTH_NAME_POOL` | 20 names | `agents/agent_engine.py` | Random names assigned to newborn agents |

### Agent Needs (Initial Values and Decay)

Initial values are set in the `Needs` dataclass in `agents/agent.py`.
Decay rates are hardcoded in `Needs.decay()` in the same file.

| Need | Initial Value | Decay Per Tick | File |
|---|---|---|---|
| Hunger | `80.0` | `-3.0` | `agents/agent.py` |
| Energy | `90.0` | `-2.0` | `agents/agent.py` |
| Safety | `70.0` | `-1.0` | `agents/agent.py` |
| Status | `50.0` | `-0.5` | `agents/agent.py` |

All needs range from `0.0` (critical) to `100.0` (fully satisfied).
Hunger reaching `0.0` causes death by starvation.

### Reflexive Eating (Phase 2.0)

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Eat hunger threshold | `EAT_HUNGER_THRESHOLD` | `20.0` | `agents/agent_engine.py` | Agent reflexively eats when hunger drops below this |
| Food per eat | `FOOD_PER_EAT` | `10.0` | `agents/agent_engine.py` | World food consumed per eating action |
| Hunger recovery per eat | `HUNGER_RECOVERY_PER_EAT` | `30.0` | `agents/agent_engine.py` | Hunger restored when an agent eats |
| Hunger critical threshold | `HUNGER_CRITICAL_THRESHOLD` | `15.0` | `agents/agent_engine.py` | Fires HUNGER_CRITICAL / AGENT_STARVING events |

**How eating works:** When hunger < `20.0` after decay, the agent
attempts to eat. If food is available (and the scarcity lottery permits),
the agent consumes `10.0` food from the world and recovers `30.0` hunger.

### Scarcity Lottery (Phase 2.1)

When more agents are hungry than the food supply can feed, a seeded
random lottery determines who eats. Agents not selected are denied
food and receive a `FOOD_UNAVAILABLE` event with reason
`"random_selection"`. There is no dedicated constant -- the lottery
triggers automatically when `hungry_agents > floor(food / FOOD_PER_EAT)`.

### Reflexive Food Production (Phase 2.5)

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Energy threshold | `PRODUCE_FOOD_ENERGY_THRESHOLD` | `40.0` | `agents/agent_engine.py` | Minimum energy to produce food |
| Hunger threshold | `PRODUCE_FOOD_HUNGER_THRESHOLD` | `35.0` | `agents/agent_engine.py` | Agent must have hunger <= this to produce (feeling food pressure) |
| Food produced per action | `FOOD_PRODUCED_PER_ACTION` | `12.0` | `agents/agent_engine.py` | Food added to the world per production action |
| Energy cost per production | `ENERGY_COST_PER_PRODUCTION` | `20.0` | `agents/agent_engine.py` | Energy deducted from the producing agent |

**Production conditions (all must be true):**
1. Agent did NOT eat this tick (mutual exclusion)
2. World food supply < population * 2.0
3. Agent energy >= `40.0`
4. Agent hunger <= `35.0`

This creates a "work window" -- agents between hunger 20-35 who have
sufficient energy will produce food during scarcity. Agents who are
starving (hunger < 20) prioritize eating instead.

### Cognition Gating

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Critical need threshold | `CRITICAL_NEED_THRESHOLD` | `30.0` | `agents/agent_engine.py` | Any need below this triggers a cognition request |
| Cognition cooldown | `COGNITION_COOLDOWN_TICKS` | `7` | `agents/agent_engine.py` | Minimum ticks between cognition requests per agent |
| Default intent | `DEFAULT_INTENT` | `"idle"` | `cognition/cognition_engine.py` | Stub response (no LLM connected) |

### Economy (Stub)

| Parameter | Constant | Default | File | Description |
|---|---|---|---|---|
| Initial prices | `INITIAL_PRICES` | `{"food": 10.0, "wood": 8.0, "stone": 15.0}` | `economy/economy_engine.py` | Starting commodity prices |
| Job types | `JOBS` | `["farmer", "builder", "gatherer", "trader", "guard"]` | `economy/economy_engine.py` | Static list of available jobs (not yet assigned to agents) |
| Price jitter | `PRICE_JITTER` | `0.5` | `economy/economy_engine.py` | Max random fluctuation per commodity per tick |

The economy engine is a stub. Prices jitter randomly each tick but
nothing consumes or reacts to them. Jobs are listed but never assigned.

---

## Tuning Guide

### Scenario: Abundant world (no starvation)

```python
# world/world_engine.py
FOOD_REGEN_RATE = 15.0
INITIAL_FOOD_SUPPLY = 1000.0
```

### Scenario: Harsh scarcity (frequent starvation)

```python
# world/world_engine.py
FOOD_REGEN_RATE = 1.0
INITIAL_FOOD_SUPPLY = 100.0
```

### Scenario: Fast population growth

```python
# agents/agent_engine.py
BIRTH_THROTTLE_TICKS = 2

# world/world_engine.py
BIRTH_FOOD_THRESHOLD_MULTIPLIER = 1.5
```

### Scenario: Agents produce food more aggressively

```python
# agents/agent_engine.py
PRODUCE_FOOD_ENERGY_THRESHOLD = 25.0    # lower energy bar
PRODUCE_FOOD_HUNGER_THRESHOLD = 50.0    # wider work window
FOOD_PRODUCED_PER_ACTION = 20.0         # more food per action
ENERGY_COST_PER_PRODUCTION = 10.0       # cheaper to work
```

### Scenario: Longer-lived agents

```python
# agents/agent_engine.py
MAX_AGENT_AGE = 150
```

### Scenario: Slower hunger decay

```python
# agents/agent.py -- inside Needs.decay() defaults dict:
"hunger": 1.5   # was 3.0 -- agents get hungry half as fast
```

---

## Architecture

All engines communicate **exclusively** through the `EventBus`.
Engines never call each other directly. Time advances only in `TickEngine`.

```
+--------------------------------------------------+
|               SimulationRunner                    |
|   (wires engines, owns the lifecycle)             |
+--------------------------------------------------+
|                                                   |
|   TickEngine -----> EventBus <----- WorldEngine   |
|                       |  ^                        |
|   AgentEngine <------>|  |<------ EconomyEngine   |
|                       |  |                        |
|   MemoryEngine <------|  |-----> CognitionEngine  |
|                                                   |
+--------------------------------------------------+
```

### Tick Lifecycle

Each tick is a two-phase cycle driven by `TickEngine`:

1. **Phase 1** -- `TICK_STARTED` is dispatched, then the event bus is flushed:
   - `WorldEngine` advances season, regenerates food, emits `WORLD_RESOURCES_UPDATED`, evaluates birth conditions
   - `AgentEngine` ages agents, decays needs, runs reflexive eating/production, checks death, tracks hunger, records memory, gates cognition
   - `EconomyEngine` updates commodity prices
   - Cascading events are flushed (births, food consumption/production, cognition, etc.)

2. **Phase 2** -- `TICK_ENDED` is dispatched and flushed:
   - `WorldEngine` runs safety guards (food >= 0, delta warning) and emits end-of-tick `WORLD_RESOURCES_UPDATED`

### Agent Decision Flow (Per Tick)

```
Age -> Decay needs -> Hungry? --YES--> Eat (or denied by lottery)
                         |                     |
                         NO              Skip production
                         |
                    Production conditions met? --YES--> Produce food, lose energy
                         |
                         NO
                         |
                    Emit AGENT_NEEDS_UPDATED (exactly once)
                         |
                    Death check -> Hunger tracking -> Memory -> Cognition gating
```

### Food Flow Per Tick

```
food(N) = food(N-1) + seasonal_regen + sum(FOOD_PRODUCED) - sum(FOOD_CONSUMED)
```

Food is never reset or recomputed. All changes are incremental deltas.
The end-of-tick `WORLD_RESOURCES_UPDATED` value must exactly match the
start-of-next-tick value (offset only by regen).

---

## Event Taxonomy (20 event types)

| Category | Event | Source | Description |
|---|---|---|---|
| **Tick** | `TICK_STARTED` | TickEngine | Beginning of a new tick |
| | `TICK_ENDED` | TickEngine | End of current tick |
| **World** | `WORLD_RESOURCES_UPDATED` | WorldEngine | Food supply and housing snapshot |
| | `BIRTH_CONDITION_MET` | WorldEngine | Food and housing allow a birth |
| | `BIRTH_OCCURRED` | AgentEngine | A new agent was born |
| | `DEATH_OCCURRED` | AgentEngine | An agent died |
| **Agent core** | `AGENT_CREATED` | AgentEngine | Initial agent spawned at tick 0 |
| | `AGENT_NEEDS_UPDATED` | AgentEngine | Agent needs (once per agent per tick) |
| **Agent lifecycle** | `AGENT_BORN` | AgentEngine | New agent enters the world |
| | `AGENT_AGED` | AgentEngine | Agent aged by one tick |
| | `AGENT_STARVING` | AgentEngine | Agent hunger below critical |
| | `AGENT_DIED` | AgentEngine | Agent is dead (with cause) |
| **Survival** | `HUNGER_CRITICAL` | AgentEngine | Hunger dropped below 15.0 |
| | `HUNGER_RECOVERED` | AgentEngine | Hunger rose back above 15.0 |
| | `FOOD_CONSUMED` | AgentEngine | Agent ate, world food decreased |
| | `FOOD_UNAVAILABLE` | AgentEngine | Agent denied food (scarcity/supply) |
| | `FOOD_PRODUCED` | AgentEngine | Agent produced food, world food increased |
| **Economy** | `ECONOMY_UPDATED` | EconomyEngine | Commodity prices updated |
| **Memory** | `MEMORY_RECORDED` | AgentEngine | Snapshot stored in memory |
| **Cognition** | `COGNITION_REQUESTED` | AgentEngine | Agent needs help (any need < 30) |
| | `INTENT_PRODUCED` | CognitionEngine | Stub response (always "idle") |

---

## Engines

| Engine | Module | Responsibility |
|---|---|---|
| **EventBus** | `core/event_bus.py` | In-process pub/sub with emit/dispatch/flush cycle |
| **TickEngine** | `core/tick_engine.py` | Owns the simulation clock, drives the two-phase tick loop |
| **WorldEngine** | `world/world_engine.py` | Food supply, housing, seasons, birth evaluation, safety guards |
| **AgentEngine** | `agents/agent_engine.py` | Agent registry, aging, need decay, eating, production, death, birth, hunger tracking |
| **EconomyEngine** | `economy/economy_engine.py` | Stub economy with seeded-RNG price fluctuations |
| **MemoryEngine** | `memory/memory_engine.py` | In-memory event store for agent history |
| **CognitionEngine** | `cognition/cognition_engine.py` | Stub placeholder for future LLM-based reasoning |

---

## Agent Lifecycle

Each agent has:
- **id**, **name**, **location** (string)
- **age** (incremented each tick, starts at 0)
- **max_age** (default 70 -- natural death threshold)
- **alive** flag
- **needs**: hunger, energy, safety, status (each 0.0 to 100.0)

### Death Conditions

An agent dies when **either**:
- `hunger <= 0` (starvation)
- `age >= max_age` (old age, default 70)

Dead agents are removed from the active registry but preserved in
a dead-agents list. Their memories in `MemoryEngine` are never deleted.

### Birth Conditions

`WorldEngine` evaluates every tick:
- `food_supply > population * BIRTH_FOOD_THRESHOLD_MULTIPLIER * FOOD_PER_AGENT_PER_TICK`
- `population < HOUSING_CAPACITY`

If both are met, `BIRTH_CONDITION_MET` is emitted. `AgentEngine` handles
it with a throttle (at most one birth every `BIRTH_THROTTLE_TICKS` ticks),
spawning a new agent with randomized needs within safe bounds.

---

## Folder Structure

```
MohMaya/
├── core/
│   ├── event_bus.py        # Pub/sub event bus (emit / dispatch / flush)
│   ├── tick_engine.py      # Simulation clock (two-phase tick loop)
│   ├── events.py           # Event dataclass + 20 EventType enum members
│   └── logger.py           # Console observability with lifecycle markers
├── world/
│   └── world_engine.py     # Food, housing, seasons, birth conditions, safety guards
├── agents/
│   ├── agent.py            # Agent + Needs dataclasses
│   └── agent_engine.py     # Registry, aging, eating, production, death, birth
├── economy/
│   └── economy_engine.py   # Stub economy (seeded RNG prices)
├── memory/
│   └── memory_engine.py    # In-memory event store
├── cognition/
│   └── cognition_engine.py # Stub cognition (future LLM home)
├── simulation/
│   └── runner.py           # Wires all engines, CLI entry point
└── README.md
```

---

## What Is Intentionally NOT Implemented

| Feature | Reason |
|---|---|
| LLM-based cognition | Future phase. CognitionEngine returns "idle" for all requests. |
| Persistent storage | Future phase. Memory is in-process only. |
| Web UI / API | Future phase. Console output only. |
| Agent-to-agent interaction | Future phase. Agents do not negotiate, trade, or communicate. |
| Job assignments | Future phase. Economy lists jobs but no agent holds one. |
| Spatial simulation | Future phase. Locations are opaque strings. |
| Threading / async | Not needed for single-machine simulation. |
| External dependencies | Only Python standard library is used. |

---

## Design Principles

- **Event-driven**: All inter-engine communication via events. No direct coupling.
- **Deterministic core**: Seeded RNG for economy, births, and scarcity lottery. Same seed produces same output.
- **Observable**: Every meaningful action is logged. Births, deaths, eating, production, and starvation are visually prominent.
- **Incremental state**: World state is never reset. All mutations are additive/subtractive deltas.
- **Extensible**: Add new behavior by subscribing to existing events. No engine rewrites needed.
- **Mortal agents**: Agents are born, age, and die. Population is a dynamic, emergent property.
- **Minimal**: No premature abstractions. The entire codebase is readable in one sitting.
