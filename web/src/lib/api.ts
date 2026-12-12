import type { Backup, BusHandover, CompareResult, ContourPlan, FeedbackLimits, Mark, HeadToHeadResult, RigidityResult, IniCandidate, MachineSetup, Measurement, NetInterface, ParamSchema, RunDetail, RunSummary, Slave, StateEvent, SystemCheck, TuneRequest } from './types';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) { super(message); this.status = status; }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(path, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError('The DJR A6 Autotune server is not answering. Is it still running?', 0);
  }
  let data: any = null;
  try { data = await resp.json(); } catch { /* empty or not JSON */ }
  if (!resp.ok) throw new ApiError(data?.error ?? `${method} ${path} failed (${resp.status})`, resp.status);
  return data as T;
}

const ax = (axis: string) => `/api/axes/${encodeURIComponent(axis)}`;

export const api = {
  interfaces: () => call<NetInterface[]>('GET', '/api/interfaces'),
  scan: (iface: string) => call<Slave[]>('POST', '/api/scan', { interface: iface }),
  connect: (setup?: MachineSetup) => call<StateEvent>('POST', '/api/connect', setup),
  disconnect: () => call<StateEvent>('POST', '/api/disconnect'),
  status: () => call<StateEvent>('GET', '/api/status'),
  systemCheck: () => call<SystemCheck>('GET', '/api/system/check'),
  busHandover: () => call<BusHandover>('GET', '/api/bus'),
  busTake: () => call<{ interface: string; handover: BusHandover }>('POST', '/api/bus/take'),
  busGive: () => call<{ handover: BusHandover }>('POST', '/api/bus/give'),
  getSetup: () => call<MachineSetup>('GET', '/api/setup'),
  putSetup: (s: MachineSetup) => call<{ setup: MachineSetup; warnings: string[] }>('PUT', '/api/setup', s),
  importLinuxcnc: (ini_path: string) => call<MachineSetup>('POST', '/api/import/linuxcnc', { ini_path }),
  linuxcncConfigs: () => call<IniCandidate[]>('GET', '/api/import/linuxcnc/configs'),
  arm: (a: string) => call('POST', `${ax(a)}/arm`),
  disarm: (a: string) => call('POST', `${ax(a)}/disarm`),
  jog: (a: string, distance: number, speed?: number) => call('POST', `${ax(a)}/jog`, { distance, speed }),
  stop: () => call('POST', '/api/stop'),
  clearStop: () => call('POST', '/api/clear_stop'),
  params: (a: string) => call<{ params: Record<string, number>; schema: ParamSchema[] }>('GET', `${ax(a)}/params`),
  writeParams: (a: string, values: Record<string, number>) =>
    call<{ params: Record<string, number>; backup_id: string }>('PUT', `${ax(a)}/params`, { values }),
  backups: (a: string) => call<Backup[]>('GET', `${ax(a)}/backups`),
  restore: (a: string, id: string) => call('POST', `${ax(a)}/backups/${encodeURIComponent(id)}/restore`),
  saveBackup: (a: string, label: string) => call<Backup>('POST', `${ax(a)}/backups`, { label }),
  importPresets: (a: string, path: string) => call<Backup[]>('POST', `${ax(a)}/backups/import`, { path }),
  presetUrl: (a: string, id: string) => `${ax(a)}/backups/${encodeURIComponent(id)}/preset`,
  rigidity: (a: string) => call<RigidityResult>('POST', `${ax(a)}/rigidity`),
  compare: (axis: string, candidates: string[], repeats: number) => call<CompareResult>('POST', '/api/compare', { axis, candidates, repeats }),
  headToHead: (axis: string, contenders: { algorithm: string; profile?: string; label?: string }[], repeats: number) =>
    call<HeadToHeadResult>('POST', '/api/head_to_head', { axis, contenders, repeats }),
  algorithms: () => call<{ id: string; name: string; summary: string }[]>('GET', '/api/algorithms'),
  tune: (req: TuneRequest) => call<{ run_id: string }>('POST', '/api/tune', req),
  cancelTune: () => call('POST', '/api/tune/cancel'),
  runs: () => call<RunSummary[]>('GET', '/api/runs'),
  run: (id: string) => call<RunDetail>('GET', `/api/runs/${encodeURIComponent(id)}`),
  feedback: (id: string) => call<{ marks: Mark[] }>('GET', `/api/runs/${encodeURIComponent(id)}/feedback`),
  addFeedback: (id: string, mark: Partial<Mark>) => call<{ marks: Mark[] }>('POST', `/api/runs/${encodeURIComponent(id)}/feedback`, mark),
  removeFeedback: (id: string, axis: string, step: number) =>
    call<{ marks: Mark[] }>('DELETE', `/api/runs/${encodeURIComponent(id)}/feedback/${encodeURIComponent(axis)}/${step}`),
  feedbackLimits: (id: string, axis: string) =>
    call<FeedbackLimits>('GET', `/api/runs/${encodeURIComponent(id)}/feedback/limits?axis=${encodeURIComponent(axis)}`),
  contourPlan: (axes: string[]) => call<ContourPlan>('GET', `/api/contour/plan?axes=${axes.map(encodeURIComponent).join(',')}`),
  testMove: (axes: string[]) => call<any>('POST', '/api/test_move', { axes }),
  demoInput: (axis: string, bit: number, active: boolean) => call('POST', '/api/demo/input', { axis, bit, active }),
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
