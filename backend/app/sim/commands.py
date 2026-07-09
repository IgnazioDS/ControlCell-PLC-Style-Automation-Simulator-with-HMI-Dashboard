"""Operator commands accepted by the engine.

Commands arrive from the HMI (REST) between scans and are applied while
latching the input image — the software analog of an operator pressing a
physical pushbutton wired to a PLC input.
"""
from dataclasses import dataclass
from enum import StrEnum


class CommandType(StrEnum):
    START = "START"
    STOP = "STOP"
    ESTOP_PRESS = "ESTOP_PRESS"
    ESTOP_RELEASE = "ESTOP_RELEASE"
    RESET = "RESET"
    GUARD_OPEN = "GUARD_OPEN"
    GUARD_CLOSE = "GUARD_CLOSE"
    ACK_ALARM = "ACK_ALARM"        # payload: {"alarm_id": int} or {} for all
    INJECT_FAULT = "INJECT_FAULT"  # payload: {"code": FaultCode}
    CLEAR_FAULT = "CLEAR_FAULT"    # payload: {"code": FaultCode}
    SET_SPEED = "SET_SPEED"        # payload: {"speed": float}


@dataclass(frozen=True)
class Command:
    type: CommandType
    payload: dict | None = None
