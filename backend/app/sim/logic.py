"""Mode state machine: the supervisory sequence of the cell.

Transition rules follow standard industrial practice:
- START only from STOPPED, and it passes through STARTING (warning horn).
- Any critical fault or e-stop preempts everything except a deeper latch.
- RESET is only honored once the underlying condition is gone (e-stop
  released, guard closed, faults cleared) and it never auto-starts motion:
  RESETTING homes the cell and lands in STOPPED.
"""
from dataclasses import replace

from .. import config
from .commands import Command, CommandType
from .model import CellState, FaultCode, Mode, with_changes


def _safety_faults_present(state: CellState) -> bool:
    return bool(state.faults)


def _enter(state: CellState, mode: Mode) -> CellState:
    return with_changes(state, mode=mode, mode_timer=0.0)


def apply_mode_transitions(state: CellState, commands: tuple[Command, ...], dt: float) -> CellState:
    """Advance the mode state machine one scan. Pure: returns a new state."""
    state = with_changes(state, mode_timer=state.mode_timer + dt)

    # --- Preemptive latches (highest priority, independent of commands) ------
    if state.inputs.estop_pressed and state.mode != Mode.ESTOP:
        return _enter(state, Mode.ESTOP)
    if state.mode not in (Mode.ESTOP, Mode.FAULTED) and _safety_faults_present(state):
        return _enter(state, Mode.FAULTED)

    # --- Operator commands -----------------------------------------------------
    for cmd in commands:
        if cmd.type == CommandType.START and state.mode == Mode.STOPPED:
            state = _enter(state, Mode.STARTING)
        elif cmd.type == CommandType.STOP and state.mode in (Mode.RUNNING, Mode.STARTING):
            state = _enter(state, Mode.STOPPING)
        elif cmd.type == CommandType.RESET and state.mode in (Mode.FAULTED, Mode.ESTOP):
            if not state.inputs.estop_pressed and not _safety_faults_present(state):
                state = _enter(state, Mode.RESETTING)

    # --- Timed transitions --------------------------------------------------------
    if state.mode == Mode.STARTING and state.mode_timer >= config.START_HORN_S:
        state = _enter(state, Mode.RUNNING)
    elif state.mode == Mode.STOPPING:
        # Controlled stop completes once the station finishes its cycle.
        from .model import StationPhase
        if state.station.phase == StationPhase.IDLE:
            state = _enter(state, Mode.STOPPED)
    elif state.mode == Mode.RESETTING and state.mode_timer >= config.RESET_HOMING_S:
        state = _enter(state, Mode.STOPPED)
    elif state.mode == Mode.FAULTED and not _safety_faults_present(state):
        # Condition gone but reset not yet commanded → stay latched (FAULTED).
        pass

    return state


def apply_input_commands(state: CellState, commands: tuple[Command, ...]) -> CellState:
    """Apply commands that change physical inputs / setpoints (input latching)."""
    inputs = state.inputs
    speed = state.belt_speed_setpoint
    for cmd in commands:
        if cmd.type == CommandType.ESTOP_PRESS:
            inputs = replace(inputs, estop_pressed=True)
        elif cmd.type == CommandType.ESTOP_RELEASE:
            inputs = replace(inputs, estop_pressed=False)
        elif cmd.type == CommandType.GUARD_OPEN:
            inputs = replace(inputs, guard_closed=False)
        elif cmd.type == CommandType.GUARD_CLOSE:
            inputs = replace(inputs, guard_closed=True)
        elif cmd.type == CommandType.INJECT_FAULT:
            code = _parse_fault(cmd)
            if code is not None:
                inputs = replace(inputs, injected_faults=inputs.injected_faults | {code})
        elif cmd.type == CommandType.CLEAR_FAULT:
            code = _parse_fault(cmd)
            if code is not None:
                inputs = replace(inputs, injected_faults=inputs.injected_faults - {code})
        elif cmd.type == CommandType.SET_SPEED:
            raw = (cmd.payload or {}).get("speed")
            if isinstance(raw, (int, float)):
                speed = max(config.MIN_BELT_SPEED, min(config.MAX_BELT_SPEED, float(raw)))
    return with_changes(state, inputs=inputs, belt_speed_setpoint=speed)


def _parse_fault(cmd: Command) -> FaultCode | None:
    raw = (cmd.payload or {}).get("code", "")
    try:
        return FaultCode(raw)
    except ValueError:
        return None
