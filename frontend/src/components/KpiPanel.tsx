// Production KPIs derived from the cell counters. Rates are computed from
// accumulated RUNNING time, not wall time, so pauses don't dilute them.

import { formatDuration, scrapPercent, throughputPerHour } from "../lib/format";
import type { CellStateDto } from "../types";

interface KpiPanelProps {
  state: CellStateDto;
}

interface Tile {
  label: string;
  value: string;
  tone?: "good" | "bad";
}

function buildTiles(state: CellStateDto): Tile[] {
  const { counters } = state;
  const rate = throughputPerHour(counters.parts_out, state.running_time);
  const scrap = scrapPercent(counters.parts_good, counters.parts_scrap);
  return [
    { label: "Parts In", value: String(counters.parts_in) },
    { label: "Parts Out", value: String(counters.parts_out) },
    { label: "Good", value: String(counters.parts_good), tone: "good" },
    {
      label: "Scrap",
      value: String(counters.parts_scrap),
      tone: counters.parts_scrap > 0 ? "bad" : undefined,
    },
    { label: "Run Time", value: formatDuration(state.running_time) },
    { label: "Rate", value: rate === null ? "—" : `${rate.toFixed(0)}/h` },
    {
      label: "Scrap Rate",
      value: scrap === null ? "—" : `${scrap.toFixed(1)}%`,
      tone: scrap !== null && scrap > 5 ? "bad" : undefined,
    },
  ];
}

export function KpiPanel({ state }: KpiPanelProps) {
  return (
    <section className="kpi-strip" aria-label="Production counters">
      {buildTiles(state).map((tile) => (
        <div key={tile.label} className={`kpi-tile ${tile.tone ?? ""}`}>
          <span className="kpi-value">{tile.value}</span>
          <span className="kpi-label">{tile.label}</span>
        </div>
      ))}
    </section>
  );
}
