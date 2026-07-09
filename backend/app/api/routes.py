"""REST endpoints for the HMI and external integrations."""
import logging

from fastapi import APIRouter, HTTPException, Query, Request

from ..sim.commands import Command
from ..sim.ladder import ladder_as_dict
from .schemas import CommandRequest, validate_payload
from .serialize import serialize_meta, serialize_state

logger = logging.getLogger("controlcell.api")

router = APIRouter(prefix="/api")


@router.get("/health")
def health(request: Request) -> dict:
    runtime = request.app.state.runtime
    return {
        "ok": True,
        "scan_count": runtime.state.scan_count,
        "mode": runtime.state.mode,
        "mqtt_enabled": request.app.state.mqtt.enabled,
    }


@router.get("/state")
def get_state(request: Request) -> dict:
    return {"success": True, "data": serialize_state(request.app.state.runtime.state), "error": None}


@router.get("/meta")
def get_meta() -> dict:
    return {"success": True, "data": serialize_meta(), "error": None}


@router.get("/ladder")
def get_ladder() -> dict:
    return {"success": True, "data": ladder_as_dict(), "error": None}


@router.get("/events")
def get_events(request: Request, limit: int = Query(default=100, ge=1, le=500)) -> dict:
    return {"success": True, "data": request.app.state.event_log.recent(limit), "error": None}


@router.post("/command")
def post_command(request: Request, body: CommandRequest) -> dict:
    error = validate_payload(body)
    if error is not None:
        raise HTTPException(status_code=422, detail=error)

    runtime = request.app.state.runtime
    runtime.submit(Command(type=body.type, payload=body.payload))
    logger.info("Command accepted: %s %s", body.type, body.payload or "")
    request.app.state.event_log.record([{
        "type": "command",
        "sim_time": round(runtime.state.sim_time, 2),
        "severity": "INFO",
        "message": f"Operator command: {body.type}",
        "data": {"command": body.type, "payload": body.payload},
    }])
    return {"success": True, "data": {"accepted": body.type}, "error": None}
