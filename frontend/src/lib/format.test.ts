import { describe, expect, it } from "vitest";

import {
  formatDuration,
  formatSimTime,
  humanizeCode,
  scrapPercent,
  throughputPerHour,
} from "./format";

describe("formatDuration", () => {
  it("renders minutes and seconds under an hour", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(62)).toBe("1:02");
    expect(formatDuration(59.9)).toBe("0:59");
  });

  it("adds an hours field at 3600s and beyond", () => {
    expect(formatDuration(3600)).toBe("1:00:00");
    expect(formatDuration(3723)).toBe("1:02:03");
  });

  it("clamps negative input to zero", () => {
    expect(formatDuration(-5)).toBe("0:00");
  });
});

describe("formatSimTime", () => {
  it("appends tenths of a second", () => {
    expect(formatSimTime(62.34)).toBe("1:02.3");
    expect(formatSimTime(0)).toBe("0:00.0");
  });
});

describe("throughputPerHour", () => {
  it("returns null before enough runtime accumulated", () => {
    expect(throughputPerHour(3, 10)).toBeNull();
  });

  it("extrapolates counts to an hourly rate", () => {
    expect(throughputPerHour(30, 3600)).toBe(30);
    expect(throughputPerHour(10, 600)).toBe(60);
  });
});

describe("scrapPercent", () => {
  it("returns null before any part finished", () => {
    expect(scrapPercent(0, 0)).toBeNull();
  });

  it("computes scrap share of finished parts", () => {
    expect(scrapPercent(9, 1)).toBe(10);
    expect(scrapPercent(10, 0)).toBe(0);
  });
});

describe("humanizeCode", () => {
  it("turns SNAKE_CASE codes into title case", () => {
    expect(humanizeCode("MOTOR_OVERLOAD")).toBe("Motor Overload");
    expect(humanizeCode("SENSOR_PE1_STUCK")).toBe("Sensor Pe1 Stuck");
  });
});
