"""Async host for the scan engine.

Owns the mutable reference to the current immutable snapshot, the command
queue, and the listener fan-out. This is the ONLY place where "current state"
is reassigned — everything downstream sees frozen snapshots.
"""
import asyncio
import logging
import time
from collections import deque
from collections.abc import Callable

from .. import config
from .commands import Command
from .engine import initial_state, scan
from .model import CellState, with_changes

logger = logging.getLogger("controlcell.runtime")

EventListener = Callable[[list[dict]], None]


class SimulationRuntime:
    def __init__(self, scan_interval: float = config.SCAN_INTERVAL_S) -> None:
        self._state: CellState = initial_state()
        self._commands: deque[Command] = deque()
        self._listeners: list[EventListener] = []
        self._scan_interval = scan_interval
        self._task: asyncio.Task | None = None

    # --- Public surface --------------------------------------------------------
    @property
    def state(self) -> CellState:
        return self._state

    def submit(self, command: Command) -> None:
        """Queue an operator command for the next scan (event-loop thread only)."""
        self._commands.append(command)

    def add_listener(self, listener: EventListener) -> None:
        self._listeners.append(listener)

    # --- Lifecycle -----------------------------------------------------------------
    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.get_running_loop().create_task(self._run(), name="plc-scan")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    # --- Scan loop --------------------------------------------------------------------
    async def _run(self) -> None:
        logger.info("PLC scan loop started (interval %.0f ms)", self._scan_interval * 1000)
        next_deadline = time.monotonic()
        while True:
            next_deadline += self._scan_interval
            self.step(self._scan_interval)
            delay = next_deadline - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            else:
                # Scan overran its slot; resynchronize rather than spiral.
                next_deadline = time.monotonic()
                await asyncio.sleep(0)

    def step(self, dt: float) -> list[dict]:
        """Execute exactly one scan. Exposed separately for tests."""
        commands = tuple(self._commands)
        self._commands.clear()

        started = time.perf_counter()
        try:
            new_state, events = scan(self._state, commands, dt)
        except Exception:
            # A crashed scan must never kill the loop: keep the previous
            # snapshot (fail-safe: outputs unchanged) and log loudly.
            logger.exception("Scan failed; state retained, commands dropped: %s", commands)
            return []
        elapsed_ms = (time.perf_counter() - started) * 1000.0

        self._state = with_changes(new_state, scan_time_ms=round(elapsed_ms, 3))

        if events:
            self._dispatch(events)
        return events

    def _dispatch(self, events: list[dict]) -> None:
        for listener in self._listeners:
            try:
                listener(events)
            except Exception:
                logger.exception("Event listener raised; continuing")
