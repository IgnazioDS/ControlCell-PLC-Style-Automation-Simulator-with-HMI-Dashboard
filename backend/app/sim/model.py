"""Immutable domain model for the ControlCell simulation.

Every scan produces a brand-new `CellState`; nothing is mutated in place.
That mirrors how a real PLC works with an *input image* and *output image*
per scan, and it lets the WebSocket broadcaster serialize a snapshot without
locking against the scan task.
"""
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Mapping


class Mode(StrEnum):
    """Top-level machine state (the 'mode' state machine)."""
    STOPPED = "STOPPED"
    STARTING = "STARTING"      # warning horn before motion
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"      # controlled decel / finish cycle
    FAULTED = "FAULTED"        # latched fault, needs clear + reset
    ESTOP = "ESTOP"            # e-stop latched, needs release + reset
    RESETTING = "RESETTING"    # homing/purge after reset command


class StationPhase(StrEnum):
    IDLE = "IDLE"
    CLAMPING = "CLAMPING"
    PROCESSING = "PROCESSING"
    RELEASING = "RELEASING"


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlarmState(StrEnum):
    """ISA-18.2 style alarm lifecycle."""
    ACTIVE_UNACKED = "ACTIVE_UNACKED"
    ACTIVE_ACKED = "ACTIVE_ACKED"
    CLEARED_UNACKED = "CLEARED_UNACKED"


class FaultCode(StrEnum):
    ESTOP_PRESSED = "ESTOP_PRESSED"
    GUARD_OPEN = "GUARD_OPEN"
    MOTOR_OVERLOAD = "MOTOR_OVERLOAD"
    PART_JAM = "PART_JAM"
    SENSOR_PE1_STUCK = "SENSOR_PE1_STUCK"
    SENSOR_PE3_STUCK = "SENSOR_PE3_STUCK"


# Faults an operator may inject from the HMI for training/testing.
INJECTABLE_FAULTS: tuple[FaultCode, ...] = (
    FaultCode.MOTOR_OVERLOAD,
    FaultCode.PART_JAM,
    FaultCode.SENSOR_PE1_STUCK,
    FaultCode.SENSOR_PE3_STUCK,
)


@dataclass(frozen=True)
class Part:
    id: int
    position: float          # belt units, 0 → 100
    processed: bool = False
    jammed: bool = False     # a jammed part refuses to advance
    created_at: float = 0.0  # sim time seconds


@dataclass(frozen=True)
class StationState:
    phase: StationPhase = StationPhase.IDLE
    timer: float = 0.0
    part_id: int | None = None


@dataclass(frozen=True)
class Alarm:
    id: int
    code: str
    message: str
    severity: Severity
    state: AlarmState
    raised_at: float
    cleared_at: float | None = None


@dataclass(frozen=True)
class Inputs:
    """The physical-world inputs latched at the top of each scan."""
    estop_pressed: bool = False
    guard_closed: bool = True
    injected_faults: frozenset[FaultCode] = frozenset()


@dataclass(frozen=True)
class Counters:
    parts_in: int = 0
    parts_out: int = 0
    parts_good: int = 0
    parts_scrap: int = 0


@dataclass(frozen=True)
class CellState:
    sim_time: float = 0.0
    scan_count: int = 0
    mode: Mode = Mode.STOPPED
    mode_timer: float = 0.0
    inputs: Inputs = field(default_factory=Inputs)
    parts: tuple[Part, ...] = ()
    next_part_id: int = 1
    next_alarm_id: int = 1
    spawn_timer: float = 0.0
    station: StationState = field(default_factory=StationState)
    belt_speed_setpoint: float = 12.0
    motor_run: bool = False       # output coil driving the belt
    clamp_closed: bool = False
    horn: bool = False
    beacon: str = "AMBER"         # RED | AMBER | GREEN stack light
    faults: frozenset[FaultCode] = frozenset()
    alarms: tuple[Alarm, ...] = ()
    counters: Counters = field(default_factory=Counters)
    jam_timer: float = 0.0
    running_time: float = 0.0
    tags: Mapping[str, bool] = field(default_factory=dict)
    scan_time_ms: float = 0.0


def with_changes(state: CellState, **kwargs) -> CellState:
    """Thin alias over dataclasses.replace to keep call sites terse."""
    return replace(state, **kwargs)
