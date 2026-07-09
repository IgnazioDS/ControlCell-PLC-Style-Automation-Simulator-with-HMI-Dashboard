"""E-stop, guard, and reset-procedure behavior — the safety chain."""
from app.sim.commands import CommandType
from app.sim.model import FaultCode, Mode


class TestEstop:
    def test_estop_stops_everything_immediately(self, running_sim):
        assert running_sim.state.mode == Mode.RUNNING
        state = running_sim.send(CommandType.ESTOP_PRESS)
        assert state.mode == Mode.ESTOP
        assert state.motor_run is False
        assert state.beacon == "RED"
        assert FaultCode.ESTOP_PRESSED in state.faults

    def test_estop_releases_clamp(self, running_sim):
        # Wait until the station clamps a part, then hit e-stop.
        for _ in range(2000):
            running_sim.step()
            if running_sim.state.clamp_closed:
                break
        assert running_sim.state.clamp_closed is True
        state = running_sim.send(CommandType.ESTOP_PRESS)
        state = running_sim.step()
        assert state.clamp_closed is False

    def test_release_alone_does_not_leave_estop_mode(self, running_sim):
        running_sim.send(CommandType.ESTOP_PRESS)
        state = running_sim.send(CommandType.ESTOP_RELEASE)
        state = running_sim.run_for(1.0)
        assert state.mode == Mode.ESTOP  # latched until RESET

    def test_reset_ignored_while_estop_still_pressed(self, running_sim):
        running_sim.send(CommandType.ESTOP_PRESS)
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.ESTOP

    def test_full_reset_procedure_lands_in_stopped_not_running(self, running_sim):
        running_sim.send(CommandType.ESTOP_PRESS)
        running_sim.send(CommandType.ESTOP_RELEASE)
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.RESETTING
        state = running_sim.run_for(2.5)
        assert state.mode == Mode.STOPPED  # reset never auto-starts motion
        assert state.motor_run is False

    def test_start_ignored_while_estopped(self, running_sim):
        running_sim.send(CommandType.ESTOP_PRESS)
        state = running_sim.send(CommandType.START)
        state = running_sim.run_for(2.0)
        assert state.mode == Mode.ESTOP
        assert state.motor_run is False


class TestGuardDoor:
    def test_guard_open_while_running_faults(self, running_sim):
        state = running_sim.send(CommandType.GUARD_OPEN)
        state = running_sim.step()
        assert state.mode == Mode.FAULTED
        assert FaultCode.GUARD_OPEN in state.faults
        assert state.motor_run is False

    def test_guard_open_while_stopped_is_no_fault(self, sim):
        state = sim.send(CommandType.GUARD_OPEN)
        state = sim.run_for(0.5)
        assert state.mode == Mode.STOPPED
        assert FaultCode.GUARD_OPEN not in state.faults

    def test_guard_recovery_needs_close_then_reset(self, running_sim):
        running_sim.send(CommandType.GUARD_OPEN)
        running_sim.step()
        # Reset with the door still open must be ignored.
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.FAULTED
        running_sim.send(CommandType.GUARD_CLOSE)
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.RESETTING
        state = running_sim.run_for(2.5)
        assert state.mode == Mode.STOPPED


class TestStartSequence:
    def test_start_passes_through_horn_phase(self, sim):
        state = sim.send(CommandType.START)
        assert state.mode == Mode.STARTING
        assert state.horn is True
        assert state.motor_run is False  # no motion during warning
        state = sim.run_for(2.0)
        assert state.mode == Mode.RUNNING
        assert state.horn is False
        assert state.motor_run is True
        assert state.beacon == "GREEN"

    def test_stop_from_running_returns_to_stopped(self, running_sim):
        state = running_sim.send(CommandType.STOP)
        state = running_sim.run_for(0.5)
        assert state.mode == Mode.STOPPED
        assert state.motor_run is False
        assert state.beacon == "AMBER"

    def test_stop_waits_for_station_cycle_to_finish(self, running_sim):
        for _ in range(2000):
            running_sim.step()
            if running_sim.state.station.part_id is not None:
                break
        assert running_sim.state.station.part_id is not None
        state = running_sim.send(CommandType.STOP)
        assert state.mode == Mode.STOPPING
        state = running_sim.run_for(4.0)
        assert state.mode == Mode.STOPPED
        assert state.station.part_id is None  # cycle completed, not aborted
