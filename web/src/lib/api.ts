import type { ReplayPlayer, ReplayRun, Backup, BusHandover, CompareResult, ContourPlan, DriveCycle, FastCaptureResult, FeedbackLimits, Mark, HeadToHeadResult, RigidityResult, IniCandidate, IoModule, IoOutput, MachineSetup, Measurement, NetInterface, ParamSchema, Proposal, RunDetail, RunGains, RunSummary, Slave, StateEvent, SystemCheck, TuneRequest } from './types';

import { forgetToken, sessionToken, tokenNow } from './pair.svelte';

export class ApiError extends Error {
  status: number;
  code: string; // set for refusals the page acts on, e.g. "bus_layout_changed"
  data: any; // the whole answer (bus_layout_changed: changes, layout_token)
  constructor(message: string, status: number, code = '', data: any = null) { super(message); this.status = status; this.code = code; this.data = data; }
}

// Names this window to the server, which stops this window's jog if its socket
// closes. (crypto.randomUUID needs https, and another PC reaches this over http.)
export const windowId = Math.random().toString(36).slice(2) + Date.now().toString(36);

// What a write does while this page has no session token yet:
// - 'press': asks for the pairing code, then does NOT go out. The usual case: whoever
//   pressed the key let go of it, and may have walked away, long before the code was
//   typed, and then an axis must not move, nor a drive switch on or off.
// - 'ask': asks for the code, then goes out. For what only files something away.
// - 'now': goes out at once, without a token. For what makes the machine safer (STOP,
//   Cancel run, letting go of a jog): it may never wait for a person to type a code.
type Unpaired = 'ask' | 'now' | 'press';

async function call<T>(method: string, path: string, body?: unknown, unpaired: Unpaired = 'press', again = true): Promise<T> {
  let resp: Response;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (method !== 'GET') {
    let token = tokenNow();
    if (!token && unpaired !== 'now') {
      const pressed = Date.now();
      try {
        token = await sessionToken();
      } catch (e) {
        throw new ApiError((e as Error).message, 403);
      }
      // Under a third of a second nobody was asked: the app's own window had it ready.
      if (unpaired === 'press' && Date.now() - pressed > 300) throw new ApiError('Paired now. Nothing was sent: press again.', 403);
    }
    if (token) headers['X-DJR-Token'] = token;
  }
  try {
    resp = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError('No answer from the DJR A6 Autotune server. Check that it is running.', 0);
  }
  let data: any = null;
  try { data = await resp.json(); } catch { /* empty or not JSON */ }
  if (resp.status === 403 && method !== 'GET' && unpaired !== 'now' && again && String(data?.error ?? '').includes('X-DJR-Token')) {
    forgetToken(); // a token from before a restart: pair again (the window asks Python again)
    return call<T>(method, path, body, unpaired, false);
  }
  if (!resp.ok) throw new ApiError(data?.error ?? `${method} ${path} failed (${resp.status})`, resp.status, typeof data?.code === 'string' ? data.code : '', data);
  return data as T;
}

const ax = (axis: string) => `/api/axes/${encodeURIComponent(axis)}`;

