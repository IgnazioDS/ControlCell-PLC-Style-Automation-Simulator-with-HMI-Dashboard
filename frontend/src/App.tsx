// HMI shell: wires the live cell link and static plant data into the panels
// and funnels every operator action through one command dispatcher with
// user-visible error reporting.

import { useCallback, useEffect, useRef, useState } from "react";

import { sendCommand } from "./api/client";
import { AlarmPanel } from "./components/AlarmPanel";
import { ControlPanel } from "./components/ControlPanel";
import { ConveyorView } from "./components/ConveyorView";
import { EventLog } from "./components/EventLog";
import { FaultPanel } from "./components/FaultPanel";
import { KpiPanel } from "./components/KpiPanel";
import { LadderView } from "./components/LadderView";
import { StatusBar } from "./components/StatusBar";
import { useCellLink } from "./hooks/useCellLink";
import { useStaticData } from "./hooks/useStaticData";
import type { CommandType } from "./types";

const NOTICE_TIMEOUT_MS = 6000;

export default function App() {
  const { state, events, connected } = useCellLink();
  const { meta, ladder } = useStaticData();
  const [notice, setNotice] = useState<string | null>(null);
  const noticeTimer = useRef<number | undefined>(undefined);

  const runCommand = useCallback(
    (type: CommandType, payload?: Record<string, unknown>) => {
      void (async () => {
        try {
          await sendCommand(type, payload);
        } catch (error) {
          const message =
            error instanceof Error ? error.message : `Command ${type} failed`;
          setNotice(message);
          if (noticeTimer.current !== undefined) {
            window.clearTimeout(noticeTimer.current);
          }
          noticeTimer.current = window.setTimeout(() => setNotice(null), NOTICE_TIMEOUT_MS);
        }
      })();
    },
    [],
  );

  useEffect(
    () => () => {
      if (noticeTimer.current !== undefined) window.clearTimeout(noticeTimer.current);
    },
    [],
  );

  if (state === null || meta === null) {
    return (
      <div className="splash">
        <div className="splash-spinner" />
        <h1>ControlCell HMI</h1>
        <p>Waiting for the simulator…</p>
        <p className="splash-hint">
          Start the backend with <code>uvicorn app.main:app --port 8000</code>
        </p>
      </div>
    );
  }

  return (
    <div className="app">
      <StatusBar state={state} connected={connected} />
      <main className="layout">
        <KpiPanel state={state} />

        <div className="row row-plant">
          <ConveyorView state={state} meta={meta} />
          <ControlPanel state={state} meta={meta} onCommand={runCommand} />
        </div>

        <div className="row row-alarms">
          <AlarmPanel alarms={state.alarms} onCommand={runCommand} />
          <FaultPanel state={state} meta={meta} onCommand={runCommand} />
        </div>

        <div className="row row-diag">
          {ladder !== null ? (
            <LadderView rungs={ladder} tags={state.tags} />
          ) : (
            <section className="panel">
              <h2 className="panel-title">Ladder Logic</h2>
              <p className="empty-state">Loading program…</p>
            </section>
          )}
          <EventLog events={events} />
        </div>
      </main>

      {notice !== null && (
        <div className="toast" role="alert">
          {notice}
        </div>
      )}
    </div>
  );
}
