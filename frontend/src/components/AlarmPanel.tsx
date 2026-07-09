// ISA-18.2 style alarm summary: unacknowledged first, severity color-coded,
// per-alarm acknowledge plus ACK ALL. Cleared-but-unacked alarms stay listed
// until acknowledged, exactly as the backend's alarm lifecycle dictates.

import { formatSimTime } from "../lib/format";
import type { AlarmDto, CommandType } from "../types";

interface AlarmPanelProps {
  alarms: readonly AlarmDto[];
  onCommand: (type: CommandType, payload?: Record<string, unknown>) => void;
}

const STATE_ORDER: Record<string, number> = {
  ACTIVE_UNACKED: 0,
  ACTIVE_ACKED: 1,
  CLEARED_UNACKED: 2,
};

const STATE_LABEL: Record<string, string> = {
  ACTIVE_UNACKED: "ACTIVE / UNACK",
  ACTIVE_ACKED: "ACTIVE / ACKED",
  CLEARED_UNACKED: "CLEARED / UNACK",
};

function sortAlarms(alarms: readonly AlarmDto[]): AlarmDto[] {
  return [...alarms].sort((a, b) => {
    const orderDiff = (STATE_ORDER[a.state] ?? 9) - (STATE_ORDER[b.state] ?? 9);
    return orderDiff !== 0 ? orderDiff : b.raised_at - a.raised_at;
  });
}

export function AlarmPanel({ alarms, onCommand }: AlarmPanelProps) {
  const sorted = sortAlarms(alarms);
  const unackedCount = alarms.filter((a) => a.state !== "ACTIVE_ACKED").length;

  return (
    <section className="panel alarm-panel">
      <div className="panel-header">
        <h2 className="panel-title">
          Alarms
          {alarms.length > 0 && <span className="alarm-count">{alarms.length}</span>}
        </h2>
        <button
          type="button"
          className="btn btn-small btn-ack"
          disabled={unackedCount === 0}
          onClick={() => onCommand("ACK_ALARM")}
        >
          ACK ALL
        </button>
      </div>

      {sorted.length === 0 ? (
        <p className="empty-state">No alarms — cell healthy.</p>
      ) : (
        <table className="alarm-table">
          <thead>
            <tr>
              <th>Sev</th>
              <th>Code</th>
              <th>Message</th>
              <th>Raised</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {sorted.map((alarm) => {
              const unacked = alarm.state !== "ACTIVE_ACKED";
              const blink = alarm.state === "ACTIVE_UNACKED" && alarm.severity === "CRITICAL";
              return (
                <tr key={alarm.id} className={blink ? "alarm-blink" : ""}>
                  <td>
                    <span className={`sev-badge sev-${alarm.severity.toLowerCase()}`}>
                      {alarm.severity}
                    </span>
                  </td>
                  <td className="alarm-code">{alarm.code}</td>
                  <td className="alarm-message">{alarm.message}</td>
                  <td className="alarm-time">{formatSimTime(alarm.raised_at)}</td>
                  <td className="alarm-state">{STATE_LABEL[alarm.state] ?? alarm.state}</td>
                  <td>
                    {unacked && (
                      <button
                        type="button"
                        className="btn btn-small btn-ack"
                        onClick={() => onCommand("ACK_ALARM", { alarm_id: alarm.id })}
                      >
                        ACK
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
