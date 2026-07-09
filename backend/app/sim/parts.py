"""Conveyor and processing-station physics.

Parts ride the belt when MOTOR_RUN is energized, pause at the station for a
clamp → process → release cycle, and are counted off the end of the belt.
Everything here is pure: state in, new state out.
"""
from dataclasses import replace

from .. import config
from .model import (
    CellState,
    Counters,
    FaultCode,
    Mode,
    Part,
    StationPhase,
    StationState,
    with_changes,
)

_STATION_LO = config.SENSOR_PE2_POS - config.SENSOR_WINDOW
_STATION_HI = config.SENSOR_PE2_POS + config.SENSOR_WINDOW


def spawn_parts(state: CellState, dt: float) -> CellState:
    """Feed new parts onto the belt at a fixed cadence while RUNNING."""
    if state.mode != Mode.RUNNING:
        return with_changes(state, spawn_timer=0.0)

    timer = state.spawn_timer + dt
    if timer < config.SPAWN_INTERVAL_S:
        return with_changes(state, spawn_timer=timer)

    blocked = any(p.position < config.MIN_PART_SPACING for p in state.parts)
    if blocked:
        # Hold the timer at threshold: spawn as soon as the infeed clears.
        return with_changes(state, spawn_timer=config.SPAWN_INTERVAL_S)

    part = Part(id=state.next_part_id, position=0.0, created_at=state.sim_time)
    return with_changes(
        state,
        spawn_timer=0.0,
        next_part_id=state.next_part_id + 1,
        parts=state.parts + (part,),
        counters=replace(state.counters, parts_in=state.counters.parts_in + 1),
    )


def move_parts(state: CellState, dt: float) -> CellState:
    """Advance parts along the belt; remove and count parts off the end."""
    if not state.motor_run:
        return state

    speed = state.belt_speed_setpoint
    jam_active = FaultCode.PART_JAM in state.inputs.injected_faults

    moved: list[Part] = []
    counters = state.counters
    for part in state.parts:
        if jam_active or part.jammed:
            # A jammed part (or global jam injection) refuses to advance.
            moved.append(replace(part, jammed=True) if not part.jammed else part)
            continue
        held = state.station.part_id == part.id and state.station.phase != StationPhase.IDLE
        if held:
            moved.append(part)
            continue
        new_pos = part.position + speed * dt
        if new_pos >= config.BELT_LENGTH:
            counters = _count_out(counters, part)
        else:
            moved.append(replace(part, position=new_pos))

    return with_changes(state, parts=tuple(moved), counters=counters)


def _count_out(counters: Counters, part: Part) -> Counters:
    return replace(
        counters,
        parts_out=counters.parts_out + 1,
        parts_good=counters.parts_good + (1 if part.processed else 0),
        parts_scrap=counters.parts_scrap + (0 if part.processed else 1),
    )


def update_station(state: CellState, dt: float) -> CellState:
    """Clamp → process → release sequence for the part at PE2."""
    station = state.station

    if station.phase == StationPhase.IDLE:
        if state.mode != Mode.RUNNING:
            return state
        candidate = next(
            (
                p for p in state.parts
                if not p.processed and not p.jammed and _STATION_LO <= p.position <= _STATION_HI
            ),
            None,
        )
        if candidate is None:
            return state
        return with_changes(
            state,
            station=StationState(phase=StationPhase.CLAMPING, timer=0.0, part_id=candidate.id),
            clamp_closed=True,
        )

    # Safety: abort the cycle (release clamp) if the cell leaves RUNNING
    # for anything other than a controlled stop finishing its cycle.
    if state.mode in (Mode.ESTOP, Mode.FAULTED):
        return with_changes(state, station=StationState(), clamp_closed=False)

    timer = station.timer + dt
    if station.phase == StationPhase.CLAMPING and timer >= config.CLAMP_TIME_S:
        return with_changes(
            state, station=replace(station, phase=StationPhase.PROCESSING, timer=0.0)
        )
    if station.phase == StationPhase.PROCESSING and timer >= config.PROCESS_TIME_S:
        parts = tuple(
            replace(p, processed=True) if p.id == station.part_id else p for p in state.parts
        )
        return with_changes(
            state,
            parts=parts,
            station=replace(station, phase=StationPhase.RELEASING, timer=0.0),
        )
    if station.phase == StationPhase.RELEASING and timer >= config.RELEASE_TIME_S:
        return with_changes(state, station=StationState(), clamp_closed=False)

    return with_changes(state, station=replace(station, timer=timer))


def clear_jammed_parts(state: CellState) -> CellState:
    """Operator 'removed the jammed part': un-jam every stuck part."""
    parts = tuple(replace(p, jammed=False) for p in state.parts)
    return with_changes(state, parts=parts, jam_timer=0.0)
