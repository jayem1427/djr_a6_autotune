// Shapes from ARCHITECTURE.md and djr_a6_autotune/contracts.py.
// Fields the contract does not promise are optional here and the UI copes
// without them.

export type Unit = 'mm' | 'deg';
export type Side = 'neg' | 'pos' | 'both';
export type Verdict = 'stable' | 'ringing' | 'hf' | 'fault';

export interface NetInterface { name: string; description: string; mac?: string; is_sim?: boolean }

export interface Slave {
  position: number; name: string; vendor_id: number; product_code: number; revision: number;
  serial: number; has_dc: boolean; state: string; profile_id?: string; profile_name?: string;
  tunable?: boolean; di_labels?: string[];
  // issue #31: couplers and I/O terminals are listed too, never as axes
  is_drive?: boolean; has_coe?: boolean; device_type?: number; out_bits?: number; in_bits?: number;
}

/** One output of an I/O module: module bus position and output channel from 0. */
export interface IoOutput { position: number; bit: number; label?: string }

/** An I/O module on the open bus, live (status "io", GET /api/io). */
export interface IoModule {
  position: number; name: string;
  outputs: { bit: number; on: boolean; role: string; locked: boolean }[];
  inputs: { bit: number; on: boolean }[];
}

/** side: the end of the axis this switch is at. side_dir: the way the drive ran along the axis (1 or -1) when that
 * was set; 0, or the other way round now: the end is not certain and the switch stops both ways (see endOf in Setup.svelte). */
export interface LimitInput { bit: number; active_high: boolean; side: Side; label: string; source_slave?: number | null; side_dir?: number }
export interface IniCandidate { path: string; name: string; machine: string }

export interface AxisSetup {
  name: string; slave: number; unit: Unit; counts_per_unit: number; direction: number;
  travel_neg: number; travel_pos: number; max_vel: number; max_accel: number; max_jerk: number;
  vertical: boolean; brake?: boolean; limit_inputs: LimitInput[]; ferr_trip: number; stimulus: Record<string, number>;
  motor_rated_torque_nm?: number; motor_rotor_inertia_kgm2?: number;
  // A gantry: a second drive on the same axis (at most one), and how far apart
  // the two sides may get before the bus stops.
  followers?: Follower[]; racking_limit?: number;
  // A holding brake released by an I/O module output (issue #31); 0 ms = 200 ms.
  brake_output?: IoOutput | null; brake_release_ms?: number; brake_engage_ms?: number;
}

export interface Follower { slave: number; direction: number; limit_inputs: LimitInput[] }

/** Two drives that turned together by hand, drives off. direction: +1 same count direction, -1 mirrored. */
export interface MovedTogether { slaves: [number, number]; direction: number; age_s: number }

/** The second drive of a ganged axis, as the status shows it. Racking in axis units. */
export interface GangState {
  slave: number; direction: number; enabled: boolean; fault: boolean; error: string;
  racking: number | null; racking_peak: number | null; racking_limit: number;
}

export interface MachineSetup {
  name: string; interface: string; cycle_us: number; axes: AxisSetup[]; source: string;
  power_outputs?: IoOutput[]; // I/O module outputs that switch on the drives' power (issue #31)
  bus_layout?: BusDevice[]; // the bus at the last good connect; written by the server only
}

/** One device of the bus as the last good connect found it. */
export interface BusDevice { position: number; name: string; vendor_id: number; product_code: number; serial: number }

export interface AxisState {
  name: string; slave: number; armed: boolean; enabled: boolean; vertical?: boolean; fault: boolean;
  pos: number; origin: number; cmd: number; vel: number; torque_pct: number; ferr: number;
  di: boolean[]; limits: { neg: boolean; pos: boolean }; travel: [number, number];
  busy: boolean; error: string; unit?: Unit;
  brake?: boolean; brake_released?: boolean; // brake_released: an I/O module brake output is on
  zero_set?: boolean; // Set zero here pressed since the last arm (Tune waits for it)
  jog_range?: [number, number]; // how far a jog may go from the zero (wider than travel)
  // Sent by the real service; the UI copes without them.
  profile_id?: string; profile_name?: string; tunable?: boolean; di_labels?: string[];
  gang?: GangState | null;
}

