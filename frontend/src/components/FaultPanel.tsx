// Fault injection bench for training/testing. A chip per injectable fault:
// inject latches the condition in the plant, clear removes it. The dot shows
// whether the fault is currently DETECTED by the PLC (state.faults), which
// can lag the injection by a scan or persist until reset.

import { humanizeCode } from "../lib/format";
import type { CellStateDto, CommandType, MetaDto } from "../types";

interface FaultPanelProps {
  state: CellStateDto;
  meta: MetaDto;
  onCommand: (type: CommandType, payload?: Record<string, unknown>) => void;
}

export function FaultPanel({ state, meta, onCommand }: FaultPanelProps) {
  const injected = new Set(state.injected_faults);
  const detected = new Set(state.faults);

  return (
    <section className="panel fault-panel">
      <h2 className="panel-title">Fault Injection</h2>
      <p className="panel-hint">
        Simulate field failures to exercise interlocks and alarm handling.
      </p>
      <ul className="fault-list">
        {meta.injectable_faults.map((code) => {
          const isInjected = injected.has(code);
          const isDetected = detected.has(code);
          return (
            <li key={code} className="fault-row">
              <span
                className={`fault-dot ${isDetected ? "active" : ""}`}
                title={isDetected ? "Fault detected by PLC" : "Not active"}
              />
              <span className="fault-name">{humanizeCode(code)}</span>
              <code className="fault-code">{code}</code>
              <button
                type="button"
                className={`btn btn-small ${isInjected ? "btn-clear" : "btn-inject"}`}
                onClick={() =>
                  onCommand(isInjected ? "CLEAR_FAULT" : "INJECT_FAULT", { code })
                }
              >
                {isInjected ? "CLEAR" : "INJECT"}
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
