import type { DriveAlarm, Metrics, Unit } from './types';

/** Fixed decimals with a real minus sign, for tabular readouts. */
export function num(v: number | null | undefined, digits = 3, sign = false): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '--';
  const s = Math.abs(v).toFixed(digits);
  const zero = Number(s) === 0;
  const neg = v < 0 && !zero;
  return (neg ? '−' : sign ? (zero ? ' ' : '+') : '') + s;
}

/** Up to `digits` decimals, trailing zeros removed. */
export function trim(v: number | null | undefined, digits = 3): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '--';
  return String(Number(v.toFixed(digits))).replace('-', '−');
}

export const posDigits = (u: Unit | undefined) => (u === 'deg' ? 3 : 4);
export const unitLabel = (u: Unit | undefined) => (u === 'deg' ? '°' : 'mm');

/** Following error is shown in thousandths of the axis unit. */
export const errUnit = (u: Unit | undefined) => (u === 'deg' ? 'm°' : 'µm');
export const errVal = (v: number | undefined) => (v === undefined ? undefined : v * 1000);

export function hex(v: number, width = 8): string {
  return '0x' + (v >>> 0).toString(16).toUpperCase().padStart(width, '0');
}

export function revision(v: number): string {
  return `${(v >>> 16) & 0xffff}.${v & 0xffff}`;
}

const GAIN_LABELS: Record<string, [string, string]> = {
  speed_gain_hz: ['Speed loop gain', 'Hz'],
  pos_gain_rad_s: ['Position loop gain', 'rad/s'],
  integral_ms: ['Speed integral time', 'ms'],
  torque_ff_pct: ['Torque feedforward', '%'],
  speed_ff_pct: ['Speed feedforward', '%'],
  speed_ff_filter_hz: ['Speed feedforward filter', 'Hz'],
  speed_ff_source: ['Speed feedforward switch', ''],
  notch3_hz: ['Notch 3', 'Hz'],
};

/** A gain key from the service, as a label and unit. Unknown keys still read well. */
export function gainLabel(key: string): [string, string] {
  if (GAIN_LABELS[key]) return GAIN_LABELS[key];
  const m = key.match(/^(.*)_(hz|ms|pct|rad_s)$/);
  const unit = m ? ({ hz: 'Hz', ms: 'ms', pct: '%', rad_s: 'rad/s' } as any)[m[2]] : '';
  const text = (m ? m[1] : key).replace(/_/g, ' ');
  return [text.charAt(0).toUpperCase() + text.slice(1), unit];
}

export function gainValue(key: string, v: number | undefined): string {
  if (v === undefined || v === null) return '--';
  if (/notch/.test(key) && v >= 5000) return 'off';
  return trim(v, Math.abs(v) >= 100 ? 1 : 2);
}

export const METRIC_ROWS: { key: keyof Metrics & string; label: string; err?: boolean; unit?: string; digits: number }[] = [
  { key: 'score', label: 'Score', err: true, digits: 1 },
  { key: 'ferr_peak', label: 'Following error, peak', err: true, digits: 1 },
  { key: 'ferr_rms', label: 'Following error, RMS', err: true, digits: 2 },
  { key: 'torque_peak_pct', label: 'Torque, peak', unit: '%', digits: 1 },
  { key: 'ms', label: 'Sensitivity peak Ms', unit: '', digits: 2 },
  // Ganged axes only: the largest gap between the two drives during the move.
  { key: 'racking_peak', label: 'Racking, peak', err: true, digits: 1 },
];

const METRIC_KEYS = new Set(['ferr_rms', 'ferr_peak', 'torque_peak_pct', 'ms', 'score', 'racking_peak', 'racking_rms']);

/** before/after may be {gains, metrics} or one flat object: accept both. */
export function splitSide(side: any): { gains: Record<string, number>; metrics: Metrics } {
  if (!side || typeof side !== 'object') return { gains: {}, metrics: {} };
  if (side.gains || side.metrics) return { gains: side.gains ?? {}, metrics: side.metrics ?? {} };
  const gains: Record<string, number> = {};
  const metrics: Metrics = {};
  for (const [k, v] of Object.entries(side)) {
    if (typeof v !== 'number') continue;
    if (METRIC_KEYS.has(k)) metrics[k] = v; else gains[k] = v;
  }
  return { gains, metrics };
}

export const STATUS_TEXT: Record<string, string> = {
  improved: 'Improved',
  margin_limited: 'Margin limited',
  no_change: 'No change',
  reverted: 'Reverted',
  dry_run: 'Dry run',
  failed: 'Failed',
  cancelled: 'Cancelled',
};

