// Display formatting for the HMI. Values arrive as raw seconds/counts from
// the simulator; everything user-facing goes through here.

/** Seconds → "h:mm:ss" (or "m:ss" under an hour). */
export function formatDuration(totalSeconds: number): string {
  const clamped = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(clamped / 3600);
  const minutes = Math.floor((clamped % 3600) / 60);
  const seconds = clamped % 60;
  const mm = String(minutes).padStart(2, "0");
  const ss = String(seconds).padStart(2, "0");
  return hours > 0 ? `${hours}:${mm}:${ss}` : `${minutes}:${ss}`;
}

/** Sim-time seconds → "0:04:12.3" style clock for the event feed. */
export function formatSimTime(simSeconds: number): string {
  const whole = Math.max(0, simSeconds);
  const tenths = Math.floor((whole % 1) * 10);
  return `${formatDuration(whole)}.${tenths}`;
}

/** Parts/hour from a count over elapsed seconds; null when not meaningful. */
export function throughputPerHour(count: number, elapsedSeconds: number): number | null {
  if (elapsedSeconds < 30) return null; // too little runtime to be meaningful
  return (count / elapsedSeconds) * 3600;
}

/** Scrap percentage of finished parts; null before anything finished. */
export function scrapPercent(good: number, scrap: number): number | null {
  const finished = good + scrap;
  if (finished === 0) return null;
  return (scrap / finished) * 100;
}

/** "MOTOR_OVERLOAD" → "Motor Overload" for chip labels. */
export function humanizeCode(code: string): string {
  return code
    .toLowerCase()
    .split("_")
    .map((word) => (word.length > 0 ? word[0].toUpperCase() + word.slice(1) : word))
    .join(" ");
}
