"""One PLC scan, as a pure function.

Scan order mirrors a real PLC cycle:
  1. Latch the input image (operator commands → inputs/setpoints)
  2. Fault detection (condition faults + jam watchdog)
  3. Supervisory mode state machine
  4. Ladder logic evaluation → output coils
  5. Write outputs (motor, horn, beacon)
  6. Plant physics (spawn, station, part motion)
  7. Bookkeeping (timers, counters, tag snapshot for the HMI)

`scan()` also diffs old vs new state to emit events (mode changes, alarm
raises/clears, produced parts) so logging and MQTT publishing stay outside
the pure core.
"""
from .. import config
from . import alarms as alarms_mod
from . import faults as faults_mod
from . import logic, parts
from .commands import Command, CommandType
from .ladder import evaluate_ladder
from .model import AlarmState, CellState, FaultCode, Mode, with_changes
from .tags import build_tags


def scan(state: CellState, commands: tuple[Command, ...], dt: float) -> tuple[CellState, list[dict]]:
    prev = state

    # 1. Input image
    state = logic.apply_input_commands(state, commands)
    state = _apply_maintenance_commands(state, commands)

    # 2. Fault detection (jam watchdog uses last scan's motor command)
    state = faults_mod.detect_faults(state, dt)

    # 3. Mode state machine
    state = logic.apply_mode_transitions(state, commands, dt)

    # 4. Ladder logic
    tags = evaluate_ladder(build_tags(state))

    # 5. Output image
    state = with_changes(
        state,
        motor_run=tags["MOTOR_RUN"],
        horn=tags["HORN"],
        beacon=_beacon_color(tags),
        tags=tags,
    )

    # 6. Plant physics
    state = parts.update_station(state, dt)
    state = parts.spawn_parts(state, dt)
    state = parts.move_parts(state, dt)

    # 7. Bookkeeping
    state = faults_mod.detect_faults(state, 0.0)  # re-sync after physics
    state = alarms_mod.sync_alarms(state, faults_mod.FAULT_MESSAGES)
    state = with_changes(
        state,
        sim_time=state.sim_time + dt,
        scan_count=state.scan_count + 1,
        running_time=state.running_time + (dt if state.mode == Mode.RUNNING else 0.0),
    )

    return state, diff_events(prev, state)


def _apply_maintenance_commands(state: CellState, commands: tuple[Command, ...]) -> CellState:
    for cmd in commands:
        if cmd.type == CommandType.ACK_ALARM:
            raw = (cmd.payload or {}).get("alarm_id")
            alarm_id = raw if isinstance(raw, int) else None
            state = alarms_mod.acknowledge(state, alarm_id)
        elif cmd.type == CommandType.CLEAR_FAULT:
            code = (cmd.payload or {}).get("code")
            if code == FaultCode.PART_JAM:
                # Clearing a jam means the operator physically removed the part.
                state = parts.clear_jammed_parts(state)
    return state


def _beacon_color(tags: dict[str, bool]) -> str:
    if tags.get("BEACON_RED"):
        return "RED"
    if tags.get("BEACON_GREEN"):
        return "GREEN"
    return "AMBER"


def diff_events(prev: CellState, new: CellState) -> list[dict]:
    """Derive discrete events from two consecutive snapshots."""
    events: list[dict] = []
    ts = new.sim_time

    if prev.mode != new.mode:
        events.append({
            "type": "mode_change",
            "sim_time": ts,
            "severity": "INFO",
            "message": f"Mode {prev.mode} → {new.mode}",
            "data": {"from": prev.mode, "to": new.mode},
        })

    prev_ids = {a.id: a for a in prev.alarms}
    for alarm in new.alarms:
        before = prev_ids.get(alarm.id)
        if before is None:
            events.append({
                "type": "alarm_raised",
                "sim_time": ts,
                "severity": alarm.severity,
                "message": f"ALARM {alarm.code}: {alarm.message}",
                "data": {"alarm_id": alarm.id, "code": alarm.code},
            })
        elif before.state != alarm.state and alarm.state == AlarmState.CLEARED_UNACKED:
            events.append({
                "type": "alarm_cleared",
                "sim_time": ts,
                "severity": "INFO",
                "message": f"Alarm {alarm.code} condition cleared",
                "data": {"alarm_id": alarm.id, "code": alarm.code},
            })

    produced = new.counters.parts_out - prev.counters.parts_out
    if produced > 0:
        events.append({
            "type": "part_produced",
            "sim_time": ts,
            "severity": "INFO",
            "message": f"Part completed ({new.counters.parts_good} good / {new.counters.parts_out} total)",
            "data": {"parts_out": new.counters.parts_out, "parts_good": new.counters.parts_good},
        })

    return events


def initial_state() -> CellState:
    return CellState(belt_speed_setpoint=config.DEFAULT_BELT_SPEED)
