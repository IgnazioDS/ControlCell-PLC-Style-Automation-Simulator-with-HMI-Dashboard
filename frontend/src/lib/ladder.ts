// IEC 61131-3 ladder semantics, mirrored from backend/app/sim/ladder.py:
// a contact conducts when tag != negated; a branch is an AND of contacts;
// a rung is an OR of branches. Used to paint live power flow in the viewer.

import type { LadderContactDto, LadderRungDto } from "../types";

export type TagMap = Record<string, boolean>;

export function contactConducts(tags: TagMap, contact: LadderContactDto): boolean {
  return Boolean(tags[contact.tag]) !== contact.negated;
}

export function branchEnergized(tags: TagMap, branch: readonly LadderContactDto[]): boolean {
  return branch.every((contact) => contactConducts(tags, contact));
}

export function rungEnergized(tags: TagMap, rung: LadderRungDto): boolean {
  return rung.branches.some((branch) => branchEnergized(tags, branch));
}

/**
 * Coil state as reported by the PLC scan; falls back to evaluating the rung
 * locally if the tag is missing from the snapshot.
 */
export function coilEnergized(tags: TagMap, rung: LadderRungDto): boolean {
  const reported = tags[rung.coil];
  return reported !== undefined ? reported : rungEnergized(tags, rung);
}