export const VERDICT_TEXT: Record<string, string> = {
  stable: 'Stable', ringing: 'Ringing', hf: 'High-frequency noise', fault: 'Fault',
};

export const PHASES = ['preflight', 'baseline', 'sweep', 'speed_ff', 'speed', 'notch', 'position', 'integral', 'feedforward', 'verify', 'finalize'];
export const PHASE_TEXT: Record<string, string> = {
  preflight: 'Preflight', baseline: 'Baseline', sweep: 'Travel check', rescue: 'Rescue', speed_ff: 'Speed feedforward', speed: 'Speed gain', notch: 'Notch',
  position: 'Position gain', integral: 'Integral', feedforward: 'Feedforward', verify: 'Verify', finalize: 'Finalize',
};

/** Shorter names for the run timeline, where twelve phases share one row. The full name stays in the tooltip. */
export const PHASE_SHORT: Record<string, string> = {
  ...PHASE_TEXT, sweep: 'Travel', speed_ff: 'Speed FF', position: 'Position',
};

export function phaseOfLabel(label: string): string {
  const p = label.replace(/_(\d+|settle|warmup|backoff)$/, '');
  return p in PHASE_TEXT ? p : label.split('_')[0];
}

/** A line from the engine for the screen: long decimals rounded, dashes used as separators removed. */
export function say(message: string): string {
  const k = (v: string) => trim(Number(v) * 1000, 2);
  return message
    // older recordings: "(pos_224.6rads: peak=0.00481 rms=0.00108 score=0.00698 stable dom=49.5Hz tq=18%)"
    .replace(/[\w.+-]+: (?=peak=)/, '')
    .replace(/peak=([\d.]+) rms=([\d.]+) score=([\d.]+)/, (_, p, r, s) => `peak ${k(p)}, RMS ${k(r)}, score ${k(s)},`)
    .replace(/ dom=([\d.]+)Hz/, ', strongest at $1 Hz')
    .replace(/ tq=(\d+)%/, ', torque $1 %')
    .replace(/ lag=([+-]?[\d.]+) over=([\d.]+)/, (_, l, o) => `, lag ${k(l)}, overshoot ${k(o)}`)
    .replace(/ noise=([\d.]+)%/, ', rest noise $1 %')
    .replace(/\bUNSTABLE\b/, 'unstable')
    // long decimals: two places, or three significant figures below 1
    .replace(/\d+\.\d{3,}/g, (v) => String(Number(Number(v) >= 1 ? Number(v).toFixed(2) : Number(v).toPrecision(3))))
    .replace(/\s+[—–-]\s+(?=\D)/g, '; ');
}

