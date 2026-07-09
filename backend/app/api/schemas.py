"""Request validation at the API boundary.

Commands are validated BEFORE they reach the engine: unknown types are
rejected by the enum, and per-type payload rules fail fast with a clear
message instead of being silently ignored inside the scan.
"""
from pydantic import BaseModel, Field

from ..sim.commands import CommandType
from ..sim.model import INJECTABLE_FAULTS, FaultCode
from .. import config


class CommandRequest(BaseModel):
    type: CommandType
    payload: dict = Field(default_factory=dict)


def validate_payload(req: CommandRequest) -> str | None:
    """Return an error message for invalid payloads, or None when valid."""
    if req.type in (CommandType.INJECT_FAULT, CommandType.CLEAR_FAULT):
        raw = req.payload.get("code")
        try:
            code = FaultCode(raw)
        except (ValueError, TypeError):
            return f"payload.code must be one of {[str(f) for f in INJECTABLE_FAULTS]}"
        if code not in INJECTABLE_FAULTS:
            return f"fault {code} cannot be injected/cleared manually"
    elif req.type == CommandType.SET_SPEED:
        speed = req.payload.get("speed")
        if not isinstance(speed, (int, float)) or isinstance(speed, bool):
            return "payload.speed must be a number"
        if not (config.MIN_BELT_SPEED <= float(speed) <= config.MAX_BELT_SPEED):
            return (
                f"payload.speed must be between {config.MIN_BELT_SPEED} "
                f"and {config.MAX_BELT_SPEED}"
            )
    elif req.type == CommandType.ACK_ALARM:
        alarm_id = req.payload.get("alarm_id")
        if alarm_id is not None and not isinstance(alarm_id, int):
            return "payload.alarm_id must be an integer or omitted"
    return None
