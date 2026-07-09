// Live SVG mimic of the cell: conveyor, photo-eyes, clamp station, parts,
// and the safety guard. All geometry comes from /api/meta so the drawing
// stays honest if the plant layout changes server-side.

import type { CellStateDto, MetaDto } from "../types";

interface ConveyorViewProps {
  state: CellStateDto;
  meta: MetaDto;
}

const VIEW_W = 960;
const VIEW_H = 252;
const PAD = 70;
const BELT_Y = 168;
const BELT_H = 16;
const PART_SIZE = 20;
const STRIPE_SPACING = 24;

const PHASE_CLASS: Record<string, string> = {
  IDLE: "phase-idle",
  CLAMPING: "phase-clamping",
  PROCESSING: "phase-processing",
  RELEASING: "phase-releasing",
};

function xOf(position: number, beltLength: number): number {
  return PAD + (position / beltLength) * (VIEW_W - 2 * PAD);
}

function shortSensorName(name: string): string {
  return name.split("_")[0];
}

export function ConveyorView({ state, meta }: ConveyorViewProps) {
  const beltLength = meta.belt_length;
  const beltStartX = PAD - 16;
  const beltEndX = VIEW_W - PAD + 16;
  const stationX = xOf(meta.sensors.PE2_STATION ?? beltLength / 2, beltLength);

  // Stripe scroll period: time for the belt to travel one stripe spacing.
  const pxPerSecond = (state.belt_speed / beltLength) * (VIEW_W - 2 * PAD);
  const stripePeriod = pxPerSecond > 0 ? STRIPE_SPACING / pxPerSecond : 1;

  const stripeCount = Math.ceil((beltEndX - beltStartX) / STRIPE_SPACING) + 2;
  const stripes = Array.from({ length: stripeCount }, (_, i) => beltStartX - STRIPE_SPACING + i * STRIPE_SPACING);

  return (
    <section className="panel conveyor-panel">
      <h2 className="panel-title">Cell Overview</h2>
      <svg
        className="conveyor-svg"
        viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
        role="img"
        aria-label="Conveyor cell live view"
      >
        <defs>
          <clipPath id="belt-clip">
            <rect x={beltStartX} y={BELT_Y} width={beltEndX - beltStartX} height={BELT_H} rx={4} />
          </clipPath>
        </defs>

        {/* Safety guard enclosure around the station */}
        <g className={state.guard_closed ? "guard guard-closed" : "guard guard-open"}>
          <rect x={stationX - 84} y={26} width={168} height={BELT_Y + 24 - 26} rx={6} />
          <text x={stationX - 76} y={BELT_Y + 40}>
            {state.guard_closed ? "GUARD CLOSED" : "GUARD OPEN"}
          </text>
        </g>

        {/* Belt body */}
        <rect
          className="belt-body"
          x={beltStartX}
          y={BELT_Y}
          width={beltEndX - beltStartX}
          height={BELT_H}
          rx={4}
        />
        <g clipPath="url(#belt-clip)">
          <g
            className="belt-stripes"
            style={{
              animationDuration: `${stripePeriod}s`,
              animationPlayState: state.motor_run ? "running" : "paused",
            }}
          >
            {stripes.map((x) => (
              <line key={x} x1={x} y1={BELT_Y} x2={x - 8} y2={BELT_Y + BELT_H} />
            ))}
          </g>
        </g>

        {/* Flow direction */}
        <g className="flow-labels">
          <text x={beltStartX - 4} y={BELT_Y + 46}>IN ▸</text>
          <text x={beltEndX + 4} y={BELT_Y + 46} textAnchor="end">▸ OUT</text>
        </g>

        {/* Photo-eye sensors */}
        {Object.entries(meta.sensors).map(([name, position]) => {
          const cx = xOf(position, beltLength);
          const winLeft = xOf(Math.max(0, position - meta.sensor_window), beltLength);
          const winRight = xOf(Math.min(beltLength, position + meta.sensor_window), beltLength);
          const lit = state.sensors[name] === true;
          return (
            <g key={name} className={`sensor ${lit ? "lit" : ""}`}>
              <rect
                className="sensor-window"
                x={winLeft}
                y={BELT_Y - PART_SIZE - 4}
                width={winRight - winLeft}
                height={PART_SIZE + 4 + BELT_H}
              />
              <line className="sensor-post" x1={cx} y1={BELT_Y - PART_SIZE - 26} x2={cx} y2={BELT_Y - PART_SIZE - 6} />
              <circle className="sensor-lamp" cx={cx} cy={BELT_Y - PART_SIZE - 30} r={5} />
              <text className="sensor-label" x={cx} y={BELT_Y + BELT_H + 18} textAnchor="middle">
                {shortSensorName(name)}
              </text>
            </g>
          );
        })}

        {/* Process station: frame + clamp arms above the PE2 position */}
        <g className="station">
          <rect className="station-column" x={stationX - 46} y={44} width={10} height={BELT_Y - 44} />
          <rect className="station-column" x={stationX + 36} y={44} width={10} height={BELT_Y - 44} />
          <rect className="station-beam" x={stationX - 46} y={38} width={92} height={10} rx={3} />
          <rect
            className={`clamp-arm ${state.clamp_closed ? "closed" : ""}`}
            x={stationX - 44}
            y={BELT_Y - 44}
            width={26}
            height={12}
            rx={2}
            style={{ transform: state.clamp_closed ? "translateX(16px)" : "translateX(0)" }}
          />
          <rect
            className={`clamp-arm ${state.clamp_closed ? "closed" : ""}`}
            x={stationX + 18}
            y={BELT_Y - 44}
            width={26}
            height={12}
            rx={2}
            style={{ transform: state.clamp_closed ? "translateX(-16px)" : "translateX(0)" }}
          />
          <text
            className={`station-phase ${PHASE_CLASS[state.station.phase] ?? "phase-idle"}`}
            x={stationX}
            y={22}
            textAnchor="middle"
          >
            {state.station.phase}
            {state.station.phase !== "IDLE" ? ` ${state.station.timer.toFixed(1)}s` : ""}
          </text>
        </g>

        {/* Parts riding the belt */}
        {state.parts.map((part) => {
          const cx = xOf(part.position, beltLength);
          const cls = part.jammed ? "part jammed" : part.processed ? "part processed" : "part";
          return (
            <g key={part.id} className={cls}>
              <rect
                x={cx - PART_SIZE / 2}
                y={BELT_Y - PART_SIZE}
                width={PART_SIZE}
                height={PART_SIZE}
                rx={3}
              />
              <text x={cx} y={BELT_Y - PART_SIZE / 2 + 4} textAnchor="middle">
                {part.id}
              </text>
            </g>
          );
        })}
      </svg>

      <div className="conveyor-footer">
        <span>
          Belt <strong>{state.motor_run ? "RUNNING" : "STOPPED"}</strong> @{" "}
          {state.belt_speed.toFixed(1)} u/s
        </span>
        <span>
          Clamp <strong>{state.clamp_closed ? "CLOSED" : "OPEN"}</strong>
        </span>
        <span>
          Parts on belt <strong>{state.parts.length}</strong>
        </span>
      </div>
    </section>
  );
}
