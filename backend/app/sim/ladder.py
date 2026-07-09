"""Ladder-logic representation and evaluator.

Rungs are declared as data so the HMI can render them graphically with live
contact/coil energization. Each rung is an OR of branches; each branch is an
AND of contacts. A contact reads a tag either normally-open (passes when the
tag is TRUE) or normally-closed (passes when FALSE) — exactly IEC 61131-3
ladder semantics for -| |- and -|/|- elements.

The rungs below ARE the interlock logic: the engine drives its physical
outputs (motor, horn, beacon) from the coils this evaluator produces.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Contact:
    tag: str
    negated: bool = False  # True → normally-closed -|/|-


@dataclass(frozen=True)
class Rung:
    number: int
    comment: str
    branches: tuple[tuple[Contact, ...], ...]  # OR of ANDed contact series
    coil: str


RUNGS: tuple[Rung, ...] = (
    Rung(
        number=1,
        comment="Safety chain: e-stop healthy AND guard closed AND no critical fault",
        branches=((Contact("ESTOP_OK"), Contact("GUARD_CLOSED"), Contact("NO_FAULT")),),
        coil="SAFETY_OK",
    ),
    Rung(
        number=2,
        comment="Conveyor motor: safety chain made, mode RUNNING, station not clamped",
        branches=((Contact("SAFETY_OK"), Contact("MODE_RUNNING"), Contact("STATION_BUSY", negated=True)),),
        coil="MOTOR_RUN",
    ),
    Rung(
        number=3,
        comment="Start-up warning horn during STARTING or RESETTING",
        branches=(
            (Contact("MODE_STARTING"),),
            (Contact("MODE_RESETTING"),),
        ),
        coil="HORN",
    ),
    Rung(
        number=4,
        comment="Red beacon: any fault/e-stop condition latched",
        branches=((Contact("MODE_FAULTED"),),),
        coil="BEACON_RED",
    ),
    Rung(
        number=5,
        comment="Green beacon: cell running or starting under healthy safety chain",
        branches=(
            (Contact("SAFETY_OK"), Contact("MODE_RUNNING")),
            (Contact("SAFETY_OK"), Contact("MODE_STARTING")),
        ),
        coil="BEACON_GREEN",
    ),
    Rung(
        number=6,
        comment="Amber beacon: healthy and stopped, awaiting start",
        branches=((Contact("SAFETY_OK"), Contact("MODE_STOPPED")),),
        coil="BEACON_AMBER",
    ),
)


def evaluate_rung(rung: Rung, tags: dict[str, bool]) -> bool:
    """OR across branches, AND across contacts within a branch."""
    return any(
        all(tags.get(c.tag, False) != c.negated for c in branch)
        for branch in rung.branches
    )


def evaluate_ladder(tags: dict[str, bool]) -> dict[str, bool]:
    """Evaluate rungs top-to-bottom; earlier coils are visible to later rungs.

    Returns a NEW tag dict (input tags + energized coils) — the caller's dict
    is never mutated.
    """
    result = dict(tags)
    for rung in RUNGS:
        result[rung.coil] = evaluate_rung(rung, result)
    return result


def ladder_as_dict() -> list[dict]:
    """Serializable rung definitions for the HMI's ladder viewer."""
    return [
        {
            "number": r.number,
            "comment": r.comment,
            "coil": r.coil,
            "branches": [
                [{"tag": c.tag, "negated": c.negated} for c in branch]
                for branch in r.branches
            ],
        }
        for r in RUNGS
    ]