export interface BusState {
  in_op: boolean; cycle_us: number; wkc_ok: boolean; jitter_us_max: number; jitter_us_rms: number;
  stop_latched: boolean; stop_reason: string;
  stop_slave?: number | null; // the drive whose fault latched the stop
  realtime?: boolean; // false when the cycle loop could not get real-time scheduling
  realtime_note?: string; // why not, when the core says
}

/** Who holds the EtherCAT port on a PC that also runs LinuxCNC (GET /api/bus). */
export interface BusHandover {
  supported: boolean; relevant: boolean; installed: boolean;
  holder: 'linuxcnc' | 'master' | 'free' | 'app';
  linuxcnc?: string[]; master_running?: boolean; setup_hint?: string;
}

export interface SystemCheckItem { id: string; label: string; status: 'ok' | 'warn' | 'fail'; detail: string; fix: string }
export interface SystemCheck {
  version: string; platform: string; install: 'package' | 'source';
  worst: 'ok' | 'warn' | 'fail'; ok: boolean; items: SystemCheckItem[];
}

/**
 * A drive that reports a fault (djr_a6_autotune/alarms.py). stop: this fault
 * latched the stop. active: still in fault (false: kept only to explain the
 * latched stop). read: the codes were read (null codes = unreadable).
 */
export interface DriveAlarm {
  slave: number; label: string; age_s: number; stop: boolean; active: boolean; read: boolean;
  code: number | null; code_hex: string | null; vendor_code: number | null; vendor_code_hex: string | null;
  vendor_label?: string; name: string; hint: string;
}

export interface StateEvent {
  type: 'state'; t: number; connected: boolean; sim: boolean; demo?: boolean; replay?: boolean; interface: string;
  backend?: string; fallback?: boolean; fallback_reason?: string;
  bus: BusState; axes: AxisState[]; alarms?: DriveAlarm[];
  io?: IoModule[]; // I/O modules on the open bus (issue #31), real-time core only
  moved_together?: MovedTogether[]; // drives turned together by hand: a gantry beam (gang_detect.py)
  tune: { running: boolean; run_id: string; phase: string; axis: string };
  /** A finished run whose new gains wait for "Apply changes?" (issue #18). The new gains are on the drives meanwhile. */
  apply?: { run_id: string; axes: string[]; vertical: string[] } | null;
  fast_capture?: { axis: string; cycle_us: number } | null;
  /** A recorded run loaded for live replay (issue #16). Replay service only. */
  replay_player?: ReplayPlayer | null;
}

/** Live replay of a recorded run (issue #16): `t` is the run clock, seconds since the run started. */
export interface ReplayPlayer { run_id: string; label: string; t: number; duration: number; playing: boolean; speed: number; ended: boolean; has_scope: boolean }
export interface ReplayRun { id: string; label: string; duration: number; axes: string[]; mode: string; has_scope: boolean; events: number }

export interface Metrics { ferr_rms?: number; ferr_peak?: number; torque_peak_pct?: number; ms?: number; score?: number; [k: string]: number | undefined }
// cmd and torque_pct are empty when a recording did not keep them.
export interface Trace { dt: number; cmd: number[]; ferr: number[]; torque_pct: number[] }
export interface Spectrum { freq_hz: number[]; amp: number[] }

export interface Measurement {
  type?: string; run_id?: string; axis: string; label: string; verdict: Verdict; why?: string;
  gains: Record<string, number>; metrics: Metrics;
  resonance: { freq_hz: number; prominence: number } | null;
  trace: Trace; spectrum: Spectrum; t?: number;
  phase?: string; // added by the UI from the progress events
  step?: number | null; // the number people quote: the capture file's number (null: no file)
}

/** What the user said about one step of a finished run (djr_a6_autotune/feedback.py). */
export interface Mark {
  axis: string; step: number; label: string; kind: 'ringing' | 'hiss' | 'whine' | 'rough' | 'fine';
  severity: 'slight' | 'bad'; note: string; source: string; t: number;
}
/** The limits the marks on one axis lead to. options goes into a tune request as it is. */
export interface FeedbackLimits {
  run_id: string; axis: string; speed_ceiling_hz?: number; options: Record<string, number>;
  reasons: { option: string; value: number; step: number; text: string }[];
  notes: string[]; warnings?: string[]; blind: boolean;
  noise_limit_pct: number | null; baseline_noise_pct: number | null;
  preview: { step: number; label: string; ferr_rms: number; rest_noise_pct: number | null; was_ferr_rms: number | null; text: string } | null;
  step: number | null; usable: boolean;
}

