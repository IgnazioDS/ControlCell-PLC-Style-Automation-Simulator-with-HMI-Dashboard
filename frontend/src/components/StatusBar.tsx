// Top strip: identity, machine mode, stack light, horn, link health, scan
// diagnostics. Mirrors the andon a real cell would show above the enclosure.

import type { CellStateDto } from "../types";
import { formatDuration } from "../lib/format";

interface StatusBarProps {
  state: CellStateDto;
  connected: boolean;
}

const MODE_CLASS: Record<string, string> = {
  STOPPED: "mode-stopped",
  STARTING: "mode-starting",
  RUNNING: "mode-running",
  STOPPING: "mode-starting",
  FAULTED: "mode-faulted",
  ESTOP: "mode-estop",
  RESETTING: "mode-starting",
};

export function StatusBar({ state, connected }: StatusBarProps) {
  return (
    <header className="statusbar">
      <div className="statusbar-brand">
        <span className="statusbar-title">ControlCell</span>
        <span className="statusbar-subtitle">PLC Automation Cell — Line 1</span>
      </div>

      <div className={`mode-badge ${MODE_CLASS[state.mode] ?? "mode-stopped"}`}>
        {state.mode}
      </div>

      <div className="stacklight" title={`Beacon: ${state.beacon}`}>
        <span className={`lamp lamp-red ${state.beacon === "RED" ? "lit" : ""}`} />
        <span className={`lamp lamp-amber ${state.beacon === "AMBER" ? "lit" : ""}`} />
        <span className={`lamp lamp-green ${state.beacon === "GREEN" ? "lit" : ""}`} />
      </div>

      {state.horn && <div className="horn-badge">HORN</div>}

      <div className="statusbar-spacer" />

      <dl className="statusbar-metrics">
        <div>
          <dt>Sim time</dt>
          <dd>{formatDuration(state.sim_time)}</dd>
        </div>
        <div>
          <dt>Scan</dt>
          <dd>{state.scan_time_ms.toFixed(1)} ms</dd>
        </div>
        <div>
          <dt>Cycles</dt>
          <dd>{state.scan_count.toLocaleString()}</dd>
        </div>
      </dl>

      <div className={`link-pill ${connected ? "link-up" : "link-down"}`}>
        <span className="link-dot" />
        {connected ? "ONLINE" : "OFFLINE"}
      </div>
    </header>
  );
}
