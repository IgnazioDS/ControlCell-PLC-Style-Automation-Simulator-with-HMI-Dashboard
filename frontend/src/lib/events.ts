// Pure helpers for the event feed. The backend stamps every event with a
// monotonic `seq`, so merging the REST bootstrap with the live WebSocket
// stream is a dedupe on sequence number, never on message content.

import type { EventDto } from "../types";

export const EVENT_FEED_LIMIT = 300;

function highestSeq(events: readonly EventDto[]): number {
  return events.reduce(
    (max, event) => (event.seq !== undefined && event.seq > max ? event.seq : max),
    -1,
  );
}

/**
 * Append `incoming` to `existing`, dropping events already seen (seq <= max
 * known seq) and trimming the head so the feed stays bounded. Returns a new
 * array; inputs are never mutated.
 */
export function mergeEvents(
  existing: readonly EventDto[],
  incoming: readonly EventDto[],
  limit: number = EVENT_FEED_LIMIT,
): EventDto[] {
  const lastSeq = highestSeq(existing);
  const fresh = incoming.filter((event) => event.seq === undefined || event.seq > lastSeq);
  const merged = [...existing, ...fresh];
  return merged.length > limit ? merged.slice(merged.length - limit) : merged;
}
