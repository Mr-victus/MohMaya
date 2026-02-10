# MohMaya -- Simulation Parameters Reference

All tunable configuration constants live in **`pressureParameters.py`**.  
Every engine imports its values from that single file, so changing a number there propagates everywhere.

---

## Table of Contents

1. [World Parameters](#1-world-parameters)
2. [Agent Parameters](#2-agent-parameters)
3. [Reflexive Survival Parameters (Phase 2.0)](#3-reflexive-survival-parameters-phase-20)
4. [Reflexive Production Parameters (Phase 2.5)](#4-reflexive-production-parameters-phase-25)
5. [Economy Parameters](#5-economy-parameters)
6. [Simulation / Tick Parameters](#6-simulation--tick-parameters)
7. [Cognition Parameters](#7-cognition-parameters)

---

## 1. World Parameters

Used by **`world/world_engine.py`** to govern the shared world state.

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `SEASONS` | `list[str]` | `["Spring", "Summer", "Autumn", "Winter"]` | Ordered season cycle. The world loops through these seasons continuously. |
| `TICKS_PER_SEASON` | `int` | `10` | Number of ticks that constitute one season. After this many ticks the world advances to the next season. |
| `INITIAL_FOOD_SUPPLY` | `float` | `500.0` | Food units the world starts with at tick 0. |
| `HOUSING_CAPACITY` | `int` | `15` | Maximum number of agents the world can house. Births are blocked when population reaches this cap. |
| `FOOD_PER_AGENT_PER_TICK` | `float` | `2.0` | Notional food consumed per agent per tick. Used only in the birth-threshold formula (not in actual consumption). |
| `FOOD_REGEN_RATE` | `float` | `4.0` | Food units added to the world supply each tick. Halved during Winter. |
| `BIRTH_FOOD_THRESHOLD_MULTIPLIER` | `float` | `3.0` | Multiplier used in the birth-eligibility check (see calculation below). |

### Calculations & Logic

**Season advancement** (every tick):

```
season_index = (current_tick // TICKS_PER_SEASON) % len(SEASONS)
```

**Food regeneration** (every tick):

```
regen = FOOD_REGEN_RATE
if season == "Winter":
    regen *= 0.5          # halved in Winter
food_supply += regen
```

**Birth condition check** (every tick):

```
food_threshold = population * BIRTH_FOOD_THRESHOLD_MULTIPLIER * FOOD_PER_AGENT_PER_TICK
birth_possible = (food_supply > food_threshold) AND (population < HOUSING_CAPACITY)
```

If `birth_possible` is true, a `BIRTH_CONDITION_MET` event is emitted, which AgentEngine may act on.

---

## 2. Agent Parameters

Used by **`agents/agent_engine.py`** and **`agents/agent.py`** for agent creation, lifecycle, and need management.

### Initial Agent Roster

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `DEFAULT_AGENTS` | `list[dict]` | 8 agents (Arjun, Meera, ...) | List of `{id, name, location}` dicts defining the agents created at simulation start. |
| `BIRTH_NAME_POOL` | `list[str]` | 20 names | Pool of names from which dynamically born agents are randomly named. |

### Default Need Levels (new agent)

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `DEFAULT_NEED_HUNGER` | `float` | `80.0` | Starting hunger level for a new agent (0 = starving, 100 = full). |
| `DEFAULT_NEED_ENERGY` | `float` | `90.0` | Starting energy level (0 = exhausted, 100 = fully rested). |
| `DEFAULT_NEED_SAFETY` | `float` | `70.0` | Starting safety level (0 = in danger, 100 = completely safe). |
| `DEFAULT_NEED_STATUS` | `float` | `50.0` | Starting social status level (0 = outcast, 100 = high status). |

### Per-Tick Decay Rates

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `DECAY_RATE_HUNGER` | `float` | `3.0` | How many hunger points an agent loses every tick. |
| `DECAY_RATE_ENERGY` | `float` | `2.0` | How many energy points an agent loses every tick. |
| `DECAY_RATE_SAFETY` | `float` | `1.0` | How many safety points an agent loses every tick. |
| `DECAY_RATE_STATUS` | `float` | `0.5` | How many status points an agent loses every tick. |

### Lifecycle Thresholds

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `CRITICAL_NEED_THRESHOLD` | `float` | `30.0` | When any need drops below this value, the agent requests help from the cognition engine. |
| `HUNGER_CRITICAL_THRESHOLD` | `float` | `15.0` | When hunger falls below this level, `HUNGER_CRITICAL` and `AGENT_STARVING` events fire. |
| `MAX_AGENT_AGE` | `int` | `70` | Age (in ticks) at which an agent dies of old age. |
| `BIRTH_THROTTLE_TICKS` | `int` | `5` | Minimum ticks that must pass between consecutive births. |
| `COGNITION_COOLDOWN_TICKS` | `int` | `7` | Minimum ticks between cognition requests for the same agent. |

### Calculations & Logic

**Needs decay** (every tick, per agent):

```
hunger = max(0.0, hunger - DECAY_RATE_HUNGER)
energy = max(0.0, energy - DECAY_RATE_ENERGY)
safety = max(0.0, safety - DECAY_RATE_SAFETY)
status = max(0.0, status - DECAY_RATE_STATUS)
```

**Death check** (every tick, per agent):

```
if hunger <= 0.0  ->  death by "starvation"
if age >= MAX_AGENT_AGE  ->  death by "old_age"
```

**Hunger state transitions**:

```
if hunger < HUNGER_CRITICAL_THRESHOLD and was NOT previously critical:
    emit HUNGER_CRITICAL + AGENT_STARVING

if hunger >= HUNGER_CRITICAL_THRESHOLD and WAS previously critical:
    emit HUNGER_RECOVERED
```

**Cognition request gating**:

```
needs_critical = any need < CRITICAL_NEED_THRESHOLD
no_intent      = agent has no current intent
cooldown_ok    = (current_tick - last_cognition_tick) >= COGNITION_COOLDOWN_TICKS

if needs_critical AND no_intent AND cooldown_ok:
    emit COGNITION_REQUESTED
```

**Birth throttle**:

```
if (current_tick - last_birth_tick) < BIRTH_THROTTLE_TICKS:
    skip birth
```

Newborn agents receive randomised need values:
- hunger: uniform(70.0, 90.0)
- energy: uniform(80.0, 95.0)
- safety: uniform(60.0, 80.0)
- status: uniform(40.0, 60.0)

---

## 3. Reflexive Survival Parameters (Phase 2.0)

Used by **`agents/agent_engine.py`** for the automatic eat-when-hungry behaviour.

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `EAT_HUNGER_THRESHOLD` | `float` | `20.0` | Hunger level below which an agent reflexively tries to eat. |
| `HUNGER_DECAY_PER_TICK` | `float` | `3.0` | Expected hunger loss per tick (mirrors `DECAY_RATE_HUNGER`). Used to predict post-decay hunger when deciding who qualifies for the scarcity lottery. |
| `FOOD_PER_EAT` | `float` | `10.0` | Amount of food deducted from the world supply per eating action. |
| `HUNGER_RECOVERY_PER_EAT` | `float` | `30.0` | Hunger points restored to the agent after one eat action. |

### Calculations & Logic

**Scarcity coordination (Phase 2.1)**:

```
max_eaters = floor(available_food / FOOD_PER_EAT)

# Identify agents that WILL be hungry after this tick's decay
hungry_agents = [a for a in agents
                 if max(0.0, a.hunger - HUNGER_DECAY_PER_TICK) < EAT_HUNGER_THRESHOLD]

scarcity = len(hungry_agents) > max_eaters
```

When scarcity is detected, a seeded RNG lottery selects which `max_eaters` agents get to eat. The rest receive a `FOOD_UNAVAILABLE` event.

**Eating action** (for a qualifying agent):

```
agent.hunger = min(100.0, agent.hunger + HUNGER_RECOVERY_PER_EAT)
world.food_supply -= FOOD_PER_EAT       # via FOOD_CONSUMED event
```

---

## 4. Reflexive Production Parameters (Phase 2.5)

Used by **`agents/agent_engine.py`** for the automatic produce-food behaviour.

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `PRODUCE_FOOD_ENERGY_THRESHOLD` | `float` | `40.0` | Minimum energy an agent must have to produce food. |
| `PRODUCE_FOOD_HUNGER_THRESHOLD` | `float` | `35.0` | Maximum hunger level at which an agent will bother producing. Agents with hunger above this are comfortable and do not produce. |
| `FOOD_PRODUCED_PER_ACTION` | `float` | `12.0` | Food units added to the world supply per production action. |
| `ENERGY_COST_PER_PRODUCTION` | `float` | `20.0` | Energy points deducted from the producing agent. |

### Calculations & Logic

**Production eligibility** (per agent, per tick):

```
world_food_low = food_supply < (population * 2.0)
has_energy     = agent.energy >= PRODUCE_FOOD_ENERGY_THRESHOLD
is_hungry      = agent.hunger <= PRODUCE_FOOD_HUNGER_THRESHOLD

if world_food_low AND has_energy AND is_hungry:
    agent.energy -= ENERGY_COST_PER_PRODUCTION   # clamped to 0
    world.food_supply += FOOD_PRODUCED_PER_ACTION  # via FOOD_PRODUCED event
```

**Self-preserving eat (Phase 2.6)**: After producing food, if the agent is still starving (`hunger < EAT_HUNGER_THRESHOLD`) and the world now has enough food (`>= FOOD_PER_EAT`), the agent immediately eats from its own production, bypassing the scarcity lottery.

```
if produced_this_tick AND hunger < EAT_HUNGER_THRESHOLD AND food_supply >= FOOD_PER_EAT:
    agent.hunger = min(100.0, agent.hunger + HUNGER_RECOVERY_PER_EAT)
    world.food_supply -= FOOD_PER_EAT   # via FOOD_CONSUMED event with reason "self_produced"
```

Producers are excluded from the regular scarcity lottery for that tick.

---

## 5. Economy Parameters

Used by **`economy/economy_engine.py`** for the stub economy system.

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `INITIAL_PRICES` | `dict[str, float]` | `{"food": 10.0, "wood": 8.0, "stone": 15.0}` | Starting commodity prices at tick 0. |
| `JOBS` | `list[str]` | `["farmer", "builder", "gatherer", "trader", "guard"]` | Available job types in the economy. |
| `PRICE_JITTER` | `float` | `0.5` | Maximum random price change per commodity per tick (applied as +/- uniform jitter). |

### Calculations & Logic

**Price update** (every tick, per commodity):

```
delta = uniform(-PRICE_JITTER, +PRICE_JITTER)
price = max(1.0, price + delta)            # prices never drop below 1.0
```

---

## 6. Simulation / Tick Parameters

Used by **`simulation/runner.py`** and **`core/tick_engine.py`**.

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `DEFAULT_NUM_TICKS` | `int` | `20` | Default number of ticks the simulation runs (overridable via `--ticks` CLI flag). |
| `DEFAULT_TICK_DELAY` | `float` | `0.0` | Real-time delay in seconds between ticks. `0` means maximum speed. Overridable via `--delay` CLI flag. |

### Calculations & Logic

The tick engine runs a simple loop:

```
for tick in range(1, DEFAULT_NUM_TICKS + 1):
    emit TICK_STARTED
    flush event bus      # all engines react
    emit TICK_ENDED
    flush event bus      # wrap-up / safety checks
    sleep(DEFAULT_TICK_DELAY)
```

---

## 7. Cognition Parameters

Used by **`cognition/cognition_engine.py`** (currently a stub).

| Parameter | Type | Default | Meaning |
|-----------|------|---------|---------|
| `DEFAULT_INTENT` | `str` | `"idle"` | The dummy intent returned for every cognition request. Will be replaced by real LLM-generated intents in a future phase. |

### Calculations & Logic

When a `COGNITION_REQUESTED` event arrives:

```
emit INTENT_PRODUCED with intent = DEFAULT_INTENT
```

The intent is stored on the agent and prevents further cognition requests until it is cleared or the cooldown expires.

---

## Quick-Reference: Where Each Parameter is Consumed

| Parameter | Consumed by |
|-----------|-------------|
| `SEASONS` | `WorldEngine._on_tick_started` |
| `TICKS_PER_SEASON` | `WorldEngine._on_tick_started` |
| `INITIAL_FOOD_SUPPLY` | `WorldEngine.__init__` |
| `HOUSING_CAPACITY` | `WorldEngine.__init__`, birth condition |
| `FOOD_PER_AGENT_PER_TICK` | `WorldEngine._on_tick_started` (birth threshold) |
| `FOOD_REGEN_RATE` | `WorldEngine._on_tick_started` |
| `BIRTH_FOOD_THRESHOLD_MULTIPLIER` | `WorldEngine._on_tick_started` (birth threshold) |
| `DEFAULT_AGENTS` | `AgentEngine.create_initial_agents` |
| `DEFAULT_NEED_*` | `Needs` dataclass defaults |
| `DECAY_RATE_*` | `Needs.decay` |
| `CRITICAL_NEED_THRESHOLD` | `AgentEngine._has_critical_need`, `_get_critical_needs` |
| `HUNGER_CRITICAL_THRESHOLD` | `AgentEngine._track_hunger` |
| `MAX_AGENT_AGE` | `Agent` dataclass default, `AgentEngine.create_initial_agents` |
| `BIRTH_THROTTLE_TICKS` | `AgentEngine._on_birth_condition_met` |
| `COGNITION_COOLDOWN_TICKS` | `AgentEngine._on_tick_started` (cognition gating) |
| `EAT_HUNGER_THRESHOLD` | `AgentEngine._on_tick_started` (reflexive eat) |
| `HUNGER_DECAY_PER_TICK` | `AgentEngine._on_tick_started` (scarcity prediction) |
| `FOOD_PER_EAT` | `AgentEngine._on_tick_started` (eat action + scarcity math) |
| `HUNGER_RECOVERY_PER_EAT` | `AgentEngine._on_tick_started` (eat action) |
| `PRODUCE_FOOD_ENERGY_THRESHOLD` | `AgentEngine._on_tick_started` (production check) |
| `PRODUCE_FOOD_HUNGER_THRESHOLD` | `AgentEngine._on_tick_started` (production check) |
| `FOOD_PRODUCED_PER_ACTION` | `AgentEngine._on_tick_started` (production event) |
| `ENERGY_COST_PER_PRODUCTION` | `AgentEngine._on_tick_started` (production cost) |
| `BIRTH_NAME_POOL` | `AgentEngine._on_birth_condition_met` |
| `INITIAL_PRICES` | `EconomyEngine.__init__` |
| `JOBS` | `EconomyEngine.__init__` |
| `PRICE_JITTER` | `EconomyEngine._on_tick_started` |
| `DEFAULT_NUM_TICKS` | `SimulationRunner.__init__`, CLI `--ticks` |
| `DEFAULT_TICK_DELAY` | `SimulationRunner.__init__`, `TickEngine.__init__`, CLI `--delay` |
| `DEFAULT_INTENT` | `CognitionEngine._on_cognition_requested` |
