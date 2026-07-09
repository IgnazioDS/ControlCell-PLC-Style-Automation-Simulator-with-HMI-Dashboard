"""Derive the boolean tag table from a CellState.

Tags are the vocabulary the ladder rungs speak: every contact in a rung
references a tag by name. Keeping derivation in one pure function means the
ladder evaluator and the HMI's live rung view always agree on tag meaning.
"""
from .. import config
from .model import CellState, FaultCode, Mode, StationPhase


def _part_in_window(state: CellState, center: float) -> bool:
    lo, hi = center - config.SENSOR_WINDOW, center + config.SENSOR_WINDOW
    return any(lo <= p.position <= hi for p in state.parts)


def photo_eye(state: CellState, name: str, center: float) -> bool:
    """A photo-eye reads its zone unless fault injection has stuck it ON."""
    stuck = {
        "PE1": FaultCode.SENSOR_PE1_STUCK,
        "PE3": FaultCode.SENSOR_PE3_STUCK,
    }.get(name)
    if stuck is not None and stuck in state.inputs.injected_faults:
        return True
    return _part_in_window(state, center)


def build_tags(state: CellState) -> dict[str, bool]:
    """Compute every input/status tag the ladder can reference."""
    critical_faults = state.faults - {FaultCode.ESTOP_PRESSED, FaultCode.GUARD_OPEN}
    return {
        # Safety inputs
        "ESTOP_OK": not state.inputs.estop_pressed,
        "GUARD_CLOSED": state.inputs.guard_closed,
        "NO_FAULT": len(critical_faults) == 0,
        # Photo-eyes
        "PE1_INFEED": photo_eye(state, "PE1", config.SENSOR_PE1_POS),
        "PE2_STATION": photo_eye(state, "PE2", config.SENSOR_PE2_POS),
        "PE3_OUTFEED": photo_eye(state, "PE3", config.SENSOR_PE3_POS),
        # Mode status bits
        "MODE_RUNNING": state.mode == Mode.RUNNING,
        "MODE_STARTING": state.mode == Mode.STARTING,
        "MODE_STOPPED": state.mode == Mode.STOPPED,
        "MODE_FAULTED": state.mode in (Mode.FAULTED, Mode.ESTOP),
        "MODE_RESETTING": state.mode == Mode.RESETTING,
        # Station status
        "STATION_IDLE": state.station.phase == StationPhase.IDLE,
        "STATION_BUSY": state.station.phase != StationPhase.IDLE,
    }
