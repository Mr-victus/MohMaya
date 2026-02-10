"""
pressureParameters -- Central configuration for the MohMaya simulation.

Every tunable constant lives here so that all engines import from a
single source of truth.  Changing a value here propagates everywhere.
"""

# ══════════════════════════════════════════════════════════════════
#  WORLD  PARAMETERS
# ══════════════════════════════════════════════════════════════════

# Ordered season cycle used by WorldEngine
SEASONS: list[str] = ["Spring", "Summer", "Autumn", "Winter"]

# How many ticks make up one season
TICKS_PER_SEASON: int = 10

# Starting food supply at simulation start
INITIAL_FOOD_SUPPLY: float = 200.0

# Maximum population the world can house
HOUSING_CAPACITY: int = 15

# Food consumed per agent per tick (used in birth-threshold math)
FOOD_PER_AGENT_PER_TICK: float = 2.0

# Base food regeneration per tick (halved in Winter)
FOOD_REGEN_RATE: float = 2.0

# Birth requires food > population * this * FOOD_PER_AGENT_PER_TICK
BIRTH_FOOD_THRESHOLD_MULTIPLIER: float = 3.0


# ══════════════════════════════════════════════════════════════════
#  AGENT  PARAMETERS
# ══════════════════════════════════════════════════════════════════

# Default agents created at simulation start
DEFAULT_AGENTS: list[dict[str, str]] = [
    {"id": "agent_01", "name": "Arjun",  "location": "village_center"},
    {"id": "agent_02", "name": "Meera",  "location": "marketplace"},
    {"id": "agent_03", "name": "Kavi",   "location": "forest_edge"},
    {"id": "agent_04", "name": "Priya",  "location": "river_bank"},
    {"id": "agent_05", "name": "Rohan",  "location": "hilltop"},
    {"id": "agent_06", "name": "Sita",   "location": "village_center"},
    {"id": "agent_07", "name": "Dev",    "location": "marketplace"},
    {"id": "agent_08", "name": "Lata",   "location": "forest_edge"},
]

# Default need levels for a newly created agent
DEFAULT_NEED_HUNGER: float = 80.0
DEFAULT_NEED_ENERGY: float = 90.0
DEFAULT_NEED_SAFETY: float = 70.0
DEFAULT_NEED_STATUS: float = 50.0

# Per-tick decay rates for agent needs
DECAY_RATE_HUNGER: float = 3.0
DECAY_RATE_ENERGY: float = 2.0
DECAY_RATE_SAFETY: float = 1.0
DECAY_RATE_STATUS: float = 0.5

# Needs threshold below which an agent requests cognition help
CRITICAL_NEED_THRESHOLD: float = 30.0

# Hunger level below which HUNGER_CRITICAL / AGENT_STARVING fires
HUNGER_CRITICAL_THRESHOLD: float = 15.0

# Default maximum age (in ticks) before natural death
MAX_AGENT_AGE: int = 70

# Minimum ticks between births (throttle)
BIRTH_THROTTLE_TICKS: int = 5

# Minimum ticks between cognition requests per agent
COGNITION_COOLDOWN_TICKS: int = 7

# Name pool for dynamically born agents
BIRTH_NAME_POOL: list[str] = [
    "Anika", "Bhanu", "Chetan", "Devi", "Eshan",
    "Gauri", "Hari", "Isha", "Jai", "Kavya",
    "Laksh", "Mira", "Neel", "Ojas", "Pari",
    "Ravi", "Samar", "Tara", "Uma", "Veer",
]


# ══════════════════════════════════════════════════════════════════
#  REFLEXIVE  SURVIVAL  PARAMETERS  (Phase 2.0)
# ══════════════════════════════════════════════════════════════════

# Hunger threshold below which an agent reflexively eats
EAT_HUNGER_THRESHOLD: float = 20.0

# Default hunger decay per tick (must match Needs.decay defaults)
HUNGER_DECAY_PER_TICK: float = 3.0

# Amount of food consumed per eating action
FOOD_PER_EAT: float = 10.0

# Hunger recovery gained from one eating action
HUNGER_RECOVERY_PER_EAT: float = 30.0


# ══════════════════════════════════════════════════════════════════
#  REFLEXIVE  PRODUCTION  PARAMETERS  (Phase 2.5)
# ══════════════════════════════════════════════════════════════════

# Minimum energy required to perform food production
PRODUCE_FOOD_ENERGY_THRESHOLD: float = 40.0

# Maximum hunger level at which an agent will produce food
# (agents above this threshold are comfortable and won't bother)
PRODUCE_FOOD_HUNGER_THRESHOLD: float = 35.0

# Amount of food added to the world per production action
FOOD_PRODUCED_PER_ACTION: float = 10.0

# Energy cost deducted from the producing agent
ENERGY_COST_PER_PRODUCTION: float = 22.0


# ══════════════════════════════════════════════════════════════════
#  ECONOMY  PARAMETERS
# ══════════════════════════════════════════════════════════════════

# Initial commodity prices at simulation start
INITIAL_PRICES: dict[str, float] = {
    "food": 10.0,
    "wood": 8.0,
    "stone": 15.0,
}

# Available job types
JOBS: list[str] = ["farmer", "builder", "gatherer", "trader", "guard"]

# Maximum price fluctuation per tick (±)
PRICE_JITTER: float = 0.5


# ══════════════════════════════════════════════════════════════════
#  SIMULATION  /  TICK  PARAMETERS
# ══════════════════════════════════════════════════════════════════

# Default number of ticks to run
DEFAULT_NUM_TICKS: int = 20

# Real-time delay between ticks (seconds). 0 = maximum speed.
DEFAULT_TICK_DELAY: float = 0.0


# ══════════════════════════════════════════════════════════════════
#  COGNITION  PARAMETERS
# ══════════════════════════════════════════════════════════════════

# Default dummy intent when cognition is requested (stub)
DEFAULT_INTENT: str = "idle"
