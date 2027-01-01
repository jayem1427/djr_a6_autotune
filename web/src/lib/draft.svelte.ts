// Work in progress that should survive moving between screens.
import type { CompareResult, HeadToHeadResult, MachineSetup, Slave, TuneRequest } from './types';

class SetupDraft {
  draft = $state<MachineSetup | null>(null);
  saved = $state(''); // JSON of what the server has
  warnings = $state<string[]>([]);
  error = $state('');
  savedNote = $state('');
  importNotes = $state<string[]>([]);
  selected = $state(0);

  get dirty() { return !!this.draft && JSON.stringify(this.draft) !== this.saved; }

  load(setup: MachineSetup) {
    this.saved = JSON.stringify(setup);
    this.draft = JSON.parse(this.saved);
    if (this.selected >= setup.axes.length) this.selected = 0;
  }
}
export const setupDraft = new SetupDraft();

function storedAxes(): string[] {
  try { const v = JSON.parse(localStorage.getItem('a6.tuneAxes') ?? '[]'); return Array.isArray(v) ? v.filter((x) => typeof x === 'string') : []; }
  catch { return []; }
}

class TuneConfig {
  /** The axes ticked on the Tune screen. Remembered across visits, so a repeat run needs no choosing. */
  axes = $state<string[]>(storedAxes());
  rememberAxes() { try { localStorage.setItem('a6.tuneAxes', JSON.stringify(this.axes)); } catch { /* private mode */ } }
  mode = $state<TuneRequest['mode']>('sequential');
  /** Speed gain ceiling, Hz. Empty: the engine's 120 Hz. */
  ceiling = $state<number | null>(null);
  dryRun = $state(false);
  margin = $state<number | null>(null);
  repeats = $state<number | null>(null);
  msMax = $state<number | null>(null);
  noNotch = $state(false);
  noFf = $state(false);
  algorithm = $state('');
  /** Circle mode: match the two axes' lags (writes) instead of measuring only. */
  match = $state(false);

  request(): TuneRequest {
    // Circle (two axes interpolating): measures, and with `match` also brings
    // the two lags together (lowers gains on the leading axis only).
    if (this.mode === 'interpolation') {
      return { axes: [...this.axes], mode: this.mode, dry_run: !this.match, options: this.match ? { match: true } : {} };
    }
    const options: Record<string, any> = {};
    if (this.ceiling && this.ceiling > 0) options.speed_gain_max_hz = this.ceiling;
    if (this.margin) options.margin = this.margin;
    if (this.repeats) options.repeats = this.repeats;
    if (this.msMax) options.ms_max = this.msMax;
    if (this.noNotch) options.no_notch = true;
    if (this.noFf) options.no_ff = true;
    if (this.algorithm) options.algorithm = this.algorithm;
    return { axes: [...this.axes], mode: this.mode, dry_run: this.dryRun, options };
  }
}
export const tuneCfg = new TuneConfig();

/** Last bus scan, kept so the Connect screen still shows it after a visit elsewhere. */
export const scanCache = $state<{ iface: string; slaves: Slave[] | null }>({ iface: '', slaves: null });

export const AXIS_NAMES = ['X', 'Y', 'Z', 'A', 'B', 'C', 'U', 'V', 'W'];

export function blankAxis(name: string, slave: number) {
  return {
    name, slave, unit: 'mm' as const, counts_per_unit: 13107.2, direction: 1,
    travel_neg: 10, travel_pos: 10, max_vel: 100, max_accel: 2000, max_jerk: 50000,
    vertical: false, limit_inputs: [], ferr_trip: 0.5, stimulus: {},
  };
}

/** Which saved setup an interface uses; mirrors setup_family in service.py. */
export const setupFamily = (iface = '') => (!iface.startsWith('sim://') ? 'real' : iface.startsWith('sim://gantry') ? 'gantry' : /[?&]io=/.test(iface) ? 'io' : 'sim');

/** What the first-time path has got through, remembered across visits. */
class Progress {
  // Per saved setup: a setup saved in a simulator says nothing about the real machine.
  #done = $state<string[]>(this.#read());
  #read(): string[] {
    try {
      const v = localStorage.getItem('a6.setupSaved') ?? '';
      return v === '1' ? ['real'] : v ? v.split(',') : [];
    } catch { return []; }
  }
  setupSaved(iface?: string) { return this.#done.includes(setupFamily(iface)); }
  markSetupSaved(iface?: string) {
    if (this.setupSaved(iface)) return;
    this.#done = [...this.#done, setupFamily(iface)];
    try { localStorage.setItem('a6.setupSaved', this.#done.join(',')); } catch { /* private mode */ }
  }
}
export const progress = new Progress();

/** The Compare screen's choices and last result, kept across screens. */
class CompareState {
  axis = $state('');
  picked = $state<string[]>(['current']);
  repeats = $state(3);
  result = $state.raw<CompareResult | null>(null);
  /** 'sets': judge saved gain sets. 'engines': tune with each engine from the same start, then judge. */
  mode = $state<'sets' | 'engines'>('sets');
  engines = $state<string[]>(['ladder']);
  h2h = $state.raw<HeadToHeadResult | null>(null);
  /** Come from a finished tune: compare what it found with what was there before. */
  preset(axis: string, ids: string[]) { this.axis = axis; this.picked = ids; this.result = null; this.mode = 'sets'; }
}
export const compareState = new CompareState();
