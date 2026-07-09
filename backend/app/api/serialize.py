"""CellState → JSON-safe dict for the HMI, WebSocket, and MQTT."""
from .. import config
from ..sim.model import CellState


def serialize_state(state: CellState) -> dict:
    return {
        "sim_time": round(state.sim_time, 2),
        "scan_count": state.scan_count,
        "scan_time_ms": state.scan_time_ms,
        "mode": state.mode,
        "beacon": state.beacon,
        "horn": state.horn,
        "motor_run": state.motor_run,
        "clamp_closed": state.clamp_closed,
        "belt_speed": state.belt_speed_setpoint,
        "estop_pressed": state.inputs.estop_pressed,
        "guard_closed": state.inputs.guard_closed,
        "injected_faults": sorted(state.inputs.injected_faults),
        "faults": sorted(state.faults),
        "running_time": round(state.running_time, 1),
        "sensors": {
            "PE1_INFEED": bool(state.tags.get("PE1_INFEED", False)),
            "PE2_STATION": bool(state.tags.get("PE2_STATION", False)),
            "PE3_OUTFEED": bool(state.tags.get("PE3_OUTFEED", False)),
        },
        "station": {
            "phase": state.station.phase,
            "timer": round(state.station.timer, 2),
            "part_id": state.station.part_id,
        },
        "parts": [
            {
                "id": p.id,
                "position": round(p.position, 2),
                "processed": p.processed,
                "jammed": p.jammed,
            }
            for p in state.parts
        ],
        "alarms": [
            {
                "id": a.id,
                "code": a.code,
                "message": a.message,
                "severity": a.severity,
                "state": a.state,
                "raised_at": round(a.raised_at, 2),
                "cleared_at": round(a.cleared_at, 2) if a.cleared_at is not None else None,
            }
            for a in state.alarms
        ],
        "counters": {
            "parts_in": state.counters.parts_in,
            "parts_out": state.counters.parts_out,
            "parts_good": state.counters.parts_good,
            "parts_scrap": state.counters.parts_scrap,
        },
        "tags": {k: bool(v) for k, v in state.tags.items()},
    }


def serialize_meta() -> dict:
    """Static plant geometry so the HMI never hardcodes layout."""
    from ..sim.model import INJECTABLE_FAULTS

    return {
        "belt_length": config.BELT_LENGTH,
        "sensors": {
            "PE1_INFEED": config.SENSOR_PE1_POS,
            "PE2_STATION": config.SENSOR_PE2_POS,
            "PE3_OUTFEED": config.SENSOR_PE3_POS,
        },
        "sensor_window": config.SENSOR_WINDOW,
        "speed_limits": {"min": config.MIN_BELT_SPEED, "max": config.MAX_BELT_SPEED},
        "injectable_faults": list(INJECTABLE_FAULTS),
    }
