// Operator pushbutton station. Buttons are enabled per mode the way a real
// panel would be lamped, but the engine remains the authority — it ignores
// commands that are invalid for the current state.

import { useEffect, useState } from "react";

import type { CellStateDto, CommandType, MetaDto } from "../types";

interface ControlPanelProps {
  state: CellStateDto;
  meta: MetaDto;
  onCommand: (type: CommandType, payload?: Record<string, unknown>) => void;
}

const SPEED_STEP = 0.5;

export function ControlPanel({ state, meta, onCommand }: ControlPanelProps) {
  // Local slider value while dragging; the setpoint is committed on release.
  const [speedDraft, setSpeedDraft] = useState<number | null>(null);
  const speedShown = speedDraft ?? state.belt_speed;

  // If the setpoint changes from elsewhere, drop a stale draft.
  useEffect(() => {
    setSpeedDraft(null);
  }, [state.belt_speed]);

  const canStart = state.mode === "STOPPED";
  const canStop = state.mode === "RUNNING" || state.mode === "STARTING";
  const canReset = state.mode === "FAULTED" || state.mode === "ESTOP";

  function commitSpeed(): void {
    if (speedDraft !== null && speedDraft !== state.belt_speed) {
      onCommand("SET_SPEED", { speed: speedDraft });
    }
  }

  return (
    <section className="panel control-panel">
      <h2 className="panel-title">Operator Controls</h2>

      <div className="control-buttons">
        <button
          type="button"
          className="btn btn-start"
          disabled={!canStart}
          onClick={() => onCommand("START")}
        >
          START
        </button>
        <button
          type="button"
          className="btn btn-stop"
          disabled={!canStop}
          onClick={() => onCommand("STOP")}
        >
          STOP
        </button>
        <button
          type="button"
          className="btn btn-reset"
          disabled={!canReset}
          onClick={() => onCommand("RESET")}
        >
          RESET
        </button>
      </div>

      <div className="estop-row">
        <button
          type="button"
          className={`estop ${state.estop_pressed ? "estop-latched" : ""}`}
          onClick={() => onCommand(state.estop_pressed ? "ESTOP_RELEASE" : "ESTOP_PRESS")}
          aria-pressed={state.estop_pressed}
        >
          <span className="estop-face">{state.estop_pressed ? "RELEASE" : "E-STOP"}</span>
        </button>

        <div className="guard-control">
          <span className="control-label">Safety Guard</span>
          <button
            type="button"
            className={`btn btn-guard ${state.guard_closed ? "" : "btn-guard-open"}`}
            onClick={() => onCommand(state.guard_closed ? "GUARD_OPEN" : "GUARD_CLOSE")}
          >
            {state.guard_closed ? "OPEN GUARD" : "CLOSE GUARD"}
          </button>
          <span className={`guard-state ${state.guard_closed ? "ok" : "warn"}`}>
            {state.guard_closed ? "CLOSED" : "OPEN"}
          </span>
        </div>
      </div>

      <div className="speed-control">
        <div className="speed-header">
          <span className="control-label">Belt Speed Setpoint</span>
          <span className="speed-value">{speedShown.toFixed(1)} u/s</span>
        </div>
        <input
          type="range"
          min={meta.speed_limits.min}
          max={meta.speed_limits.max}
          step={SPEED_STEP}
          value={speedShown}
          onChange={(event) => setSpeedDraft(Number(event.target.value))}
          onPointerUp={commitSpeed}
          onKeyUp={commitSpeed}
          onBlur={commitSpeed}
          aria-label="Belt speed setpoint"
        />
        <div className="speed-limits">
          <span>{meta.speed_limits.min.toFixed(0)}</span>
          <span>{meta.speed_limits.max.toFixed(0)}</span>
        </div>
      </div>
    </section>
  );
}
