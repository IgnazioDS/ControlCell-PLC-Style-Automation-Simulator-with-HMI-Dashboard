"""Engine-level behavior: immutability, events, runtime hosting."""
import asyncio

from app.sim.commands import Command, CommandType
from app.sim.engine import initial_state, scan
from app.sim.model import Mode
from app.sim.runtime import SimulationRuntime


class TestImmutability:
    def test_scan_returns_new_object_and_leaves_input_untouched(self):
        state = initial_state()
        before_mode, before_scan = state.mode, state.scan_count
        new_state, _ = scan(state, (Command(type=CommandType.START),), 0.05)
        assert new_state is not state
        assert state.mode == before_mode
        assert state.scan_count == before_scan
        assert new_state.mode == Mode.STARTING

    def test_state_dataclasses_are_frozen(self):
        state = initial_state()
        try:
            state.mode = Mode.RUNNING  # type: ignore[misc]
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_scan_is_deterministic(self):
        s1, _ = scan(initial_state(), (Command(type=CommandType.START),), 0.05)
        s2, _ = scan(initial_state(), (Command(type=CommandType.START),), 0.05)
        assert s1 == s2


class TestEvents:
    def test_mode_change_event(self):
        state, events = scan(initial_state(), (Command(type=CommandType.START),), 0.05)
        assert any(e["type"] == "mode_change" and e["data"]["to"] == "STARTING" for e in events)

    def test_quiet_scan_emits_no_events(self):
        state, _ = scan(initial_state(), (), 0.05)
        _, events = scan(state, (), 0.05)
        assert events == []


class TestRuntime:
    async def test_scan_loop_advances_state(self):
        runtime = SimulationRuntime(scan_interval=0.01)
        runtime.start()
        await asyncio.sleep(0.15)
        await runtime.stop()
        assert runtime.state.scan_count >= 5
        assert runtime.state.sim_time > 0

    async def test_commands_processed_and_listeners_notified(self):
        runtime = SimulationRuntime(scan_interval=0.01)
        received: list[dict] = []
        runtime.add_listener(received.extend)
        runtime.start()
        runtime.submit(Command(type=CommandType.START))
        await asyncio.sleep(0.1)
        await runtime.stop()
        assert runtime.state.mode in (Mode.STARTING, Mode.RUNNING)
        assert any(e["type"] == "mode_change" for e in received)

    async def test_crashing_listener_does_not_kill_loop(self):
        runtime = SimulationRuntime(scan_interval=0.01)

        def bad_listener(_events: list[dict]) -> None:
            raise RuntimeError("boom")

        runtime.add_listener(bad_listener)
        runtime.start()
        runtime.submit(Command(type=CommandType.START))
        await asyncio.sleep(0.1)
        count_a = runtime.state.scan_count
        await asyncio.sleep(0.05)
        count_b = runtime.state.scan_count
        await runtime.stop()
        assert count_b > count_a  # loop survived the exception

    def test_step_survives_engine_exception(self, monkeypatch):
        runtime = SimulationRuntime()
        from app.sim import runtime as runtime_mod

        def exploding_scan(state, commands, dt):
            raise ValueError("scan bug")

        monkeypatch.setattr(runtime_mod, "scan", exploding_scan)
        before = runtime.state
        events = runtime.step(0.05)
        assert events == []
        assert runtime.state is before  # snapshot retained, no corruption
