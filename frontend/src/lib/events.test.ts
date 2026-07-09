import { describe, expect, it } from "vitest";

import type { EventDto } from "../types";
import { EVENT_FEED_LIMIT, mergeEvents } from "./events";

function event(seq: number | undefined, message = `event ${seq}`): EventDto {
  return { seq, type: "test", sim_time: seq ?? 0, severity: "INFO", message };
}

describe("mergeEvents", () => {
  it("appends new events after existing ones", () => {
    const merged = mergeEvents([event(1)], [event(2), event(3)]);
    expect(merged.map((e) => e.seq)).toEqual([1, 2, 3]);
  });

  it("drops incoming events whose seq was already seen", () => {
    const merged = mergeEvents([event(1), event(2)], [event(2), event(3)]);
    expect(merged.map((e) => e.seq)).toEqual([1, 2, 3]);
  });

  it("keeps events without a seq (cannot dedupe them)", () => {
    const merged = mergeEvents([event(5)], [event(undefined, "unstamped")]);
    expect(merged).toHaveLength(2);
    expect(merged[1].message).toBe("unstamped");
  });

  it("trims from the head when over the limit", () => {
    const existing = [event(1), event(2), event(3)];
    const merged = mergeEvents(existing, [event(4)], 3);
    expect(merged.map((e) => e.seq)).toEqual([2, 3, 4]);
  });

  it("never mutates its inputs", () => {
    const existing = [event(1)];
    const incoming = [event(2)];
    mergeEvents(existing, incoming);
    expect(existing).toHaveLength(1);
    expect(incoming).toHaveLength(1);
  });

  it("handles empty inputs", () => {
    expect(mergeEvents([], [])).toEqual([]);
    expect(mergeEvents([], [event(1)])).toHaveLength(1);
    expect(mergeEvents([event(1)], [])).toHaveLength(1);
  });

  it("uses the default feed limit", () => {
    const existing = Array.from({ length: EVENT_FEED_LIMIT }, (_, i) => event(i + 1));
    const merged = mergeEvents(existing, [event(EVENT_FEED_LIMIT + 1)]);
    expect(merged).toHaveLength(EVENT_FEED_LIMIT);
    expect(merged[0].seq).toBe(2);
  });
});