/** Asked for over MCP (server/proposals.py). Only the page can start it, with the at-the-machine tick. */
export interface Proposal {
  id: string; kind: 'retune' | 'restore'; axis: string; source: string; made: string; expires_in_s?: number;
  status: 'pending' | 'starting' | 'accepted' | 'refused' | 'expired'; reason: string; new_run_id: string | null;
  run_id?: string; limits?: FeedbackLimits;
  backup_id?: string; label?: string; changes?: { key: string; label: string; unit: string; old: number | null; new: number }[];
  /** Set by the page: when it runs out, on this PC's clock. */
  until?: number;
}

export interface Progress { axis: string; phase: string; message: string; step: number; of: number; t?: number }

export interface SideSummary { gains: Record<string, number>; metrics: Metrics }
export interface AxisSummary {
  before: any; after: any; notes?: string[]; status?: string; backup_before?: string | null;
  /** circle runs: the measure pass, the matching and the backup per drive */
  contour?: ContourReport | null; match?: MatchResult | null; backups?: Record<string, string>; reason?: string;
}

export interface TuneRequest {
  axes: string[]; mode: 'sequential' | 'simultaneous' | 'interpolation';
  dry_run: boolean; options: Record<string, any>; // options.speed_gain_max_hz: speed gain ceiling
  parent_run?: string; // the run whose marks set this run's limits
}

export interface RunSummary {
  run_id: string; started?: string; finished?: string; status?: string; axes?: string[];
  mode?: string; speed_ceiling_hz?: number; profile?: string; dry_run?: boolean; summary?: Record<string, AxisSummary>;
  request?: TuneRequest; machine?: string; parent_run?: string; proposed_by?: string;
}
export interface RunDetail extends RunSummary {
  events?: any[]; measurements?: Measurement[]; feedback?: Mark[];
  contour?: {
    results: ContourResult[]; report: ContourReport | null; plan: ContourPlan | null;
    after?: ContourReport | null; match?: MatchResult | null;
  };
}

/** One scored move of a two-axes-together run (engine/contour.measure_move). Lengths in mm, times in s. */
export interface ContourResult {
  kind: 'diagonal' | 'circle'; name: string; feed: number; feed_factor?: number; creep: boolean; scored: boolean;
  contour_peak?: number; contour_rms?: number; shift?: number; predicted_shift?: number;
  tau?: [number, number]; ahead?: string; radius_error_mean?: number;
  clockwise?: boolean; centre?: [number, number]; radius?: number;
  ellipse?: { amp: number; angle_deg: number; c2: number; s2: number };
  reversal?: Record<string, number>;
  /** before: the measure pass; match: a matching step; after: the verify pass. */
  phase?: 'before' | 'match' | 'after'; label?: string;
  trace: { step: number; cmd_x: number[]; cmd_y: number[]; pos_x: number[]; pos_y: number[] };
}
/** One write the matcher tried (engine/matcher.Trial). */
export interface MatchTrial {
  step: 'filter' | 'ff' | 'kp'; axis: string; role: string; before: number; after: number;
  tau: [number, number]; mismatch: number; circle_rms: number; kept: boolean; why: string;
}
/** Lag matching of a circle run (engine/matcher.Matcher.run). */
export interface MatchResult {
  status: 'matched' | 'already_matched' | 'no_change' | 'failed' | 'cancelled';
  before?: { tau: [number, number]; circle_rms: number };
  after?: { tau: [number, number]; circle_rms: number };
  changes: Record<string, Record<string, [number, number]>>;
  trials: MatchTrial[];
  noise?: { tau_s: number; circle_rms: number };
  restored?: string;
}
export interface ContourFeedRow {
  feed: number; feed_factor?: number; diagonal_shift?: number; predicted_shift?: number;
  circle_feed?: number; circle_peak?: number; circle_rms?: number; reversal_peak?: number;
}
export interface ContourReport {
  axes: string[]; contour_peak: number; contour_rms: number; tau: [number, number];
  ahead: string; feeds: ContourFeedRow[]; summary: string[]; linearity?: any;
}
export interface ContourPlan {
  axes: string[]; unit: string; stroke: number; radius: number; feed: number; feed_factors: number[];
  box: Record<string, [number, number]>; notes: string[]; duration_s: number; scored_moves?: number;
}