/** A measurement label from the engine ("pos_269.6rads") in plain words ("Position gain 269.6 rad/s"). */
export function stepName(label: string): string {
  const n = (v: string) => trim(Number(v), 2);
  const rules: [RegExp, (m: RegExpMatchArray) => string][] = [
    [/^warmup_(\d+)$/, (m) => `Warm-up move ${m[1]}`],
    [/^baseline(?:_(\d+))?$/, (m) => (m[1] ? `Baseline ${m[1]}` : 'Baseline')],
    [/^speed_margin_([\d.]+)hz$/i, (m) => `Speed gain ${n(m[1])} Hz, at the margin`],
    [/^(?:speed|spd)_([\d.]+)hz_notched$/i, (m) => `Speed gain ${n(m[1])} Hz, with the notch`],
    [/^(?:speed|spd)_([\d.]+)hz$/i, (m) => `Speed gain ${n(m[1])} Hz`],
    [/^pos_margin_([\d.]+)rads$/i, (m) => `Position gain ${n(m[1])} rad/s, at the margin`],
    [/^pos_([\d.]+)rads$/i, (m) => `Position gain ${n(m[1])} rad/s`],
    [/^integral_([\d.]+)ms$/i, (m) => `Integral time ${n(m[1])} ms`],
    [/^sff_filter_([\d.]+)hz$/i, (m) => `Speed feedforward filter ${n(m[1])} Hz`],
    [/^sff_([\d.]+)pct$/i, (m) => `Speed feedforward ${n(m[1])} %`],
    [/^ff_([\d.]+)pct$/i, (m) => `Torque feedforward ${n(m[1])} %`],
    [/^rescue_notch_(\d+)$/, (m) => `Notch on the starting gains, try ${m[1]}`],
    [/^rescue_soften_(\d+)$/, (m) => `Softer starting gains, try ${m[1]}`],
    [/^verify_pos([+-][\d.]+)$/, (m) => `Final check at ${m[1].replace('-', '−')}`],
    [/^verify_baseline$/, () => 'Final check, starting gains'],
    [/^verify_backoff$/, () => 'Final check, backed off'],
    [/^verify_best$/, () => 'Final check, best step'],
    [/^verify$/, () => 'Final check'],
  ];
  for (const [re, say] of rules) { const m = label.match(re); if (m) return say(m); }
  const t = label.replace(/_/g, ' ');
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export function clock(wall: number): string {
  const d = new Date(wall);
  const p = (n: number) => String(n).padStart(2, '0');
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

export function dateTime(iso: string | undefined): string {
  if (!iso) return '--';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function duration(s: number): string {
  if (!Number.isFinite(s) || s < 0) return '--';
  const m = Math.floor(s / 60);
  const r = Math.round(s - m * 60);
  return m ? `${m} min ${String(r).padStart(2, '0')} s` : `${r} s`;
}

/** 1-2-5 step at or above `raw`. */
export function nice(raw: number): number {
  if (!(raw > 0) || !Number.isFinite(raw)) return 1;
  const e = Math.pow(10, Math.floor(Math.log10(raw)));
  const f = raw / e;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * e;
}

/** A drive alarm in a few words: "Drive 0 (axis X): EtherCAT sync lost, code 0x8700". */
export function alarmText(a: DriveAlarm): string {
  const head = `Drive ${a.slave} (${a.label})`;
  if (!a.read) return `${head}: reading its fault code`;
  if (a.code === null) return `${head}: fault code unreadable, see the drive's display`;
  const extra = a.vendor_code ? `, drive code ${a.vendor_code_hex}` : '';
  return `${head}: ${a.name || 'unknown fault'}, code ${a.code_hex}${extra}`;
}

/** Drives in alarm with the same fault, for one line each: "Drives 0 (axis X), 1 (axis Y)". */
export function alarmGroups(list: DriveAlarm[]): { who: string; what: string; hint: string }[] {
  const groups = new Map<string, DriveAlarm[]>();
  for (const a of list) {
    const key = !a.read ? 'reading' : a.code === null ? 'unreadable' : `${a.code}/${a.vendor_code ?? ''}`;
    groups.set(key, [...(groups.get(key) ?? []), a]);
  }
  return [...groups.values()].map((g) => {
    const a = g[0];
    const who = `${g.length === 1 ? 'Drive' : 'Drives'} ${g.map((x) => `${x.slave} (${x.label})`).join(', ')}`;
    const what = !a.read ? 'reading the fault code'
      : a.code === null ? "fault code unreadable, see the drive's display"
      : `${a.name || 'unknown fault'}, code ${a.code_hex}${a.vendor_code ? `, drive code ${a.vendor_code_hex}` : ''}`;
    return { who, what, hint: a.hint };
  });
}

/** A stop reason from the core ("limit X neg", "user stop") in plain words. */
export function stopReason(r: string | undefined, alarms: DriveAlarm[] = []): string {
  const d = (r ?? '').match(/^drive fault slave (\d+)/);
  if (d) {
    const a = alarms.find((x) => x.slave === Number(d[1]) && x.stop);
    return a ? alarmText(a) : `drive ${d[1]} reported a fault`;
  }
  const m = (r ?? '').match(/^limit (\S+) (neg|pos)$/);
  if (m) return `${m[1]} ${m[2] === 'neg' ? 'negative' : 'positive'} limit input tripped`;
  if (/^user/.test(r ?? '')) return 'Stop pressed: every axis halted and its drive switched off';
  const o = (r ?? '').match(/^obstruction slave (\d+)/);
  if (o) return `the drive at position ${o[1]} ran into something and was switched off. Check its travel window against the real end stops`;
  return r || 'no reason given';
}

/** Name of a drive input: the profile's own label when the service sends one. */
export function diLabel(labels: string[] | undefined, bit: number): string {
  return labels?.[bit] || `DI${bit + 1}`;
}

/**
 * How bad a worst-case cycle jitter is, against the cycle time. A quarter of
 * the cycle late is already visible in a trace; half means missed cycles.
 */
export function jitterLevel(worstUs: number, cycleUs: number): 'ok' | 'warn' | 'bad' {
  if (!(cycleUs > 0)) return 'ok';
  const r = worstUs / cycleUs;
  return r >= 0.5 ? 'bad' : r >= 0.25 ? 'warn' : 'ok';
}
