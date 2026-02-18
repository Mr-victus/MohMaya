"""
Simple observable logger for the MohMaya simulation.

Prints a human-readable event log to the console so operators
can see exactly what the simulation is doing each tick.

Lifecycle events (birth, death, starvation, reproduction) get
prominent markers so population changes are immediately visible
in the output.

Phase 2.8 adds:
  - Reproduction markers (MATE, PREGNANT, BIRTH)
  - Dual output: every line goes to console AND an optional log file
"""

from __future__ import annotations

import io
from typing import Optional

from core.events import Event, EventType


# ── File logging state ────────────────────────────────────────
_log_file: Optional[io.TextIOWrapper] = None


def open_log_file(path: str) -> None:
    """Open a text log file in append mode for dual output."""
    global _log_file
    _log_file = open(path, "a", encoding="utf-8")


def close_log_file() -> None:
    """Flush and close the log file if open."""
    global _log_file
    if _log_file is not None:
        _log_file.flush()
        _log_file.close()
        _log_file = None


def _output(line: str) -> None:
    """Print to console and mirror to log file if open."""
    print(line)
    if _log_file is not None:
        _log_file.write(line + "\n")


# ── Event classification sets ─────────────────────────────────

# Events that are too noisy for default output
_QUIET_EVENTS: set[EventType] = {
    EventType.AGENT_AGED,
}

# Events that get a prominent prefix marker
_DEATH_EVENTS: set[EventType] = {EventType.AGENT_DIED, EventType.DEATH_OCCURRED}
_BIRTH_EVENTS: set[EventType] = {
    EventType.AGENT_BORN,
    EventType.BIRTH_OCCURRED,
    EventType.CHILD_BORN,
}
_STARVING_EVENTS: set[EventType] = {EventType.AGENT_STARVING, EventType.HUNGER_CRITICAL}
_RECOVERED_EVENTS: set[EventType] = {EventType.HUNGER_RECOVERED}
_MATE_EVENTS: set[EventType] = {EventType.REPRODUCTION_INITIATED}
_PREGNANT_EVENTS: set[EventType] = {EventType.PREGNANCY_STARTED}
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
            _output(f"  ** EAT **     {agent_id} ({name}) consumed food (self-produced), "
                    f"hunger {h_before} -> {h_after}")
        else:
            lucky = " (lucky)" if event.payload.get("scarcity") else ""
            _output(f"  ** EAT **     {agent_id} ({name}) consumed food{lucky}")
        return

    if event.type == EventType.FOOD_PRODUCED:
        agent_id = event.payload.get("agent_id", "?")
        name = event.payload.get("name", "?")
        amount = event.payload.get("amount", 0)
        e_before = event.payload.get("energy_before", "?")
        e_after = event.payload.get("energy_after", "?")
        _output(f"  ** WORK **    {agent_id} ({name}) produced food (+{amount:.0f}), "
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
        _output(f"  !! DENIED !!  {agent_id} ({name}) food unavailable ({reason_str})")
        return

    # ── Custom formatting for reproduction events (Phase 2.8) ─
    if event.type == EventType.REPRODUCTION_INITIATED:
        male_id = event.payload.get("male_id", "?")
        male_name = event.payload.get("male_name", "?")
        female_id = event.payload.get("female_id", "?")
        female_name = event.payload.get("female_name", "?")
        _output(f"  ** MATE **    {male_id} ({male_name}) + {female_id} ({female_name}) "
                f"mated successfully")
        return

    if event.type == EventType.PREGNANCY_STARTED:
        agent_id = event.payload.get("agent_id", "?")
        name = event.payload.get("name", "?")
        father = event.payload.get("father_id", "?")
        _output(f"  ** PREGNANT ** {agent_id} ({name}) is now pregnant, father={father}")
        return

    if event.type == EventType.CHILD_BORN:
        child_id = event.payload.get("child_id", "?")
        child_name = event.payload.get("child_name", "?")
        gender = event.payload.get("gender", "?")
        mother_id = event.payload.get("mother_id", "?")
        father_id = event.payload.get("father_id", "?")
        _output(f"  ** BIRTH **   {child_id} ({child_name}) born [{gender}], "
                f"mother={mother_id}, father={father_id}")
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
    elif event.type in _MATE_EVENTS:
        prefix = "  ** MATE **   "
    elif event.type in _PREGNANT_EVENTS:
        prefix = "  ** PREGNANT **"

    _output(f"{prefix}[{event.source:>18}] {event.type.value:<24}{payload_str}")


def log_tick_banner(tick: int) -> None:
    """Print a visible separator for a new tick."""
    _output(f"\n{'='*60}")
    _output(f"  TICK {tick}")
    _output(f"{'='*60}")


def log_summary(total_ticks: int, total_events: int) -> None:
    """Print a final summary when the simulation ends."""
    _output(f"\n{'-'*60}")
    _output(f"  Simulation complete: {total_ticks} ticks, {total_events} events emitted")
    _output(f"{'-'*60}")
