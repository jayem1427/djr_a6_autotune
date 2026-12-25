// Jogging state shared by every screen that shows an axis row (Tune, Scope):
// the jog mode and speed picked per axis, messages per axis, and the one
// hold-to-move jog that can be in flight.
import { api, msg } from './api';

// 0 = hold to move. Few choices on purpose (issue #13).
export const JOG_STEPS = [0, 0.1, 1];
export const JOG_SPEEDS = [1, 5, 20]; // axis units per second
const DEFAULT_STEP = 0;
const DEFAULT_SPEED = 5;
const MAX_SHARE = 0.25; // of the axis maximum; the server enforces the same cap
const KEEP_MS = 150; // hold lease renewal; the server stops after 400 ms without one

class Jog {
  // Kept while the app is open, never saved.
  picked = $state<Record<string, { step?: number; speed?: number }>>({});
  errors = $state<Record<string, string>>({});
  warns = $state<Record<string, string>>({});
  pending = $state<Record<string, boolean>>({});
  holding = $state<{ axis: string; dir: number } | null>(null);
  #timer: ReturnType<typeof setInterval> | null = null;

  /** Speeds offered for an axis: the list, cut off at a quarter of its maximum. */
  speedsOf(maxVel?: number): number[] {
    if (!maxVel) return JOG_SPEEDS;
    const ok = JOG_SPEEDS.filter((v) => v <= maxVel * MAX_SHARE + 1e-9);
    return ok.length ? ok : [Number((maxVel * MAX_SHARE).toPrecision(2))];
  }
  stepOf(name: string): number { return this.picked[name]?.step ?? DEFAULT_STEP; }
  speedOf(name: string, maxVel?: number): number {
    const list = this.speedsOf(maxVel);
    const want = this.picked[name]?.speed ?? DEFAULT_SPEED;
    return list.includes(want) ? want : list.filter((v) => v <= want).pop() ?? list[0];
  }
  pick(name: string, what: { step?: number; speed?: number }) { this.picked = { ...this.picked, [name]: { ...this.picked[name], ...what } }; }

  /** Run one request for an axis, keeping its busy flag and error line. */
  async act(name: string, fn: () => Promise<unknown>): Promise<boolean> {
    this.pending = { ...this.pending, [name]: true };
    try {
      await fn();
      this.errors = { ...this.errors, [name]: '' };
      return true;
    } catch (e) {
      this.errors = { ...this.errors, [name]: msg(e) };
      return false;
    } finally {
      this.pending = { ...this.pending, [name]: false };
    }
  }

  arm(name: string) {
    return this.act(name, async () => {
      const r = await api.arm(name);
      this.warns = { ...this.warns, [name]: r?.warning ?? '' };
    });
  }
  disarm(name: string) { return this.act(name, () => api.disarm(name)); }
  step(name: string, dir: number, maxVel?: number) {
    const st = this.stepOf(name);
    if (st === 0) return; // hold mode moves on press, not on click
    return this.act(name, () => api.jog(name, dir * st, this.speedOf(name, maxVel)));
  }
  /** Zero for tuning = here, tuning window around it. The drive stays on. */
  setZero(name: string) { return this.act(name, () => api.recenter(name)); }
  setWindow(name: string, neg: number, pos: number) { return this.act(name, () => api.setWindow(name, neg, pos)); }

  // Hold-to-move: the axis moves while the button is pressed. Release, leaving
  // the button, losing focus, hiding the page or a missed renewal all stop it.
  async holdStart(name: string, dir: number, maxVel: number | undefined, e?: PointerEvent) {
    if (this.stepOf(name) !== 0 || this.holding) return;
    if (e) (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
    this.holding = { axis: name, dir };
    this.#timer = setInterval(() => { if (this.holding) api.jogKeep(this.holding.axis).catch(() => this.holdEnd()); }, KEEP_MS);
    try {
      await api.jogHold(name, dir, this.speedOf(name, maxVel));
      this.errors = { ...this.errors, [name]: '' };
      if (!this.holding) await api.jogRelease(name); // let go before the server answered
    } catch (err) {
      this.errors = { ...this.errors, [name]: msg(err) };
      this.holdEnd();
    }
  }
  holdEnd = () => {
    if (this.#timer) { clearInterval(this.#timer); this.#timer = null; }
    const h = this.holding;
    this.holding = null;
    if (h) api.jogRelease(h.axis).catch(() => {});
  };
}

export const jog = new Jog();

if (typeof window !== 'undefined') {
  window.addEventListener('blur', jog.holdEnd);
  document.addEventListener('visibilitychange', () => { if (document.hidden) jog.holdEnd(); });
  window.addEventListener('hashchange', jog.holdEnd);
}