export interface ParamSchema { key: string; label: string; unit: string; min: number; max: number; group: string; writable: boolean; help: string }
export interface Backup { id: string; created: string; label: string }

/** `rt`: run clock of a line from a live replay (seconds since the run started, as recorded). */
export interface LogLine { t: number; wall: number; level: string; message: string; run?: string; rt?: number }
export interface Trip { wall: number; kind: 'limit' | 'stop'; text: string; active?: boolean }

export interface CompareRow {
  id: string; backup_id: string; label: string; metrics: Metrics; spread: number; n: number;
  verdict: Verdict; why: string; gains?: Record<string, number>; trace?: Trace; spectrum?: Spectrum;
  resonance?: { freq_hz: number; prominence: number } | null;
  /** Why this set may not win: too loud at standstill ("" when fine). */
  too_loud?: string;
}
export interface CompareResult {
  axis: string; repeats: number; start_id: string; candidates: CompareRow[];
  winner: string | null; clear: boolean; reason: string; error: string;
  /** Standstill torque noise of the start (% rated) and the loudest a winner may be. */
  reference?: string; reference_noise_pct?: number | null; noise_limit_pct?: number | null;
  /** Folder holding every scored move and the result, "" when not saved. */
  files?: string;
}

/** One engine in a head to head (djr_a6_autotune/headtohead.py). */
export interface Contender {
  algorithm: string; options: Record<string, unknown>; label: string;
  status: string; message: string; run_id: string; backup_id: string;
}
export interface HeadToHeadResult {
  axis: string; start_id: string; repeats: number; contenders: Contender[];
  compare: CompareResult | null; winner: string; error: string;
}

export interface RigidityRow {
  mode: number; mode_label: string; level: number; values?: Record<string, number>; error?: string;
}
/** Cycle limits of one drive, 0x1C32 / 0x1C33 (djr_a6_autotune/fastcapture.py). null: not reported. */
export interface DriveCycle {
  slave: number; label: string; min_cycle_us: number | null; output_min_us: number | null; input_min_us: number | null;
  sync_types: string[]; input_sync_types: string[];
}
export interface FastSignal { spectrum: Spectrum; peak: { freq_hz: number; amp: number; prominence: number } | null }
export interface FastCaptureResult {
  axis: string; unit: Unit; cycle_us: number; normal_cycle_us: number; nyquist_hz: number; normal_nyquist_hz: number;
  signals: Record<'ferr_moving' | 'ferr_rest' | 'torque_moving' | 'torque_rest', FastSignal>;
  stats: { cycles: number; jitter_us_max: number; jitter_us_rms: number; missed_frames: number | null; late_cycles: number | null };
  drives: DriveCycle[]; simulated: boolean; created: string; files: string;
}
/** What the drive's rigidity presets set, read out level by level (djr_a6_autotune/rigidity.py). */
export interface RigidityResult {
  axis: string; mode_key: string; level_key: string; levels: number[]; modes: string[];
  keys: string[]; keys_by_mode: Record<string, string[]>; rows: RigidityRow[];
  baseline: Record<string, number>; manual_mode_changed: string[]; backup_id: string;
  cancelled: boolean; error: string; restored: boolean; restore_error: string;
  not_restored: { key: string; was: number; now: number }[];
  labels: Record<string, string>; units: Record<string, string>; simulated: boolean;
  created: string; files: { json?: string; csv?: string };
}

/** GET /api/runs/{id}/gains (issue #30): backups a run left, per axis. */
export interface RunGains {
  run_id: string;
  machine: 'real' | 'sim' | 'gantry' | 'io';
  /** Why nothing can be loaded now; empty when it can. */
  why: string;
  axes: { axis: string; before: string; result: string; vertical: boolean; missing: string[] }[];
}
