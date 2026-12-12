// Marks on the steps of a finished run, and the re-tune they lead to.
import type { FeedbackLimits, Measurement } from './types';

/** Every measurement with its step number. The server sends it; a live demo run counts in order.
 *  A step the server sent as null has no capture file: it keeps no number and shifts nothing. */
export function withSteps<T extends Measurement>(list: T[]): T[] {
  const last: Record<string, number> = {};
  return list.map((m) => {
    if (m.step === null) return m;
    const n = typeof m.step === 'number' ? m.step : (last[m.axis] ?? 0) + 1;
    last[m.axis] = n;
    return m.step === n ? m : { ...m, step: n };
  });
}

/** A re-tune chosen on a finished run, waiting for the Tune screen. Nothing starts from here. */
class Retune {
  pending = $state.raw<{ runId: string; axis: string; limits: FeedbackLimits } | null>(null);
}
export const retune = new Retune();
