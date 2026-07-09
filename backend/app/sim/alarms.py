"""ISA-18.2 style alarm lifecycle management.

An alarm tracks a fault code through three states:
  ACTIVE_UNACKED → (operator ack) → ACTIVE_ACKED → (condition clears) → removed
  ACTIVE_UNACKED → (condition clears) → CLEARED_UNACKED → (ack) → removed

The two-dimensional state (condition x acknowledgement) is what industrial
alarm systems use so an operator can never miss a fault that flapped while
they were away.
"""
from dataclasses import replace

from .model import Alarm, AlarmState, CellState, FaultCode, Severity, with_changes

ALARM_SEVERITY: dict[FaultCode, Severity] = {
    FaultCode.ESTOP_PRESSED: Severity.CRITICAL,
    FaultCode.GUARD_OPEN: Severity.CRITICAL,
    FaultCode.MOTOR_OVERLOAD: Severity.CRITICAL,
    FaultCode.PART_JAM: Severity.WARNING,
    FaultCode.SENSOR_PE1_STUCK: Severity.WARNING,
    FaultCode.SENSOR_PE3_STUCK: Severity.WARNING,
}


def sync_alarms(state: CellState, messages: dict[FaultCode, str]) -> CellState:
    """Reconcile the alarm list with the active fault set. Pure."""
    alarms = list(state.alarms)
    next_id = state.next_alarm_id
    active_codes = {a.code for a in alarms if a.state != AlarmState.CLEARED_UNACKED}

    # Raise alarms for new faults.
    for code in sorted(state.faults):
        if code not in active_codes:
            alarms.append(
                Alarm(
                    id=next_id,
                    code=code,
                    message=messages.get(code, str(code)),
                    severity=ALARM_SEVERITY.get(code, Severity.WARNING),
                    state=AlarmState.ACTIVE_UNACKED,
                    raised_at=state.sim_time,
                )
            )
            next_id += 1

    # Transition alarms whose fault condition has gone away.
    updated: list[Alarm] = []
    for alarm in alarms:
        fault_active = alarm.code in state.faults
        if fault_active or alarm.state == AlarmState.CLEARED_UNACKED:
            updated.append(alarm)
        elif alarm.state == AlarmState.ACTIVE_UNACKED:
            updated.append(
                replace(alarm, state=AlarmState.CLEARED_UNACKED, cleared_at=state.sim_time)
            )
        else:  # ACTIVE_ACKED and condition gone → alarm fully retires
            continue

    return with_changes(state, alarms=tuple(updated), next_alarm_id=next_id)


def acknowledge(state: CellState, alarm_id: int | None) -> CellState:
    """Ack one alarm (or all when alarm_id is None). Pure."""
    updated: list[Alarm] = []
    for alarm in state.alarms:
        target = alarm_id is None or alarm.id == alarm_id
        if not target:
            updated.append(alarm)
        elif alarm.state == AlarmState.ACTIVE_UNACKED:
            updated.append(replace(alarm, state=AlarmState.ACTIVE_ACKED))
        elif alarm.state == AlarmState.CLEARED_UNACKED:
            continue  # cleared + acked → retires
        else:
            updated.append(alarm)
    return with_changes(state, alarms=tuple(updated))
