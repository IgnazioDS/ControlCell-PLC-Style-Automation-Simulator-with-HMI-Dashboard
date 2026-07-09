"""Fault injection, jam watchdog, and ISA-18.2 alarm lifecycle."""
from app.sim.commands import CommandType
from app.sim.model import AlarmState, FaultCode, Mode, Severity


class TestFaultInjection:
    def test_motor_overload_faults_the_cell(self, running_sim):
        state = running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        state = running_sim.step()
        assert state.mode == Mode.FAULTED
        assert FaultCode.MOTOR_OVERLOAD in state.faults
        assert state.motor_run is False

    def test_overload_recovery_procedure(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        # Reset while fault still active → refused.
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.FAULTED
        running_sim.send(CommandType.CLEAR_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.RESETTING
        state = running_sim.run_for(2.5)
        assert state.mode == Mode.STOPPED

    def test_stuck_sensor_fault_forces_sensor_on(self, running_sim):
        state = running_sim.send(CommandType.INJECT_FAULT, {"code": "SENSOR_PE1_STUCK"})
        state = running_sim.step()
        assert state.tags["PE1_INFEED"] is True  # stuck ON with no part there
        assert FaultCode.SENSOR_PE1_STUCK in state.faults


class TestJamWatchdog:
    def _run_until_jam_fault(self, sim, max_steps=5000):
        for _ in range(max_steps):
            sim.step()
            if FaultCode.PART_JAM in sim.state.faults:
                return True
        return False

    def test_jam_trips_after_watchdog_time(self, running_sim):
        running_sim.run_for(5.0)  # get at least one part on the belt
        assert len(running_sim.state.parts) >= 1
        running_sim.send(CommandType.INJECT_FAULT, {"code": "PART_JAM"})
        assert self._run_until_jam_fault(running_sim)
        assert running_sim.state.mode == Mode.FAULTED

    def test_jam_recovery_requires_clearing_part(self, running_sim):
        running_sim.run_for(5.0)
        running_sim.send(CommandType.INJECT_FAULT, {"code": "PART_JAM"})
        self._run_until_jam_fault(running_sim)
        # Operator clears injection AND removes the jammed part.
        running_sim.send(CommandType.CLEAR_FAULT, {"code": "PART_JAM"})
        running_sim.step()
        assert not any(p.jammed for p in running_sim.state.parts)
        state = running_sim.send(CommandType.RESET)
        assert state.mode == Mode.RESETTING

    def test_no_jam_fault_when_motor_off(self, running_sim):
        running_sim.run_for(5.0)
        running_sim.send(CommandType.STOP)
        running_sim.run_for(0.5)
        running_sim.send(CommandType.INJECT_FAULT, {"code": "PART_JAM"})
        state = running_sim.run_for(5.0)
        assert FaultCode.PART_JAM not in state.faults  # belt idle → nothing to jam


class TestAlarmLifecycle:
    def test_alarm_raised_with_fault(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        state = running_sim.step()
        alarm = next(a for a in state.alarms if a.code == FaultCode.MOTOR_OVERLOAD)
        assert alarm.state == AlarmState.ACTIVE_UNACKED
        assert alarm.severity == Severity.CRITICAL

    def test_ack_while_active_then_clear_retires_alarm(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        alarm_id = running_sim.state.alarms[0].id
        state = running_sim.send(CommandType.ACK_ALARM, {"alarm_id": alarm_id})
        assert state.alarms[0].state == AlarmState.ACTIVE_ACKED
        running_sim.send(CommandType.CLEAR_FAULT, {"code": "MOTOR_OVERLOAD"})
        state = running_sim.step()
        assert all(a.code != FaultCode.MOTOR_OVERLOAD for a in state.alarms)

    def test_clear_before_ack_leaves_cleared_unacked(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        running_sim.send(CommandType.CLEAR_FAULT, {"code": "MOTOR_OVERLOAD"})
        state = running_sim.step()
        alarm = next(a for a in state.alarms if a.code == FaultCode.MOTOR_OVERLOAD)
        assert alarm.state == AlarmState.CLEARED_UNACKED  # operator must still see it
        state = running_sim.send(CommandType.ACK_ALARM, {})
        assert all(a.code != FaultCode.MOTOR_OVERLOAD for a in state.alarms)

    def test_ack_all_with_empty_payload(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.send(CommandType.INJECT_FAULT, {"code": "SENSOR_PE1_STUCK"})
        running_sim.step()
        state = running_sim.send(CommandType.ACK_ALARM, {})
        assert all(a.state == AlarmState.ACTIVE_ACKED for a in state.alarms)

    def test_alarm_events_emitted(self, running_sim):
        running_sim.send(CommandType.INJECT_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        running_sim.send(CommandType.CLEAR_FAULT, {"code": "MOTOR_OVERLOAD"})
        running_sim.step()
        types = [e["type"] for e in running_sim.events]
        assert "alarm_raised" in types
        assert "alarm_cleared" in types

    def test_estop_raises_critical_alarm(self, running_sim):
        state = running_sim.send(CommandType.ESTOP_PRESS)
        alarm = next(a for a in state.alarms if a.code == FaultCode.ESTOP_PRESSED)
        assert alarm.severity == Severity.CRITICAL
