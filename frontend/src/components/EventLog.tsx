// Chronological event feed with severity filtering. Auto-follows the tail
// like a terminal; scrolling up pauses following, scrolling back to the
// bottom resumes it.

import { useEffect, useRef, useState } from "react";

import { formatSimTime } from "../lib/format";
import type { AlarmSeverity, EventDto } from "../types";

interface EventLogProps {
  events: readonly EventDto[];
}

type Filter = AlarmSeverity | "ALL";

const FILTERS: Filter[] = ["ALL", "INFO", "WARNING", "CRITICAL"];
const FOLLOW_THRESHOLD_PX = 48;

export function EventLog({ events }: EventLogProps) {
  const [filter, setFilter] = useState<Filter>("ALL");
  const [follow, setFollow] = useState(true);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const visible =
    filter === "ALL" ? events : events.filter((event) => event.severity === filter);

  useEffect(() => {
    const el = scrollRef.current;
    if (follow && el !== null) {
      el.scrollTop = el.scrollHeight;
    }
  }, [visible.length, follow, filter]);

  function handleScroll(): void {
    const el = scrollRef.current;
    if (el === null) return;
    const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < FOLLOW_THRESHOLD_PX;
    setFollow(atBottom);
  }

  return (
    <section className="panel event-panel">
      <div className="panel-header">
        <h2 className="panel-title">Event Log</h2>
        <div className="filter-chips" role="group" aria-label="Severity filter">
          {FILTERS.map((option) => (
            <button
              key={option}
              type="button"
              className={`chip ${filter === option ? "chip-active" : ""}`}
              onClick={() => setFilter(option)}
            >
              {option}
            </button>
          ))}
        </div>
      </div>

      <div className="event-scroll" ref={scrollRef} onScroll={handleScroll} role="log">
        {visible.length === 0 ? (
          <p className="empty-state">No events yet.</p>
        ) : (
          visible.map((event, index) => (
            <div
              key={event.seq ?? `${event.sim_time}-${index}`}
              className={`event-row event-${event.severity.toLowerCase()}`}
            >
              <span className="event-time">{formatSimTime(event.sim_time)}</span>
              <span className="event-sev-dot" />
              <span className="event-message">{event.message}</span>
            </div>
          ))
        )}
      </div>

      {!follow && (
        <button type="button" className="btn btn-small follow-btn" onClick={() => setFollow(true)}>
          ▼ Follow latest
        </button>
      )}
    </section>
  );
}
