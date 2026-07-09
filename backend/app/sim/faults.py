"""Fault detection: turn raw conditions into latched fault codes.

Two kinds of faults exist:
- Condition faults mirror a live condition (e-stop pressed, guard open,
  injected motor overload). They appear while the condition holds.
- Detected faults are produced by watchdogs (PART_JAM: parts not advancing
  while the motor runs). Once latched they persist until the operator clears
  the underlying injection and resets.
"""
from .. import config
from .model import CellState, FaultCode, Mode, with_changes

FAULT_MESSAGES: dict[FaultCode, str] = {
    FaultCode.ESTOP_PRESSED: "Emergency stop circuit open",
    FaultCode.GUARD_OPEN: "Safety guard door open while armed",
    FaultCode.MOTOR_OVERLOAD: "Conveyor motor overload trip",
    FaultCode.PART_JAM: "Part jam detected on conveyor",
    FaultCode.SENSOR_PE1_STUCK: "Infeed photo-eye PE1 stuck ON",
    FaultCode.SENSOR_PE3_STUCK: "Outfeed photo-eye PE3 stuck ON",
}


def detect_faults(state: CellState, dt: float) -> CellState:
    """Compute the active fault set for this scan. Pure."""
    faults = set(state.faults)

    # --- Condition faults -----------------------------------------------------
    _sync_condition(faults, FaultCode.ESTOP_PRESSED, state.inputs.estop_pressed)

    guard_violation = not state.inputs.guard_closed and state.mode in (
        Mode.RUNNING, Mode.STARTING, Mode.STOPPING,
    )
    if guard_violation:
        faults.add(FaultCode.GUARD_OPEN)
    elif state.inputs.guard_closed:
        faults.discard(FaultCode.GUARD_OPEN)

    for injectable in (
        FaultCode.MOTOR_OVERLOAD,
        FaultCode.SENSOR_PE1_STUCK,
        FaultCode.SENSOR_PE3_STUCK,
    ):
        _sync_condition(faults, injectable, injectable in state.inputs.injected_faults)

    # --- Jam watchdog: parts stalled while the motor is commanded on -----------
    jam_timer = state.jam_timer
    stalled = state.motor_run and any(p.jammed for p in state.parts)
    if stalled:
        jam_timer += dt
        if jam_timer >= config.JAM_WATCHDOG_S:
            faults.add(FaultCode.PART_JAM)
    else:
        jam_timer = 0.0
        if FaultCode.PART_JAM not in state.inputs.injected_faults and not any(
            p.jammed for p in state.parts
        ):
            faults.discard(FaultCode.PART_JAM)

    return with_changes(state, faults=frozenset(faults), jam_timer=jam_timer)


def _sync_condition(faults: set[FaultCode], code: FaultCode, active: bool) -> None:
    if active:
        faults.add(code)
    else:
        faults.discard(code)
