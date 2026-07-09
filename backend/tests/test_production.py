"""Part flow: spawning, station processing, and production counting."""
from app.sim.commands import CommandType
from app.sim.model import Mode, StationPhase


class TestPartFlow:
    def test_parts_spawn_while_running(self, running_sim):
        state = running_sim.run_for(10.0)
        assert state.counters.parts_in >= 2
        assert len(state.parts) >= 1

    def test_no_spawning_while_stopped(self, sim):
        state = sim.run_for(10.0)
        assert state.counters.parts_in == 0
        assert state.parts == ()

    def test_part_gets_processed_at_station(self, running_sim):
        seen_phases = set()
        for _ in range(3000):
            running_sim.step()
            seen_phases.add(running_sim.state.station.phase)
            if any(p.processed for p in running_sim.state.parts):
                break
        assert StationPhase.CLAMPING in seen_phases
        assert StationPhase.PROCESSING in seen_phases
        assert any(p.processed for p in running_sim.state.parts)

    def test_belt_pauses_while_station_busy(self, running_sim):
        for _ in range(3000):
            running_sim.step()
            if running_sim.state.station.phase == StationPhase.PROCESSING:
                break
        assert running_sim.state.station.phase == StationPhase.PROCESSING
        assert running_sim.state.motor_run is False
        assert running_sim.state.clamp_closed is True

    def test_processed_parts_count_as_good(self, running_sim):
        state = running_sim.run_for(60.0)
        assert state.counters.parts_out >= 3
        assert state.counters.parts_good == state.counters.parts_out
        assert state.counters.parts_scrap == 0

    def test_counter_invariant_in_equals_out_plus_wip(self, running_sim):
        state = running_sim.run_for(45.0)
        assert state.counters.parts_in == state.counters.parts_out + len(state.parts)

    def test_running_time_accumulates_only_when_running(self, sim):
        sim.run_for(2.0)
        assert sim.state.running_time == 0.0
        sim.start_and_run()
        sim.run_for(5.0)
        assert sim.state.running_time > 4.0

    def test_part_produced_event_emitted(self, running_sim):
        running_sim.run_for(60.0)
        assert any(e["type"] == "part_produced" for e in running_sim.events)

    def test_speed_setpoint_changes_throughput(self, sim):
        sim.send(CommandType.SET_SPEED, {"speed": 25.0})
        sim.start_and_run()
        state = sim.run_for(30.0)
        fast_out = state.counters.parts_out

        slow = type(sim)()
        slow.send(CommandType.SET_SPEED, {"speed": 4.0})
        slow.start_and_run()
        slow_state = slow.run_for(30.0)
        assert fast_out > slow_state.counters.parts_out

    def test_speed_command_clamped_to_limits(self, sim):
        state = sim.send(CommandType.SET_SPEED, {"speed": 9999.0})
        assert state.belt_speed_setpoint <= 25.0
        state = sim.send(CommandType.SET_SPEED, {"speed": -5})
        assert state.belt_speed_setpoint >= 4.0


class TestModeInteractions:
    def test_start_only_from_stopped(self, running_sim):
        state = running_sim.send(CommandType.START)  # already running → ignored
        assert state.mode == Mode.RUNNING

    def test_spawn_timer_resets_when_not_running(self, running_sim):
        running_sim.run_for(3.5)  # just below spawn interval
        running_sim.send(CommandType.STOP)
        running_sim.run_for(1.0)
        assert running_sim.state.spawn_timer == 0.0
