"""Shared test helpers: drive the pure engine scan-by-scan without asyncio."""
import pytest

from app.sim.commands import Command, CommandType
from app.sim.engine import initial_state, scan
from app.sim.model import CellState

DT = 0.05  # matches production scan interval


class SimHarness:
    """Deterministic scan driver for tests."""

    def __init__(self) -> None:
        self.state: CellState = initial_state()
        self.events: list[dict] = []

    def step(self, commands: tuple[Command, ...] = (), dt: float = DT) -> CellState:
        self.state, events = scan(self.state, commands, dt)
        self.events.extend(events)
        return self.state

    def run_for(self, seconds: float, dt: float = DT) -> CellState:
        steps = int(round(seconds / dt))
        for _ in range(steps):
            self.step(dt=dt)
        return self.state

    def send(self, command_type: CommandType, payload: dict | None = None) -> CellState:
        return self.step(commands=(Command(type=command_type, payload=payload or {}),))

    def start_and_run(self) -> CellState:
        """START then wait through the horn phase into RUNNING."""
        self.send(CommandType.START)
        return self.run_for(2.0)


@pytest.fixture
def sim() -> SimHarness:
    return SimHarness()


@pytest.fixture
def running_sim() -> SimHarness:
    harness = SimHarness()
    harness.start_and_run()
    return harness
