// Jogging state shared by every screen that shows an axis row (Tune, Scope):
// the jog mode and speed picked per axis, messages per axis, and the one
// hold-to-move jog that can be in flight.
import { api, msg } from './api';

// 0 = hold to move. Few choices on purpose (issue #13).
export const JOG_STEPS = [0, 0.1, 1];
// Two speeds, like a pendant: Slow to creep up on something, Fast to cross the table.
export const JOG_SPEEDS = { slow: 2, fast: 20 }; // axis units per second
export type JogSpeed = keyof typeof JOG_SPEEDS;
const DEFAULT_STEP = 0;
const DEFAULT_SPEED: JogSpeed = 'slow';
const MAX_SHARE = 0.25; // of the axis maximum; the server enforces the same cap
const KEEP_MS = 150; // hold lease renewal; the server stops after 400 ms without one

class Jog {
  // Kept while the app is open, never saved.
  picked = $state<Record<string, { step?: number; speed?: JogSpeed }>>({});
  errors = $state<Record<string, string>>({});
  warns = $state<Record<string, string>>({});
  pending = $state<Record<string, boolean>>({});
  holding = $state<{ axis: string; dir: number } | null>(null);
  #timer: ReturnType<typeof setInterval> | null = null;
  #hold = 0; // number of the hold in flight, 0 = none. An answer to an older one must not touch it.
  #holds = 0;
  #pointer: number | null = null; // pointer that holds the key down, null = an arrow key does

  /** Slow and Fast in axis units per second, both held under a quarter of the axis maximum. */
  speedsOf(maxVel?: number): Record<JogSpeed, number> {
    const cap = maxVel ? maxVel * MAX_SHARE : Infinity;
    const r = (v: number) => Number(v.toPrecision(2));
    const fast = Math.min(JOG_SPEEDS.fast, r(cap));
    return { slow: Math.min(JOG_SPEEDS.slow, r(fast / 4)), fast };
  }
  stepOf(name: string): number { return this.picked[name]?.step ?? DEFAULT_STEP; }
  speedKeyOf(name: string): JogSpeed { return this.picked[name]?.speed ?? DEFAULT_SPEED; }
  speedOf(name: string, maxVel?: number): number { return this.speedsOf(maxVel)[this.speedKeyOf(name)]; }
  pick(name: string, what: { step?: number; speed?: JogSpeed }) { this.picked = { ...this.picked, [name]: { ...this.picked[name], ...what } }; }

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
  // Where the release shows up must not matter: the key may be gone by then (a
  // stop took it away) or another axis may be open, so the window listens for it.
  async holdStart(name: string, dir: number, maxVel: number | undefined, e?: PointerEvent) {
    if (this.stepOf(name) !== 0 || this.holding) return;
    if (e) (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
    const id = (this.#hold = ++this.#holds);
    const mine = () => this.#hold === id;
    this.#pointer = e ? e.pointerId : null;
    this.holding = { axis: name, dir };
    let started = false; // the server has taken the press: from here on it knows this jog
    this.#timer = setInterval(async () => {
      const asked = started;
      try {
        const r = await api.jogKeep(name);
        // The jog is over (a stop, a limit, the end of the range): this hold is too.
        if (asked && r?.ok === false && mine()) this.holdEnd();
      } catch { if (mine()) this.holdEnd(); }
    }, KEEP_MS);
    try {
      await api.jogHold(name, dir, this.speedOf(name, maxVel));
      started = true;
      this.errors = { ...this.errors, [name]: '' };
      if (!mine()) await api.jogRelease(name); // let go before the server answered
    } catch (err) {
      this.errors = { ...this.errors, [name]: msg(err) };
      if (mine()) this.holdEnd();
    }
  }
  holdEnd = () => {
    if (this.#timer) { clearInterval(this.#timer); this.#timer = null; }
    const h = this.holding;
    this.#hold = 0;
    this.#pointer = null;
    this.holding = null;
    if (h) api.jogRelease(h.axis).catch(() => {});
  };
  /** The axis open in the panel is now `name`: a jog of any other one ends. */
  holdEndUnless(name: string) { if (this.holding && this.holding.axis !== name) this.holdEnd(); }
  /** A pointer came up somewhere on the page. */
  pointerUp = (e: PointerEvent) => { if (this.holding && this.#pointer !== null && e.pointerId === this.#pointer) this.holdEnd(); };
  /** A menu takes the key-up of a held arrow key with it. (On a touch screen a long press on the jog key asks for one too: that goes on.) */
  menu = () => { if (this.holding && this.#pointer === null) this.holdEnd(); };
  /** Any key let go ends a jog that a key holds, whatever axis is open by then:
   *  an arrow of the number block comes up under another name once Num Lock or
   *  Shift changed. Cmd pressed does too: with it down macOS reports no key-up. */
  keyUp = (e: KeyboardEvent) => { if (this.holding && (e.type === 'keyup' ? this.#pointer === null : e.key === 'Meta')) this.holdEnd(); };
}

export const jog = new Jog();

if (typeof window !== 'undefined') {
  window.addEventListener('blur', jog.holdEnd);
  document.addEventListener('visibilitychange', () => { if (document.hidden) jog.holdEnd(); });
  window.addEventListener('hashchange', jog.holdEnd);
  window.addEventListener('contextmenu', jog.menu, true);
  window.addEventListener('keyup', jog.keyUp, true);
  window.addEventListener('keydown', jog.keyUp, true);
  window.addEventListener('pointerup', jog.pointerUp, true);
  window.addEventListener('pointercancel', jog.pointerUp, true);
}
