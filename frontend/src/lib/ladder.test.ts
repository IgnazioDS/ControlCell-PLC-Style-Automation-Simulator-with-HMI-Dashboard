import { describe, expect, it } from "vitest";

import type { LadderRungDto } from "../types";
import { branchEnergized, coilEnergized, contactConducts, rungEnergized } from "./ladder";

describe("contactConducts", () => {
  it("normally-open contact conducts when the tag is true", () => {
    expect(contactConducts({ A: true }, { tag: "A", negated: false })).toBe(true);
    expect(contactConducts({ A: false }, { tag: "A", negated: false })).toBe(false);
  });

  it("normally-closed contact conducts when the tag is false", () => {
    expect(contactConducts({ A: false }, { tag: "A", negated: true })).toBe(true);
    expect(contactConducts({ A: true }, { tag: "A", negated: true })).toBe(false);
  });

  it("treats a missing tag as false, matching the PLC evaluator", () => {
    expect(contactConducts({}, { tag: "MISSING", negated: false })).toBe(false);
    expect(contactConducts({}, { tag: "MISSING", negated: true })).toBe(true);
  });
});

describe("branchEnergized", () => {
  it("requires every contact in series to conduct (AND)", () => {
    const branch = [
      { tag: "A", negated: false },
      { tag: "B", negated: false },
    ];
    expect(branchEnergized({ A: true, B: true }, branch)).toBe(true);
    expect(branchEnergized({ A: true, B: false }, branch)).toBe(false);
  });

  it("an empty branch conducts (bare wire)", () => {
    expect(branchEnergized({}, [])).toBe(true);
  });
});

const HORN_RUNG: LadderRungDto = {
  number: 3,
  comment: "Horn during STARTING or RESETTING",
  coil: "HORN",
  branches: [
    [{ tag: "MODE_STARTING", negated: false }],
    [{ tag: "MODE_RESETTING", negated: false }],
  ],
};

describe("rungEnergized", () => {
  it("energizes when any branch conducts (OR)", () => {
    expect(rungEnergized({ MODE_STARTING: true }, HORN_RUNG)).toBe(true);
    expect(rungEnergized({ MODE_RESETTING: true }, HORN_RUNG)).toBe(true);
    expect(rungEnergized({}, HORN_RUNG)).toBe(false);
  });

  it("honours negated contacts inside branches", () => {
    const rung: LadderRungDto = {
      number: 2,
      comment: "Motor",
      coil: "MOTOR_RUN",
      branches: [
        [
          { tag: "SAFETY_OK", negated: false },
          { tag: "STATION_BUSY", negated: true },
        ],
      ],
    };
    expect(rungEnergized({ SAFETY_OK: true, STATION_BUSY: false }, rung)).toBe(true);
    expect(rungEnergized({ SAFETY_OK: true, STATION_BUSY: true }, rung)).toBe(false);
  });
});

describe("coilEnergized", () => {
  it("prefers the PLC-reported coil tag over local evaluation", () => {
    // Local evaluation would say energized, but the PLC says no.
    expect(coilEnergized({ MODE_STARTING: true, HORN: false }, HORN_RUNG)).toBe(false);
  });

  it("falls back to local evaluation when the coil tag is absent", () => {
    expect(coilEnergized({ MODE_STARTING: true }, HORN_RUNG)).toBe(true);
    expect(coilEnergized({}, HORN_RUNG)).toBe(false);
  });
});