export const api = {
  interfaces: () => call<NetInterface[]>('GET', '/api/interfaces'),
  // power_outputs: switched on for the scan so the drives behind them answer
  // (issue #31); left out = those of the setup saved for this interface.
  // at_machine: true only when "At the machine" is ticked (needed for named outputs on real hardware).
  scan: (iface: string, power_outputs?: IoOutput[], at_machine = false) =>
    call<Slave[]>('POST', '/api/scan', power_outputs ? { interface: iface, power_outputs, at_machine } : { interface: iface }),
  ioList: () => call<IoModule[]>('GET', '/api/io'),
  ioSet: (position: number, bit: number, on: boolean, at_machine: boolean) =>
    call<{ ok: boolean }>('POST', '/api/io/set', { position, bit, on, at_machine }),
  connect: (setup?: MachineSetup) => call<StateEvent>('POST', '/api/connect', setup),
  disconnect: () => call<StateEvent>('POST', '/api/disconnect'),
  status: () => call<StateEvent>('GET', '/api/status'),
  systemCheck: () => call<SystemCheck>('GET', '/api/system/check'),
  busHandover: () => call<BusHandover>('GET', '/api/bus'),
  busTake: () => call<{ interface: string; handover: BusHandover }>('POST', '/api/bus/take'),
  busGive: () => call<{ handover: BusHandover }>('POST', '/api/bus/give'),
  /** With an interface: the setup saved for it. The simulators keep their own. */
  getSetup: (iface?: string) => call<MachineSetup>('GET', '/api/setup' + (iface ? `?interface=${encodeURIComponent(iface)}` : '')),
  putSetup: (s: MachineSetup) => call<{ setup: MachineSetup; warnings: string[] }>('PUT', '/api/setup', s),
  importLinuxcnc: (ini_path: string) => call<MachineSetup>('POST', '/api/import/linuxcnc', { ini_path }, 'ask'),
  linuxcncConfigs: () => call<IniCandidate[]>('GET', '/api/import/linuxcnc/configs'),
  arm: (a: string) => call<{ ok: boolean; warning?: string }>('POST', `${ax(a)}/arm`),
  disarm: (a: string) => call('POST', `${ax(a)}/disarm`),
  simPush: (slave: number, distance: number) => call<{ ok: boolean }>('POST', '/api/sim/push', { slave, distance }),
  rebaseGang: (a: string) => call<{ racking_before: number | null }>('POST', `${ax(a)}/rebase_gang`),
  jog: (a: string, distance: number, speed?: number) => call('POST', `${ax(a)}/jog`, { distance, speed, window: windowId }),
  /** Hold-to-move: runs toward the end of the jog range while jogKeep is sent every ~150 ms. */
  jogHold: (a: string, direction: number, speed: number) =>
    call('POST', `${ax(a)}/jog`, { distance: direction, speed, hold: true, window: windowId }),
  jogKeep: (a: string) => call<{ ok: boolean }>('POST', `${ax(a)}/jog/keep`, undefined, 'now'),
  jogRelease: (a: string) => call('POST', `${ax(a)}/jog/release`, undefined, 'now'),
  recenter: (a: string) => call('POST', `${ax(a)}/recenter`),
  /** Tuning window each way from the zero. Saved with the setup; the zero stays. */
  setWindow: (a: string, travel_neg: number, travel_pos: number) =>
    call<{ warnings: string[] }>('POST', `${ax(a)}/window`, { travel_neg, travel_pos }),
  /** source: what the person used, named in the stop's log line (issue #25). Works unpaired. */
  stop: (source: 'button' | 'esc') => call('POST', '/api/stop', { source }, 'now'),
  quit: (release_bus: boolean) =>
    call<{ ok: boolean; exiting: boolean; released: boolean; bus_error: string }>('POST', '/api/quit', { release_bus }),
  clearStop: () => call('POST', '/api/clear_stop'),
  resetFaults: () => call('POST', '/api/reset_faults'),
  params: (a: string) => call<{ params: Record<string, number>; schema: ParamSchema[] }>('GET', `${ax(a)}/params`),
  writeParams: (a: string, values: Record<string, number>) =>
    call<{ params: Record<string, number>; backup_id: string }>('PUT', `${ax(a)}/params`, { values }),
  backups: (a: string) => call<Backup[]>('GET', `${ax(a)}/backups`),
  restore: (a: string, id: string) => call('POST', `${ax(a)}/backups/${encodeURIComponent(id)}/restore`),
  saveBackup: (a: string, label: string) => call<Backup>('POST', `${ax(a)}/backups`, { label }, 'ask'),
  importPresets: (a: string, path: string) => call<Backup[]>('POST', `${ax(a)}/backups/import`, { path }, 'ask'),
  presetUrl: (a: string, id: string) => `${ax(a)}/backups/${encodeURIComponent(id)}/preset`,
  rigidity: (a: string) => call<RigidityResult>('POST', `${ax(a)}/rigidity`),
  driveCycles: () => call<DriveCycle[]>('GET', '/api/drive_cycles'),
  fastCapture: (axis: string, cycle_us: number, at_machine: boolean) => call<FastCaptureResult>('POST', '/api/fast_capture', { axis, cycle_us, at_machine }),
  // at_machine: the caller passes true only when "I am at the machine" is ticked.
  compare: (axis: string, candidates: string[], repeats: number, at_machine: boolean) => call<CompareResult>('POST', '/api/compare', { axis, candidates, repeats, at_machine }),
  headToHead: (axis: string, contenders: { algorithm: string; label?: string }[], repeats: number, at_machine: boolean) =>
    call<HeadToHeadResult>('POST', '/api/head_to_head', { axis, contenders, repeats, at_machine }),
  algorithms: () => call<{ id: string; name: string; summary: string }[]>('GET', '/api/algorithms'),
  tune: (req: TuneRequest, at_machine: boolean) => call<{ run_id: string }>('POST', '/api/tune', { ...req, at_machine }),
  cancelTune: () => call('POST', '/api/tune/cancel', undefined, 'now'),
  /** Apply changes? Keep the new gains on `keep`, write the old ones back on the rest of the run's axes. */
  applyRun: (runId: string, keep: string[]) => call<{ run_id: string; axes: Record<string, string> }>('POST', '/api/tune/apply', { run_id: runId, keep }),
  /** Gains a past run can put back (issue #30): per axis its result and the gains from before it. */
  runGains: (id: string) => call<RunGains>('GET', `/api/runs/${encodeURIComponent(id)}/gains`),
  previewRunGains: (id: string, axis: string, which: 'result' | 'before') =>
    call<{ changes: { key: string; label: string; unit: string; old: number | null; new: number }[] }>('GET', `/api/runs/${encodeURIComponent(id)}/gains/preview?axis=${encodeURIComponent(axis)}&which=${which}`),
  loadRunGains: (id: string, axis: string, which: 'result' | 'before') =>
    call<{ backup_id: string; restored: string[]; left_off?: boolean }>('POST', `/api/runs/${encodeURIComponent(id)}/gains/load`, { axis, which }),
  /** Gains on a drive against the vendor's critical limits, before the first arm (issue #6). Reads only. */
  startCheck: (a: string) => call<{ axis: string; ok: boolean; checked: boolean; findings: string[]; factory: Record<string, number>; gains: Record<string, number>; labels?: Record<string, string>; vertical?: boolean }>('GET', `${ax(a)}/start_check`),
  factoryStart: (a: string) => call<{ backup_id: string; written: string[] }>('POST', `${ax(a)}/factory_start`),
  /** Limits learned from marks on earlier runs, offered per axis (issue #11). */
  learnedLimits: () => call<{ offers: { axis: string; run_id: string; started: string; limits: FeedbackLimits }[] }>('GET', '/api/learned_limits'),
  resetLearnedLimits: (a: string) => call<{ axis: string; reset: boolean }>('POST', `${ax(a)}/learned_limits/reset`, undefined, 'ask'),
  runs: () => call<RunSummary[]>('GET', '/api/runs'),
  run: (id: string) => call<RunDetail>('GET', `/api/runs/${encodeURIComponent(id)}`),
  feedback: (id: string) => call<{ marks: Mark[] }>('GET', `/api/runs/${encodeURIComponent(id)}/feedback`),
  addFeedback: (id: string, mark: Partial<Mark>) => call<{ marks: Mark[] }>('POST', `/api/runs/${encodeURIComponent(id)}/feedback`, mark, 'ask'),
  removeFeedback: (id: string, axis: string, step: number) =>
    call<{ marks: Mark[] }>('DELETE', `/api/runs/${encodeURIComponent(id)}/feedback/${encodeURIComponent(axis)}/${step}`, undefined, 'ask'),
  feedbackLimits: (id: string, axis: string) =>
    call<FeedbackLimits>('GET', `/api/runs/${encodeURIComponent(id)}/feedback/limits?axis=${encodeURIComponent(axis)}`),
  proposal: () => call<{ proposal: Proposal | null }>('GET', '/api/proposals'),
  acceptProposal: (id: string, at_machine: boolean) => call<Proposal>('POST', `/api/proposals/${encodeURIComponent(id)}/accept`, { at_machine }),
  refuseProposal: (id: string) => call<Proposal>('POST', `/api/proposals/${encodeURIComponent(id)}/refuse`, undefined, 'ask'),
  contourPlan: (axes: string[]) => call<ContourPlan>('GET', `/api/contour/plan?axes=${axes.map(encodeURIComponent).join(',')}`),
  // The Jog screen's test move is one click by design (docs/UI.md): pressing it is the confirmation.
  testMove: (axes: string[], at_machine: boolean) => call<any>('POST', '/api/test_move', { axes, at_machine }),
  demoInput: (axis: string, bit: number, active: boolean) => call('POST', '/api/demo/input', { axis, bit, active }),
  // Live replay of a recorded run (issue #16). Replay service only.
  replayRuns: () => call<{ runs: ReplayRun[]; player: ReplayPlayer | null }>('GET', '/api/replay/live'),
  replayLoad: (run: string) => call<ReplayPlayer>('POST', '/api/replay/live/load', { run }, 'ask'),
  replayPlay: () => call<ReplayPlayer>('POST', '/api/replay/live/play', undefined, 'ask'),
  replayPause: () => call<ReplayPlayer>('POST', '/api/replay/live/pause', undefined, 'ask'),
  replaySeek: (t: number) => call<ReplayPlayer>('POST', '/api/replay/live/seek', { t }, 'ask'),
  replaySpeed: (speed: number) => call<ReplayPlayer>('POST', '/api/replay/live/speed', { speed }, 'ask'),
};

/** test_move's result shape is loosely specified: accept the likely forms. */
export function measurementsOf(resp: any): Measurement[] {
  if (!resp) return [];
  if (Array.isArray(resp)) return resp;
  if (Array.isArray(resp.measurements)) return resp.measurements;
  if (resp.trace) return [resp];
  return Object.entries(resp)
    .filter(([, v]: any) => v && typeof v === 'object' && v.trace)
    .map(([k, v]: any) => ({ axis: k, ...v }));
}

export const msg = (e: unknown) => (e instanceof Error ? e.message : String(e));
