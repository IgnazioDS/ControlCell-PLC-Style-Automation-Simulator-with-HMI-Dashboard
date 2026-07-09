// Live ladder diagram. Wire segments show cumulative power flow: a segment
// is hot only if every contact to its left conducts, so a blocked interlock
// is visible at a glance. Coil state comes from the PLC's own tag snapshot.

import type { ReactNode } from "react";

import {
  branchEnergized,
  coilEnergized,
  contactConducts,
  type TagMap,
} from "../lib/ladder";
import type { LadderContactDto, LadderRungDto } from "../types";

interface LadderViewProps {
  rungs: readonly LadderRungDto[];
  tags: TagMap;
}

const VIEW_W = 640;
const RAIL_L = 12;
const RAIL_R = 628;
const JOIN_X = 500;
const COIL_X = 566;
const CONTACT_AREA_START = 44;
const CONTACT_AREA_END = 484;
const BRANCH_TOP = 30;
const BRANCH_SPACING = 46;

function branchY(index: number): number {
  return BRANCH_TOP + index * BRANCH_SPACING;
}

interface BranchRowProps {
  branch: readonly LadderContactDto[];
  y: number;
  tags: TagMap;
}

function BranchRow({ branch, y, tags }: BranchRowProps) {
  const step = (CONTACT_AREA_END - CONTACT_AREA_START) / Math.max(1, branch.length);
  const hot = branchEnergized(tags, branch);

  const segments: ReactNode[] = [];
  let cursor = RAIL_L;
  let powered = true;

  branch.forEach((contact, i) => {
    const cx = CONTACT_AREA_START + step * (i + 0.5);
    const conducts = contactConducts(tags, contact);
    segments.push(
      <line
        key={`wire-${i}`}
        className={`lwire ${powered ? "hot" : ""}`}
        x1={cursor}
        y1={y}
        x2={cx - 10}
        y2={y}
      />,
      <g key={`contact-${i}`} className={`lcontact ${conducts ? "conducting" : ""}`}>
        <line x1={cx - 7} y1={y - 11} x2={cx - 7} y2={y + 11} />
        <line x1={cx + 7} y1={y - 11} x2={cx + 7} y2={y + 11} />
        {contact.negated && <line x1={cx - 11} y1={y + 11} x2={cx + 11} y2={y - 11} />}
        <text x={cx} y={y - 17} textAnchor="middle">
          {contact.tag}
        </text>
      </g>,
    );
    powered = powered && conducts;
    cursor = cx + 10;
  });

  segments.push(
    <line
      key="wire-end"
      className={`lwire ${hot ? "hot" : ""}`}
      x1={cursor}
      y1={y}
      x2={JOIN_X}
      y2={y}
    />,
  );
  return <>{segments}</>;
}

function RungDiagram({ rung, tags }: { rung: LadderRungDto; tags: TagMap }) {
  const height = BRANCH_TOP + (rung.branches.length - 1) * BRANCH_SPACING + 34;
  const coilY = branchY(0);
  const rungHot = rung.branches.some((branch) => branchEnergized(tags, branch));
  const coilOn = coilEnergized(tags, rung);
  const lastY = branchY(rung.branches.length - 1);

  return (
    <svg className="ladder-svg" viewBox={`0 0 ${VIEW_W} ${height}`} role="img" aria-label={`Rung ${rung.number}`}>
      {/* Power rails */}
      <line className="lrail" x1={RAIL_L} y1={12} x2={RAIL_L} y2={height - 8} />
      <line className="lrail" x1={RAIL_R} y1={12} x2={RAIL_R} y2={height - 8} />

      {/* OR-branch join verticals */}
      {rung.branches.length > 1 && (
        <line
          className={`lwire ${rungHot ? "hot" : ""}`}
          x1={JOIN_X}
          y1={coilY}
          x2={JOIN_X}
          y2={lastY}
        />
      )}

      {rung.branches.map((branch, i) => (
        <BranchRow key={i} branch={branch} y={branchY(i)} tags={tags} />
      ))}

      {/* Coil on the first branch row */}
      <line
        className={`lwire ${rungHot ? "hot" : ""}`}
        x1={JOIN_X}
        y1={coilY}
        x2={COIL_X - 13}
        y2={coilY}
      />
      <g className={`lcoil ${coilOn ? "energized" : ""}`}>
        <circle cx={COIL_X} cy={coilY} r={12} />
        <text x={COIL_X} y={coilY - 19} textAnchor="middle">
          {rung.coil}
        </text>
      </g>
      <line
        className={`lwire ${coilOn ? "hot" : ""}`}
        x1={COIL_X + 13}
        y1={coilY}
        x2={RAIL_R}
        y2={coilY}
      />
    </svg>
  );
}

export function LadderView({ rungs, tags }: LadderViewProps) {
  return (
    <section className="panel ladder-panel">
      <h2 className="panel-title">Ladder Logic — Live</h2>
      <div className="ladder-scroll">
        {rungs.map((rung) => (
          <article key={rung.number} className="rung">
            <header className="rung-header">
              <span className="rung-number">R{rung.number}</span>
              <span className="rung-comment">{rung.comment}</span>
            </header>
            <RungDiagram rung={rung} tags={tags} />
          </article>
        ))}
      </div>
    </section>
  );
}
