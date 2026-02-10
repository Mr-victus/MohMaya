"""
Simulation runner — wires all engines together and runs the world.

This is the entry point for the MohMaya simulation kernel.
It creates the event bus, instantiates every engine, and
drives the tick loop.
"""

from agents.agent_engine import AgentEngine
from cognition.cognition_engine import CognitionEngine
from core.event_bus import EventBus
from core.events import EventType
from core.logger import log_summary
from core.tick_engine import TickEngine
from economy.economy_engine import EconomyEngine
from memory.memory_engine import MemoryEngine
from pressureParameters import DEFAULT_NUM_TICKS, DEFAULT_TICK_DELAY
from world.world_engine import WorldEngine


class SimulationRunner:
    """
    Orchestrates the full simulation lifecycle.

    1. Create EventBus
    2. Instantiate all engines (they self-register via EventBus)
    3. Create initial agents
    4. Run the TickEngine for N ticks
    5. Print a summary
    """

    def __init__(
        self,
        num_ticks: int = DEFAULT_NUM_TICKS,
        tick_delay: float = DEFAULT_TICK_DELAY,
    ) -> None:
        self._num_ticks = num_ticks
        self._tick_delay = tick_delay

        # 1. Event bus — the backbone
        self.event_bus = EventBus()

        # 2. Engines — order doesn't matter; they subscribe internally
        self.tick_engine = TickEngine(self.event_bus, tick_delay=self._tick_delay)
        self.world_engine = WorldEngine(self.event_bus)
        self.agent_engine = AgentEngine(self.event_bus, world_engine=self.world_engine)
        self.economy_engine = EconomyEngine(self.event_bus)
        self.memory_engine = MemoryEngine(self.event_bus)
        self.cognition_engine = CognitionEngine(self.event_bus)

    def run(self) -> None:
        """Execute the full simulation."""
        self._print_header()

        # 3. Seed the world with agents (emits AGENT_CREATED events)
        self.agent_engine.create_initial_agents()

        # 4. Run the main loop
        self.tick_engine.run(self._num_ticks)

        # 5. Summary
        log_summary(self._num_ticks, self.event_bus.total_events)
        self._print_final_state()

    # ── Internal helpers ─────────────────────────────────────

    def _print_header(self) -> None:
        print()
        print("+----------------------------------------------------------+")
        print("|            MohMaya -- Artificial Civilization             |")
        print("|                   Phase 2.5 Kernel                       |")
        print("+----------------------------------------------------------+")
        print(f"  Config: {self._num_ticks} ticks, "
              f"delay={self._tick_delay}s")
        print()

    def _print_final_state(self) -> None:
        print(f"\n{'-'*60}")
        print("  FINAL WORLD STATE")
        print(f"{'-'*60}")
        print(f"  Population (alive) : {self.world_engine.population}")
        print(f"  Deaths             : {len(self.agent_engine.dead_agents)}")
        print(f"  Food supply        : {self.world_engine.food_supply:.1f}")
        print(f"  Housing capacity   : {self.world_engine.housing_capacity}")
        print(f"  Season             : {self.world_engine.season}")
        print(f"  Memories           : {self.memory_engine.count}")
        print(f"  Cognition          : {self.cognition_engine.requests_processed} requests processed")

        # Phase 2.5: food production stats
        prod_events = [
            e for e in self.event_bus.event_log
            if e.type == EventType.FOOD_PRODUCED
        ]
        total_food_produced = sum(
            e.payload.get("amount", 0.0) for e in prod_events
        )
        print(f"  Food produced      : {total_food_produced:.1f} from {len(prod_events)} events")

        # Alive agents
        alive = self.agent_engine.agents
        print(f"\n  ALIVE AGENTS ({len(alive)}):")
        if alive:
            for agent in alive.values():
                needs = agent.needs.to_dict()
                needs_str = " | ".join(f"{k}={v}" for k, v in needs.items())
                print(f"    [{agent.id}] {agent.name:>8} age={agent.age:>3}  "
                      f"@ {agent.location:<16} {needs_str}")
        else:
            print("    (none)")

        # Dead agents
        dead = self.agent_engine.dead_agents
        print(f"\n  DEAD AGENTS ({len(dead)}):")
        if dead:
            for agent in dead:
                print(f"    [{agent.id}] {agent.name:>8} died at age {agent.age}")
        else:
            print("    (none)")
        print()


def main() -> None:
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="MohMaya -- Single-World Artificial Civilization Kernel"
    )
    parser.add_argument(
        "--ticks", type=int, default=DEFAULT_NUM_TICKS,
        help=f"Number of simulation ticks (default: {DEFAULT_NUM_TICKS})",
    )
    parser.add_argument(
        "--delay", type=float, default=DEFAULT_TICK_DELAY,
        help=f"Real-time delay between ticks in seconds (default: {DEFAULT_TICK_DELAY})",
    )
    args = parser.parse_args()

    runner = SimulationRunner(num_ticks=args.ticks, tick_delay=args.delay)
    runner.run()


if __name__ == "__main__":
    main()
