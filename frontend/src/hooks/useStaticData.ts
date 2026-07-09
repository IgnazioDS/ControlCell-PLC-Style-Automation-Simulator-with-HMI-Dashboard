// One-shot plant metadata (geometry, speed limits, injectable faults) and the
// ladder program. Both are static per backend process, but the fetch retries
// until it succeeds so the HMI can be opened before the simulator.

import { useEffect, useState } from "react";

import { fetchLadder, fetchMeta } from "../api/client";
import type { LadderRungDto, MetaDto } from "../types";

const RETRY_MS = 3000;

export interface StaticData {
  meta: MetaDto | null;
  ladder: LadderRungDto[] | null;
}

export function useStaticData(): StaticData {
  const [meta, setMeta] = useState<MetaDto | null>(null);
  const [ladder, setLadder] = useState<LadderRungDto[] | null>(null);

  useEffect(() => {
    let disposed = false;
    let timer: number | undefined;

    async function load(): Promise<void> {
      let complete = true;
      try {
        const fetched = await fetchMeta();
        if (!disposed) setMeta((current) => current ?? fetched);
      } catch {
        complete = false;
      }
      try {
        const fetched = await fetchLadder();
        if (!disposed) setLadder((current) => current ?? fetched);
      } catch {
        complete = false;
      }
      if (!disposed && !complete) {
        timer = window.setTimeout(() => void load(), RETRY_MS);
      }
    }

    void load();
    return () => {
      disposed = true;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, []);

  return { meta, ladder };
}
