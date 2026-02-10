"""
Simple observable logger for the MohMaya simulation.

Prints a human-readable event log to the console so operators
can see exactly what the simulation is doing each tick.

Lifecycle events (birth, death, starvation) get prominent markers
so population changes are immediately visible in the output.
"""

from core.events import Event, EventType


# Events that are too noisy for default output
_QUIET_EVENTS: set[EventType] = {
    EventType.AGENT_AGED,
}

# Events that get a prominent prefix marker
_DEATH_EVENTS: set[EventType] = {EventType.AGENT_DIED, EventType.DEATH_OCCURRED}
_BIRTH_EVENTS: set[EventType] = {EventType.AGENT_BORN, EventType.BIRTH_OCCURRED}
_STARVING_EVENTS: set[EventType] = {EventType.AGENT_STARVING, EventType.HUNGER_CRITICAL}
_RECOVERED_EVENTS: set[EventType] = {EventType.HUNGER_RECOVERED}
# FOOD_CONSUMED and FOOD_UNAVAILABLE are custom-formatted inline (Phase 2.1)


def log_event(event: Event) -> None:
    """Print a single event in a readable format."""
    if event.type in _QUIET_EVENTS:
        return

    # ── Custom formatting for food events (Phase 2.1) ────────
    if event.type == EventType.FOOD_CONSUMED:
        agent_id = event.payload.get("agent_id", "?")
        name = event.payload.get("name", "?")
        reason = event.payload.get("reason", "")
        if reason == "self_produced":
            h_before = event.payload.get("hunger_before", "?")
            h_after = event.payload.get("hunger_after", "?")
            print(f"  ** EAT **     {agent_id} ({name}) consumed food (self-produced), "
                  f"hunger {h_before} -> {h_after}")
        else:
            lucky = " (lucky)" if event.payload.get("scarcity") else ""
            print(f"  ** EAT **     {agent_id} ({name}) consumed food{lucky}")
        return

    if event.type == EventType.FOOD_PRODUCED:
        agent_id = event.payload.get("agent_id", "?")
        name = event.payload.get("name", "?")
        amount = event.payload.get("amount", 0)
        e_before = event.payload.get("energy_before", "?")
        e_after = event.payload.get("energy_after", "?")
        print(f"  ** WORK **    {agent_id} ({name}) produced food (+{amount:.0f}), "
              f"energy {e_before} -> {e_after}")
        return

    if event.type == EventType.FOOD_UNAVAILABLE:
        agent_id = event.payload.get("agent_id", "?")
        name = event.payload.get("name", "?")
        reason = event.payload.get("reason", "unknown")
        reason_str = (
            "random selection" if reason == "random_selection"
            else "no food left" if reason == "insufficient_supply"
            else reason
        )
        print(f"  !! DENIED !!  {agent_id} ({name}) food unavailable ({reason_str})")
        return

    # ── Standard formatting for all other events ─────────────
    payload_str = ""
    if event.payload:
        items = ", ".join(f"{k}={v}" for k, v in event.payload.items())
        payload_str = f" | {items}"

    # Determine prefix marker for lifecycle events
    prefix = "  "
    if event.type in _DEATH_EVENTS:
        prefix = "  ** DEATH **  "
    elif event.type in _BIRTH_EVENTS:
        prefix = "  ** BIRTH **  "
    elif event.type in _STARVING_EVENTS:
        prefix = "  !! STARVING !!"
    elif event.type in _RECOVERED_EVENTS:
        prefix = "  ~~ RECOVERED ~"

    print(f"{prefix}[{event.source:>18}] {event.type.value:<24}{payload_str}")


def log_tick_banner(tick: int) -> None:
    """Print a visible separator for a new tick."""
    print(f"\n{'='*60}")
    print(f"  TICK {tick}")
    print(f"{'='*60}")


def log_summary(total_ticks: int, total_events: int) -> None:
    """Print a final summary when the simulation ends."""
    print(f"\n{'-'*60}")
    print(f"  Simulation complete: {total_ticks} ticks, {total_events} events emitted")
    print(f"{'-'*60}")
