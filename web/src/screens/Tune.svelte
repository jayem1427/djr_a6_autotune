<script lang="ts">
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { compareState, tuneCfg as cfg } from '../lib/draft.svelte';
  import { retune } from '../lib/feedback.svelte';
  import { PHASES, PHASE_SHORT, PHASE_TEXT, STATUS_TEXT, clock, duration, errUnit, logFields, num, progressText, runClock, splitSide, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import RunCharts from '../components/RunCharts.svelte';
  import SummaryTable from '../components/SummaryTable.svelte';
  import CircleView from '../components/CircleView.svelte';
  import AxisList from '../components/AxisList.svelte';
  import PositionPanel from '../components/PositionPanel.svelte';
  import ModeIcon from '../components/ModeIcon.svelte';
  import ApplyChanges from '../components/ApplyChanges.svelte';
  import { jog } from '../lib/jog.svelte';
  import type { ContourPlan, FeedbackLimits } from '../lib/types';

  const _props: { arg?: string } = $props();

  // One speed gain ceiling replaced the three profiles (engine/config.py
  // follow_ceiling): the position gain and torque filter ceilings follow it.
  const CEILING_HZ = 120;
  const POS_PER_HZ = 250 / 120;
  const FILTER_PER_HZ = 1000 / 120;
  const ceiling = $derived(cfg.ceiling && cfg.ceiling > 0 ? cfg.ceiling : CEILING_HZ);

  const STEPS: [string, string][] = [
    ['Preflight', 'Drive mode and stroke check. Backup of every parameter.'],
    ['Baseline', 'One warm-up move, then three scored moves on the original gains.'],
    ['Speed feedforward', 'Raised until the lag at constant speed is zero. Switched on if off on the drive.'],
    ['Speed gain', 'Raised step by step until ringing, then set to the margin below it.'],
    ['Notch', 'Placed on a clear resonance of the ringing step, then the step is repeated.'],
    ['Position gain', 'Same ladder on the position loop.'],
    ['Integral', 'Integral time reduced while the score improves.'],
    ['Feedforward', 'Speed feedforward and its filter trimmed on the final gains, overshoot limited. Torque feedforward only if already on.'],
    ['Verify', 'Final gains, one move and 1 s at rest. Reduced or reverted if unstable.'],
  ];

  // One line under the mode choice: what moves, and what must be clear (issue #19).
  const MODE_TEXT: Record<string, string> = {
    sequential: 'One axis moves and is tuned, then the next. The others hold. Each needs a clear line.',
    simultaneous: 'Every ticked axis moves and is tuned in the same step. The tool sweeps a box, not a line: the whole box must be clear.',
    interpolation: 'Both axes move together on circles and diagonals. The tool sweeps a box: the whole box must be clear.',
  };

  let algos = $state<{ id: string; name: string; summary: string }[]>([]);
  api.algorithms().then((a) => (algos = a)).catch(() => {});
  let atMachine = $state(false);
  let startError = $state('');
  let starting = $state(false);
  let cancelError = $state('');
  let cancelling = $state(false);
  let now = $state(Date.now());
  let picked = $state<{ axis: string; label: string } | null>(null);
  let logEl = $state<HTMLElement | null>(null);

  $effect(() => {
    const t = setInterval(() => (now = Date.now()), 1000);
    return () => clearInterval(t);
  });

  const setupOf = (name: string) => live.setup?.axes.find((a) => a.name === name);
  const run = $derived(live.tune);
  const running = $derived(!!run && !run.finished);
  const runContour = $derived(run?.request?.mode === 'interpolation' || !!run?.contour.length);
  const runMatch = $derived(runContour && !!run?.request?.options?.match);
  const pairKey = $derived(run?.request?.axes?.join('+') ?? Object.keys(run?.progress ?? {}).find((k) => k.includes('+')) ?? '');
  const runAxes = $derived(run?.request?.axes ?? [...new Set([...Object.keys(run?.progress ?? {}), ...(run?.measurements ?? []).map((m) => m.axis)])]);

  // Keep the selection valid as the bus changes. An axis does not have to be
  // armed to be chosen: Start arms the chosen ones, after the confirmation.
  let preselected = false;
  $effect(() => {
    live.status; // re-check on every state, even with nothing selected yet
    if (!live.connected || !live.axes.length) return; // keep the remembered choice until there is a bus to check it against
    const good = (n: string) => !!live.axis(n) && live.axis(n)?.tunable !== false;
    let ok = cfg.axes.filter(good);
    // First visit: an axis that is already armed is one you mean to tune, and
    // a machine with one tunable axis has only one choice.
    if (!preselected && live.connected && live.axes.length) {
      preselected = true;
      if (!ok.length) {
        const tunable = live.axes.filter((a) => a.tunable !== false);
        const armed = tunable.filter((a) => a.armed);
        ok = (armed.length ? armed : tunable.length === 1 ? tunable : []).map((a) => a.name);
      }
    }
    if (ok.length !== cfg.axes.length) cfg.axes = live.axes.map((a) => a.name).filter((n) => ok.includes(n));
  });
  $effect(() => { cfg.axes; if (live.connected) cfg.rememberAxes(); });
  // The confirmation is for one run of one set of moves: it clears when the
  // choice changes and after every run.
  let agreedFor = '';
  $effect(() => {
    const key = `${cfg.axes.join(',')}|${cfg.mode}|${cfg.ceiling}|${cfg.dryRun}|${live.tune?.runId ?? ''}|${live.stopLatched}|${rt?.runId ?? ''}|${prop?.id ?? ''}`;
    if (key !== agreedFor) { agreedFor = key; atMachine = false; startError = ''; }
  });
  // A re-tune asked for on a finished run: its axis is chosen
  // here, its limits are listed, and Start works as it always does.
  // One asked for over MCP comes the same way, and is started by its id: what
  // runs is what the server holds, not what this page has.
  const prop = $derived(live.proposal);
  const rt = $derived(retune.pending ?? (prop?.kind === 'retune' && prop.limits && prop.run_id
    ? { runId: prop.run_id, axis: prop.axis, limits: prop.limits } : null));
  const rtProp = $derived(!retune.pending && prop?.kind === 'retune' ? prop : null);
  // Limits learned from marks on earlier runs (issue #11): offered, never used unless picked.
  let learned = $state.raw<{ axis: string; run_id: string; started: string; limits: FeedbackLimits }[]>([]);
  let learnedError = $state('');
  async function loadLearned() { try { learned = (await api.learnedLimits()).offers; learnedError = ''; } catch (e) { learned = []; learnedError = msg(e); } }
  $effect(() => { live.connected; live.tuneDone; if (live.connected) loadLearned(); });
  async function resetLearned(a: string) { try { await api.resetLearnedLimits(a); await loadLearned(); } catch (e) { learnedError = msg(e); } }
  // Safe start check before the first arm (issue #6): reads only, writes only on request.
  type StartCheck = Awaited<ReturnType<typeof api.startCheck>>;
  let checks = $state.raw<Record<string, StartCheck>>({});
  let checkedFor = '';
  $effect(() => {
    const names = live.axes.map((a) => a.name);
    const key = `${live.connected}|${names.join(',')}|${live.tuneDone}`;
    if (key === checkedFor || !live.connected || live.tuning) return;
    checkedFor = key;
    for (const a of names) api.startCheck(a).then((c) => (checks = { ...checks, [a]: c })).catch(() => {});
  });
  const outside = $derived(live.axes.map((a) => checks[a.name]).filter((c): c is StartCheck => !!c && c.checked && !c.ok));
  let factoryFor = $state<StartCheck | null>(null);
  let factoryOpen = $state(false);
  let factoryWorking = $state(false);
  let factoryError = $state('');
  let factoryDone = $state('');
  async function writeFactory() {
    if (!factoryFor) return;
    factoryWorking = true; factoryError = '';
    try {
      const out = await api.factoryStart(factoryFor.axis);
      factoryDone = `${factoryFor.axis}: factory start written. Previous gains in backup ${out.backup_id}.`;
      factoryOpen = false;
      checks = { ...checks, [factoryFor.axis]: await api.startCheck(factoryFor.axis) };
    } catch (e) { factoryError = msg(e); } finally { factoryWorking = false; }
  }
  const learnedShown = $derived(rt ? [] : learned);
  // The limits were worked out against the parent run's ceiling: the
  // ceiling field is not used for a re-tune.
  const rtAxis = $derived(!!rt && cfg.axes.length === 1 && cfg.axes[0] === rt.axis);
  const rtOn = $derived(rtAxis && !!rt);
  let rtSeen: unknown = null;
  $effect(() => {
    if (!rt || rt === rtSeen || !live.connected || !live.axis(rt.axis)) return;
    rtSeen = rt;
    cfg.axes = [rt.axis];
    if (rtProp) cfg.dryRun = false;
  });
  const propOn = $derived(!!rtProp && rtOn);
  $effect(() => { if (prop?.until && now >= prop.until) live.loadProposal(); });
  let propError = $state('');
  let restoring = $state(false);
  let atRestore = $state(false);
  let restored = $state('');
  $effect(() => { prop?.id; live.stopLatched; atRestore = false; propError = ''; });
  async function refuse() {
    if (!prop) return;
    try { await api.refuseProposal(prop.id); await live.loadProposal(); } catch (e) { propError = msg(e); }
  }
  async function restoreProposed() {
    if (!prop || prop.kind !== 'restore') return;
    const { id, axis, label, backup_id } = prop;
    restoring = true; propError = ''; restored = '';
    try {
      await api.acceptProposal(id, atRestore);
      restored = `${axis}  backup restored  ${label || backup_id}`;
      await live.loadProposal();
    } catch (e) { const m = msg(e); await live.loadProposal(); propError = m; } finally { restoring = false; atRestore = false; }
  }
  // The finished run, one headline per axis: the measurement, then what it is.
  const rms = (v: number) => v >= 10 ? v.toFixed(1) : v.toPrecision(2);
  function headline(axis: string, sm: any, dry: boolean): { big: string; line: string; cls: string } {
    const b = splitSide(sm.before).metrics.ferr_rms, a = splitSide(sm.after).metrics.ferr_rms;
    const eu = errUnit(live.unitOf(axis));
    const both = b !== undefined && a !== undefined;
    const big = both ? `${rms(b * 1000)} → ${rms(a * 1000)} ${eu} RMS` : STATUS_TEXT[sm.status ?? ''] ?? 'Finished';
    const ratio = both && a > 0 ? b / a : NaN;
    const span = !both ? '' : `Following error${ratio >= 1.05 ? `, ÷${trim(ratio, ratio >= 10 ? 0 : 1)}` : ratio <= 0.95 ? `, ×${trim(1 / ratio, 1)}` : ', unchanged'}. `;
    switch (sm.status) {
      case 'improved': return { big, line: `${span}${dry ? 'Not written to the drive.' : ''}`, cls: 'ok' };
      case 'margin_limited': return { big, line: `${span}Gains set to the stability margin.`, cls: 'warn' };
      case 'no_change': return { big, line: 'Following error. No step above the improvement limit, gains unchanged.', cls: 'info' };
      case 'failed': return { big: 'Failed', line: 'Final check not passed. Original gains restored.', cls: 'bad' };
      case 'cancelled': return { big: 'Cancelled', line: 'Original gains restored.', cls: 'warn' };
      default: return { big, line: span, cls: 'info' };
    }
  }
  const undoable = $derived.by(() => {
    const f = live.tune?.finished;
    if (!f || live.tune?.request?.dry_run) return [] as [string, string][];
    const out = Object.entries<any>(f.summary)
      .filter(([, v]) => v?.backup_before && (v.status === 'improved' || v.status === 'margin_limited'))
      .map(([k, v]) => [k, v.backup_before] as [string, string]);
    // circle runs: one backup per drive written. Offered after a failed run
    // too, in case writing the starting gains back did not work.
    for (const v of Object.values<any>(f.summary)) {
      if (v?.backups) out.push(...Object.entries<string>(v.backups));
    }
    return out;
  });
  // Apply changes? (issue #18): the server holds the question until it is answered.
  const pend = $derived(live.status?.apply ?? null);
  const applyOpen = $derived(!!pend && !!run && !running && pend.run_id === run.runId);
  let answers = $state<{ runId: string; axes: Record<string, string> } | null>(null);
  const answered = $derived(
    answers && answers.runId === run?.runId ? answers.axes
      : live.applied && live.applied.run_id === run?.runId ? live.applied.axes : null,
  );
  const applyRows = $derived.by(() => {
    const out: Record<string, string> = {};
    for (const [ax, sm] of Object.entries<any>(run?.finished?.summary ?? {})) {
      const b = splitSide(sm?.before).metrics.ferr_rms, a = splitSide(sm?.after).metrics.ferr_rms;
      if (b !== undefined && a !== undefined) out[ax] = `${rms(b * 1000)} → ${rms(a * 1000)} ${errUnit(live.unitOf(ax))} RMS`;
    }
    return out;
  });
  let undoOpen = $state(false);
  let undoing = $state(false);
  let undoError = $state('');
  let undone = $state('');
  async function undo() {
    undoing = true; undoError = '';
    try {
      for (const [axis, id] of undoable) await api.restore(axis, id);
      undone = live.tune?.runId ?? '';
      undoOpen = false;
    } catch (e) { undoError = msg(e); } finally { undoing = false; }
  }

  function toggle(name: string) {
    cfg.axes = cfg.axes.includes(name) ? cfg.axes.filter((n) => n !== name) : live.axes.map((a) => a.name).filter((n) => n === name || cfg.axes.includes(n));
  }

  // Two axes together: exactly two linear axes on different drives. Measure only.
  const pairable = $derived.by(() => {
    if (cfg.axes.length !== 2) return false;
    const [a, b] = cfg.axes.map(setupOf);
    return !!a && !!b && a.unit === 'mm' && b.unit === 'mm' && a.slave !== b.slave;
  });
  $effect(() => { if (cfg.mode === 'interpolation' && !pairable) cfg.mode = 'sequential'; });
  const together = $derived(cfg.mode === 'interpolation' && pairable);
  let cPlan = $state<ContourPlan | null>(null);
  let cPlanError = $state('');
  $effect(() => {
    const axes = [...cfg.axes];
    if (!together || !live.connected) { cPlan = null; cPlanError = ''; return; }
    live.setup; // read again after a setup change
    let gone = false;
    api.contourPlan(axes).then((p) => { if (!gone) { cPlan = p; cPlanError = ''; } })
      .catch((e) => { if (!gone) { cPlan = null; cPlanError = msg(e); } });
    return () => { gone = true; };
  });

  const showDrive = $derived.by(() => { live.axisNames; return live.axes.some((a) => a.profile_name); });
  // Position step (issue #13): every chosen axis must be armed with its zero
  // set since that arm, so the app never assumes where the machine is.
  const notArmed = $derived.by(() => { live.status; return cfg.axes.filter((n) => !live.axis(n)?.armed); });
  const noZero = $derived.by(() => { live.status; return cfg.axes.filter((n) => !live.axis(n)?.zero_set); });
  // Setting an axis' zero says "this one": tick it.
  let zeroSeen: Record<string, boolean> = {};
  $effect(() => {
    live.status;
    for (const a of live.axes) {
      const z = !!a.zero_set;
      if (z && !zeroSeen[a.name] && a.tunable !== false && !cfg.axes.includes(a.name)) toggle(a.name);
      zeroSeen[a.name] = z;
    }
  });
  async function disarmAll() { for (const a of live.axes) if (a.armed) await jog.disarm(a.name); }
  // Arm all (issue #20): one after the other, each the same as its own Arm.
  let arming = $state(false);
  async function armAll() {
    arming = true;
    try { for (const a of live.axes) if (!a.armed && !live.stopLatched) await jog.arm(a.name); } finally { arming = false; }
  }
  // The axis open in the position panel: the one clicked, else the first ticked, else the first.
  let focusAxis = $state('');
  $effect(() => {
    live.axisNames;
    if (!live.axes.length) return;
    if (!live.axis(focusAxis)) focusAxis = cfg.axes[0] ?? live.axes.find((a) => a.tunable !== false)?.name ?? live.axes[0].name;
  });
  const focused = $derived.by(() => { live.status; return live.axis(focusAxis); });
  const outsideW = $derived.by(() => {
    live.status;
    return cfg.axes.filter((n) => {
      const a = live.axis(n);
      if (!a?.zero_set) return false;
      const r = a.pos - a.origin;
      return r < a.travel[0] - 1e-3 || r > a.travel[1] + 1e-3;
    });
  });
  const plan = $derived(cfg.axes.map((name) => {
    const s = setupOf(name);
    const a = live.axis(name);
    const stroke = s?.stimulus?.stroke;
    const travel = a?.travel ?? [-(s?.travel_neg ?? 0), s?.travel_pos ?? 0];
    // As the engine's preflight: the test move starts where the axis stands
    // and goes plus first (minus only if plus has no room and it is not vertical).
    const rel = a ? a.pos - a.origin : 0;
    const margin = stroke ? stroke * 0.05 + 0.1 : 0;
    const fits = !stroke || rel + stroke + margin <= travel[1] || (!s?.vertical && rel - stroke - margin >= travel[0]);
    return {
      name, unit: s?.unit ?? 'mm', stroke, feed: s?.stimulus?.feed, cycles: s?.stimulus?.cycles, travel,
      vertical: !!s?.vertical, short: !fits,
      noLimit: !!s && !s.limit_inputs.length,
    };
  }));
  const noRoom = $derived(plan.filter((p) => p.short && live.axis(p.name)?.zero_set).map((p) => `${p.name} (${trim(p.stroke, 3)} ${unitLabel(p.unit)})`));
  const blocker = $derived(
    !live.connected ? 'Not connected.'
      : live.stopLatched ? 'Stop latched. Clear only after checking the machine.'
      : !live.axes.some((a) => a.tunable !== false) ? 'No drive with a gain map. Jog and monitor only.'
      : !cfg.axes.length ? 'No axis ticked.'
      : notArmed.length ? `${notArmed.join(', ')} off. Arm, jog to a spot with room both ways, Set zero here.`
      : noZero.length ? `${noZero.join(', ')}: zero not set. Jog to a spot with room both ways, Set zero here.`
      : outsideW.length ? `${outsideW.join(', ')} outside the tuning window. Jog back inside or Set zero here.`
      : noRoom.length ? `No room for the test move: ${noRoom.join(', ')}. Widen the window or jog toward its middle.`
      : together && cPlanError ? cPlanError
      : '',
  );



  // Start runs exactly what the axes list shows: every ticked axis is armed
  // with its zero set, so nothing here arms or moves an axis on its own.
  async function start() {
    starting = true; startError = '';
    try {
      picked = null;
      if (propOn && rtProp) await api.acceptProposal(rtProp.id, atMachine);
      else {
        const req = cfg.request();
        if (rt && rtOn) {
          const { speed_gain_max_hz: _ceiling, ...rest } = req.options;
          req.options = { ...rest, ...rt.limits.options }; req.parent_run = rt.runId;
        }
        await api.tune(req, atMachine);
      }
      if (rtOn) retune.pending = null;
      atMachine = false;
    } catch (e) {
      startError = msg(e);
    } finally { starting = false; }
  }

  async function cancel() {
    cancelling = true; cancelError = '';
    try { await api.cancelTune(); } catch (e) { cancelError = msg(e); } finally { cancelling = false; }
  }

  function phaseState(axis: string, p: string): 'done' | 'now' | 'skip' | 'todo' {
    const seen = run?.phases[axis] ?? [];
    const cur = run?.progress[axis]?.phase;
    if (running && cur === p) return 'now';
    if (seen.includes(p)) return 'done';
    const last = Math.max(-1, ...seen.map((s) => PHASES.indexOf(s)));
    if (!running || PHASES.indexOf(p) < last) return 'skip';
    return 'todo';
  }

  const lines = $derived(run ? live.log.filter((l) => l.wall >= run.startedWall - 300) : []);
  $effect(() => {
    lines.length;
    if (logEl && logEl.scrollHeight - logEl.scrollTop - logEl.clientHeight < 80) queueMicrotask(() => logEl && (logEl.scrollTop = logEl.scrollHeight));
  });

  // A recorded run played back at its own speed (issue #16): the run clock replaces the wall clock.
  const replay = $derived(run && live.status?.replay_player?.run_id === run.runId ? live.status.replay_player : null);
  const elapsed = $derived(run ? ((run.finished ? run.finishedWall : now) - run.startedWall) / 1000 : 0);
  const active = $derived(live.status?.tune.axis ?? '');
  const statusClass = (s?: string) => (s === 'improved' ? 'ok' : s === 'failed' ? 'bad' : s === 'margin_limited' || s === 'cancelled' ? 'warn' : 'info');
</script>

{#snippet logLines()}
  {#each lines as l}
    {@const [ax, text] = logFields(l.message, runAxes.concat(pairKey))}
    <div class="ln num {l.level}"><span class="t">{l.rt !== undefined ? runClock(l.rt) : clock(l.wall, true)}</span><strong>{ax}</strong><span class="tx">{text}</span></div>
  {:else}
    <p class="muted small">No events.</p>
  {/each}
{/snippet}

{#if run}
  <div class="page run">
    <div class="runhead">
      {#if !running}<button class="btn back" onclick={() => live.dismissTune()} disabled={applyOpen} title={applyOpen ? 'Apply changes first' : 'Back to the run setup'}>Back</button>{/if}
      <div class="title">
        {#if running}
          <h1>{runContour ? `${runMatch ? 'Matching' : 'Measuring'} ${runAxes.join(' + ')}` : `Tuning ${runAxes.join(', ')}`}</h1>
          <p class="now">
            {#if runContour && run.progress[pairKey]}
              <strong>{pairKey}{run.progress[pairKey].of ? `, move ${run.progress[pairKey].step} of ${run.progress[pairKey].of}` : ''}</strong>&ensp;{progressText(run.progress[pairKey].message)}
            {:else if active && run.progress[active]}
              <strong>{active}&ensp;{PHASE_TEXT[run.progress[active].phase] ?? run.progress[active].phase}</strong>&ensp;{progressText(run.progress[active].message)}
            {:else if run.history === 'loading'}Reading run record{:else}Starting{/if}
          </p>
        {:else}
          <h1>Run {run.finished?.status === 'cancelled' || run.finished?.status === 'failed' ? 'ended' : 'complete'} <span class="tag big {statusClass(run.finished?.status)}">{STATUS_TEXT[run.finished?.status ?? ''] ?? run.finished?.status}</span></h1>
          <p class="now">
            {#if applyOpen}New gains on {pend?.axes.join(', ')}, not applied yet.
            {:else if answered}{Object.entries(answered).map(([a, v]) => `${a} ${v === 'applied' ? 'new gains applied' : v === 'not applied' ? 'previous gains back' : v}`).join('. ')}.
            {:else if undone === run.runId}Previous gains on the drives.
            {:else if runMatch && run.finished?.status === 'improved'}Matched gains stored on the drives. Backup first.
            {:else if runMatch && /NOT restored/.test(run.finished?.error ?? '')}<strong>Starting gains not restored on every drive.</strong> Restore previous gains, then check Drive parameters.
            {:else if runMatch && (run.finished?.status === 'cancelled' || run.finished?.status === 'failed')}Starting gains on the drives.
            {:else if run.finished?.status === 'dry_run' || runContour}Nothing written to the drives.
            {:else if run.finished?.status === 'cancelled' || run.finished?.status === 'failed'}Original gains on the drives.
            {:else}New gains stored on the drives.{/if}
            {#if run.finished?.error}<br />{run.finished.error}{/if}
          </p>
        {/if}
      </div>
      <dl class="clock">
        {#if replay}<div><dt>Run clock</dt><dd class="num">{runClock(replay.t)}</dd></div>
        {:else}<div><dt>Elapsed</dt><dd class="num">{duration(elapsed)}</dd></div>{/if}
        {#if running && run.estimate}<div><dt>Estimate</dt><dd class="num">{duration(run.estimate)}</dd></div>{/if}
        {#if run.request && runContour}<div><dt>Mode</dt><dd>{runMatch ? 'circle, match lags' : 'circle, measure only'}</dd></div>
        {:else if run.request}<div><dt>Speed gain ceiling</dt><dd class="num">{run.request.options?.speed_gain_max_hz ?? CEILING_HZ} Hz{run.request.dry_run ? ', dry run' : ''}</dd></div>{/if}
      </dl>
      {#if running && replay}
        <!-- a recorded run: the replay bar holds pause and seek -->
      {:else if running}
        <button class="cancel" onclick={cancel} disabled={cancelling}>
          <span>Cancel run</span>
          <small>{runContour && !runMatch ? 'motion stops, both axes hold' : 'stop, restore original gains'}</small>
        </button>
      {:else}
        <div class="done-acts">
          {#if undoable.length && undone !== run.runId && !applyOpen}
            <button class="btn" onclick={() => { undoError = ''; undoOpen = true; }}>Restore previous gains</button>
            <a class="btn" href="#/compare" onclick={() => compareState.preset(undoable[0][0], [undoable[0][1], 'current'])}
              title="Same move on the previous and the new gains, back to back">Compare with previous</a>
          {/if}
          <a class="btn" href="#/runs/{encodeURIComponent(run.runId)}">Open run record</a>
          <button class="btn" class:primary={!applyOpen} onclick={() => live.dismissTune()} disabled={applyOpen} title={applyOpen ? 'Apply changes first' : undefined}>New run</button>
        </div>
      {/if}
    </div>
    {#if cancelError}<p class="note error">{cancelError}</p>{/if}
    {#if applyOpen && pend}
      <ApplyChanges runId={pend.run_id} axes={pend.axes} vertical={pend.vertical} rows={applyRows}
        onanswer={(a) => (answers = { runId: pend.run_id, axes: a })} />
    {/if}
    {#if prop && !running}
      <p class="note">MCP proposal pending: {prop.kind === 'restore' ? `restore a backup on ${prop.axis}` : `re-tune ${prop.axis} below step ${prop.limits?.step}`}. <button class="btn sm" onclick={() => live.dismissTune()}>Show</button></p>
    {/if}
    {#if replay && !replay.has_scope}
      <p class="note">Recorded run: no live scope stream in the recording, live traces stay empty. Each move is drawn when its measurement arrived.</p>
    {/if}
    {#if run.history === 'partial' && running}
      <p class="note">Earlier steps of this run not available here. Complete record in History after the run.</p>
    {/if}

    {#if runContour}
      <section class="section">
        <div class="section-head"><h2>Circle</h2><span class="muted small">{runMatch ? 'lag matching, leading axis only' : 'measure only, nothing written'}</span></div>
        <CircleView results={run.contour} report={run.finished?.summary?.[pairKey]?.contour ?? null}
          after={run.finished?.summary?.[pairKey]?.after ?? null} match={run.finished?.summary?.[pairKey]?.match ?? null}
          axes={runAxes} unit={live.unitOf(runAxes[0] ?? '')} {running} />
      </section>
      <section class="section">
        <h2>Event log</h2>
        <div class="log short" bind:this={logEl} role="log" aria-label="Run events">{@render logLines()}</div>
      </section>
    {:else}
    <div class="timeline" aria-label="Phases">
      {#each runAxes as ax}
        <div class="tl">
          <span class="ax">{ax}</span>
          <ol>
            {#each PHASES as p}
              {@const st = phaseState(ax, p)}
              {@const pr = run.progress[ax]}
              <li class={st} aria-current={st === 'now' ? 'step' : undefined} title={PHASE_TEXT[p]}>
                <span class="ph">{PHASE_SHORT[p]}</span>
                {#if st === 'now' && pr?.of}<span class="num">{pr.step}/{pr.of}</span>{/if}
              </li>
            {/each}
          </ol>
        </div>
      {/each}
    </div>

    {#if run.finished && Object.keys(run.finished.summary).length}
      <div class="heroes">
        {#each runAxes.filter((a) => run.finished?.summary[a]) as ax}
          {@const h = headline(ax, run.finished.summary[ax], !!run.request?.dry_run)}
          <article class="hero {h.cls}">
            <span class="ax">{ax}</span>
            <div>
              <div class="big">{h.big}</div>
              <p>{h.line}</p>
            </div>
          </article>
        {/each}
      </div>
      <details class="section summary">
        <summary><h2>Gains and measurements, before / after</h2></summary>
        <SummaryTable summary={run.finished.summary} unitOf={(a) => live.unitOf(a)} order={runAxes} />
      </details>
    {/if}

    <RunCharts measurements={run.measurements} axes={runAxes} unitOf={(a) => live.unitOf(a)} bind:picked asideTitle="Event log" runId={run.history !== 'loading' ? run.runId : ''} liveAxis={running ? (active || runAxes[0] || '') : ''}>
      {#snippet aside()}
        <div class="log" bind:this={logEl} role="log" aria-label="Run events">{@render logLines()}</div>
      {/snippet}
    </RunCharts>
    {/if}
  </div>
{:else}
  <div class="page setup">
    {#if !live.connected}
      <div class="empty"><p>Not connected</p><a class="btn primary" href="#/setup">Scan for drives</a></div>
    {:else}
    <div class="cfg">
      <div class="stack">
        {#if prop?.kind === 'restore'}
          <section class="section retune">
            <div class="section-head">
              <h2>MCP proposal: restore a backup on {prop.axis}</h2>
              <span class="muted small">expires <span class="num">{clock(prop.until ?? 0)}</span></span>
            </div>
            <p>Backup {prop.label || prop.backup_id}</p>
            <table class="data" aria-label="What is written">
              <thead><tr><th>Parameter</th><th class="r">On the drive</th><th class="r">Backup</th></tr></thead>
              <tbody>
                {#each prop.changes ?? [] as c}
                  <tr><td>{c.label}</td><td class="r num">{c.old === null ? '' : trim(c.old, 3)}<span class="unit">{c.unit}</span></td><td class="r num">{trim(c.new, 3)}<span class="unit">{c.unit}</span></td></tr>
                {/each}
              </tbody>
            </table>
            <label class="check"><input type="checkbox" bind:checked={atRestore} disabled={restoring} /> At the machine, E&#8209;stop within reach.</label>
            <button class="btn primary sm" onclick={restoreProposed} disabled={!atRestore || restoring}>{restoring ? 'Restoring…' : 'Restore'}</button>
            <button class="btn sm quiet" onclick={refuse} disabled={restoring}>Refuse</button>
          </section>
        {/if}
        {#if propError}<p class="note error">{propError}</p>{/if}
        {#if restored}<p class="note">{restored}</p>{/if}
        {#if outside.length}
          <section class="section retune start" aria-label="Start check">
            <div class="section-head"><h2>Gains outside the safe start range</h2><span class="muted small">vendor critical limits, docs/ALGORITHM.md</span></div>
            {#each outside as c (c.axis)}
              <div class="offer">
                <span class="ax">{c.axis}</span>
                <span class="what">{c.findings.join('. ')}.</span>
                <button class="btn sm" onclick={() => { factoryFor = c; factoryError = ''; factoryOpen = true; }}
                  disabled={!!live.axis(c.axis)?.armed || live.tuning} title={live.axis(c.axis)?.armed ? `Disarm ${c.axis} first` : ''}>Write factory start…</button>
                <span></span>
              </div>
            {/each}
          </section>
        {/if}
        {#if factoryDone}<p class="note ok">{factoryDone}</p>{/if}
        {#if learnedShown.length}
          <section class="section retune learned" aria-label="Limits from earlier marks">
            <div class="section-head"><h2>Limits from earlier marks</h2><span class="muted small">not used unless picked</span></div>
            {#each learnedShown as o (o.axis)}
              <div class="offer">
                <span class="ax">{o.axis}</span>
                <span class="what">{o.limits.reasons.map((r) => r.text).join('. ')}. <span class="muted small">Run <a class="num" href="#/runs/{encodeURIComponent(o.run_id)}">{o.run_id}</a>, step {o.limits.step}.</span></span>
                <button class="btn sm" onclick={() => { retune.pending = { runId: o.run_id, axis: o.axis, limits: o.limits }; cfg.axes = [o.axis]; }}>Use on {o.axis}</button>
                <button class="btn sm quiet" onclick={() => resetLearned(o.axis)}>Reset</button>
              </div>
            {/each}
            {#if learnedError}<p class="note error">{learnedError}</p>{/if}
          </section>
        {/if}
        {#if rt}
          <section class="section retune">
            <div class="section-head">
              <h2>{rtProp ? 'MCP proposal: re-tune' : 'Re-tune'} {rt.axis} below step {rt.limits.step}</h2>
              <span class="muted small">run <a class="num" href="#/runs/{encodeURIComponent(rt.runId)}">{rt.runId}</a>{#if rtProp}, expires <span class="num">{clock(rtProp.until ?? 0)}</span>{/if}</span>
            </div>
            {#if rtOn}
              <p>Limits for this run:</p>
              <ul>
                {#each rt.limits.reasons as r}<li>{r.text}</li>{/each}
                {#each rt.limits.notes as n}<li>{n}</li>{/each}
                {#each rt.limits.warnings ?? [] as w}<li><strong>{w}</strong></li>{/each}
                {#if rt.limits.preview}<li>{rt.limits.preview.text}</li>{/if}
              </ul>
            {:else}
              <p>Limits apply to {rt.axis} alone. Not used with the selected axes.</p>
            {/if}
            {#if rtProp}<button class="btn sm quiet" onclick={refuse}>Refuse</button>
            {:else}<button class="btn sm quiet" onclick={() => (retune.pending = null)}>Remove limits</button>{/if}
          </section>
        {/if}
        <section class="section">
          <div class="section-head">
            <a class="btn sm back" href="#/setup">Machine</a>
            <h1>Tune</h1>
            <span class="spacer"></span>
            <button class="btn sm" onclick={armAll} disabled={live.tuning || live.stopLatched || arming || !live.axes.some((a) => !a.armed)}
              title="Every drive on, holding position. No motion.">{arming ? 'Arming…' : 'Arm all'}</button>
            <button class="btn sm" onclick={disarmAll} disabled={live.tuning || !live.axes.some((a) => a.armed)} title="Every drive off">Switch all off</button>
          </div>
          <AxisList bind:selected={focusAxis} ticked={cfg.axes} ontick={toggle} />
        </section>
        {#if focused}<PositionPanel a={focused} jogKeys={false} />{/if}
      </div>

      <section class="ready">
        {#if pend}
          <ApplyChanges runId={pend.run_id} axes={pend.axes} vertical={pend.vertical} />
          <p class="small muted">Run <a class="num" href="#/runs/{encodeURIComponent(pend.run_id)}">{pend.run_id}</a>. A new run starts after this answer.</p>
        {/if}
        <div class="rhead">
          <h2>Run</h2>
          <span class="axes">{cfg.axes.length ? cfg.axes.join(together ? ' + ' : ', ') : ''}</span>
        </div>
        {#if cfg.axes.length > 1}
          <div class="seg wide modes" role="group" aria-label="Several axes">
            <button aria-pressed={cfg.mode === 'sequential'} onclick={() => (cfg.mode = 'sequential')}><ModeIcon mode="sequential" />One at a time</button>
            <button aria-pressed={cfg.mode === 'simultaneous'} onclick={() => (cfg.mode = 'simultaneous')}><ModeIcon mode="simultaneous" />Simultaneous</button>
            {#if pairable}
              <button aria-pressed={cfg.mode === 'interpolation'} onclick={() => (cfg.mode = 'interpolation')}><ModeIcon mode="interpolation" />Circle</button>
            {/if}
          </div>
          <p class="small muted modeline">{MODE_TEXT[together ? 'interpolation' : cfg.mode] ?? ''}</p>
        {/if}
        {#if together}
          <div class="seg wide" role="radiogroup" aria-label="Circle run">
            <label title="Circles and diagonals at three feeds. Nothing written."><input type="radio" name="cmatch" value={false} bind:group={cfg.match} />Measure</label>
            <label title="Measure, then bring the leading axis' lag down to the other's: FF filter, FF %, position gain. Gains only lowered. Backup first."><input type="radio" name="cmatch" value={true} bind:group={cfg.match} />Match lags</label>
          </div>
          <p class="small muted">{cfg.match
            ? 'Measure pass, then the leading axis slowed to match: C01.15 FF filter, C01.14 FF %, C01.00 position gain. Gains only lowered. Verify pass.'
            : 'Creep passes, then circles and diagonals at three feeds. Contour error and lag per axis. Nothing written.'}</p>
        {:else}
          <div class="prof">
            {#if rtOn}
              <p class="small muted num">Ceilings from run {rt?.runId}</p>
            {:else}
              <p class="small muted num" title="Position gain and torque filter ceilings follow the speed gain ceiling. Margin 0.5 (6 dB) below the first gain that rings.">speed gain ≤ {ceiling} Hz · position gain ≤ {Math.round(ceiling * POS_PER_HZ)} rad/s · torque filter ≤ {Math.round(ceiling * FILTER_PER_HZ)} Hz</p>
              {#if ceiling > CEILING_HZ}<p class="small warn">Above {CEILING_HZ} Hz: listen for ringing after the run.</p>{/if}
            {/if}
          </div>
          <label class="check"><input type="checkbox" bind:checked={cfg.dryRun} disabled={propOn} /> Dry run: measure only, nothing written</label>
          {#if !propOn}
          <details class="adv">
            <summary>Advanced</summary>
            {#if algos.length}
              <label class="field algo"><span>Algorithm</span>
                <select class="input" bind:value={cfg.algorithm} disabled={algos.length < 2}>
                  {#each algos as a, i}<option value={i ? a.id : ''}>{a.name}</option>{/each}
                </select>
              </label>
              <p class="small muted">{(algos.find((a) => a.id === cfg.algorithm) ?? algos[0]).summary}</p>
            {/if}
            <div class="advgrid">
              <label class="field" title="Highest speed gain the run may reach. Position gain and torque filter ceilings follow it."><span>Speed gain ceiling, Hz</span><input class="input num" type="number" step="10" min="20" max="2000" bind:value={cfg.ceiling} placeholder={String(CEILING_HZ)} disabled={rtOn} /></label>
              <label class="field"><span>Margin</span><input class="input num" type="number" step="0.05" min="0.2" max="0.9" bind:value={cfg.margin} placeholder="0.5" /></label>
              <label class="field"><span>Baseline repeats</span><input class="input num" type="number" min="1" max="10" bind:value={cfg.repeats} placeholder="3" /></label>
              <label class="field"><span>Ms limit</span><input class="input num" type="number" step="0.1" min="1.1" max="5" bind:value={cfg.msMax} placeholder="report only" /></label>
              <label class="check"><input type="checkbox" bind:checked={cfg.noNotch} /> No notch</label>
              <label class="check"><input type="checkbox" bind:checked={cfg.noFf} /> No feedforward changes</label>
            </div>
          </details>
          {/if}
        {/if}

        <div class="plan">
        {#if blocker}
          <p class="blocker">{blocker}</p>
        {:else if together}
          {#if cPlan}
            <table class="data moves" aria-label="Swept area">
              <thead><tr><th>Axis</th><th class="r">Sweep from start</th></tr></thead>
              <tbody>
                {#each cPlan.axes as name}
                  {@const bx = cPlan.box[name]}
                  <tr>
                    <td class="nm">{name}</td>
                    <td class="r num">{num(bx?.[0], 2, true)} to {num(bx?.[1], 2, true)}<span class="unit">{cPlan.unit}</span></td>
                  </tr>
                {/each}
              </tbody>
            </table>
            <p class="note warn"><strong>Both axes move together: the tool sweeps an area, not a line.</strong> The whole box above must be clear.</p>
            <ul class="facts">
              <li>{cPlan.scored_moves ?? ''} scored moves at up to <span class="num">{num(cPlan.feed * Math.max(...cPlan.feed_factors), 1)}</span> {cPlan.unit}/s, about {duration(cPlan.duration_s)} of motion.</li>
            </ul>
            {#if cPlan.notes.length}
              <details class="steps-d">
                <summary>Moves reduced to fit ({cPlan.notes.length})</summary>
                <ul class="facts">{#each cPlan.notes as n}<li>{n}</li>{/each}</ul>
              </details>
            {/if}
            <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> At the machine, whole box clear, E&#8209;stop within reach.</label>
          {:else}
            <p class="muted">Calculating swept area</p>
          {/if}
        {:else}
          <table class="data moves" aria-label="Moves of this run">
            <thead><tr><th>Axis</th><th class="r">Test move</th><th class="r">Feed</th><th class="r">Window</th></tr></thead>
            <tbody>
              {#each plan as p}
                <tr>
                  <td class="nm">{p.name}</td>
                  <td class="r num">{p.stroke ? trim(p.stroke, 3) : 'auto'}<span class="unit">{unitLabel(p.unit)}</span>{#if p.cycles}<span class="unit">&times;{p.cycles}</span>{/if}</td>
                  <td class="r num">{p.feed ? trim(p.feed, 0) : 'auto'}<span class="unit">{unitLabel(p.unit)}/min</span></td>
                  <td class="r num">{num(p.travel[0], 1)} / {num(p.travel[1], 1, true)}<span class="unit">{unitLabel(p.unit)}</span></td>
                </tr>
              {/each}
            </tbody>
          </table>
          <ul class="facts">
            <li>{cfg.dryRun ? 'Dry run: nothing written to the drives.' : 'New gains written to the drives, backup first.'}</li>
            {#if cfg.mode === 'simultaneous' && plan.length > 1}<li><strong>{plan.map((p) => p.name).join(', ')} move at once: the tool sweeps a box.</strong> The whole box must be clear.</li>{/if}
            {#each plan.filter((p) => p.vertical) as p}<li><strong>{p.name} is vertical.</strong> Clear the space under the tool.{#if !cfg.dryRun} Each gain write switches the drive off for a moment: the brake holds {p.name}.{/if}</li>{/each}
            {#each plan.filter((p) => p.noLimit) as p}<li><strong>{p.name} has no limit input.</strong> The window is the only protection.</li>{/each}
          </ul>
          <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> At the machine, path clear, E&#8209;stop within reach.</label>
        {/if}
        {#if startError}<p class="note error">{startError}</p>{/if}
        </div>
        <button class="btn primary big" onclick={start} disabled={!!blocker || !atMachine || starting || (together && !cPlan)}>
          {starting ? 'Starting…' : 'Start run'}
        </button>
        <details class="steps-d">
          <summary>Run sequence</summary>
          <ol class="steps">
            {#each STEPS as [name, text]}<li><strong>{name}.</strong> {text}</li>{/each}
          </ol>
        </details>
      </section>
    </div>
    {/if}
  </div>
{/if}

<Dialog bind:open={undoOpen} title="Restore previous gains">
  <p>Writes the gains from before this run to {undoable.map(([a]) => a).join(', ')}. The tuned gains stay in the run record.</p>
  {#if undoError}<p class="note error">{undoError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (undoOpen = false)} disabled={undoing}>Back</button>
    <button class="btn primary" onclick={undo} disabled={undoing}>{undoing ? 'Restoring…' : 'Restore'}</button>
  {/snippet}
</Dialog>


<Dialog bind:open={factoryOpen} title="Write factory start to {factoryFor?.axis ?? ''}">
  {#if factoryFor}
    <table class="data">
      <thead><tr><th>Parameter</th><th class="r">On the drive</th><th class="r">Factory</th></tr></thead>
      <tbody>
        {#each Object.entries(factoryFor.factory) as [k, v]}
          <tr><td>{factoryFor.labels?.[k] ?? k}</td><td class="r num">{factoryFor.gains[k] == null ? '' : trim(factoryFor.gains[k], 4)}</td><td class="r num"><strong>{trim(v, 4)}</strong></td></tr>
        {/each}
      </tbody>
    </table>
    <p>Soft loop gains, feedforward off: the tuner climbs from here. Backup of the present gains saved first, ready as a set on Compare. Written with the drive off; stored in the drive's EEPROM.</p>
    {#if factoryFor.vertical}<p class="note warn"><strong>{factoryFor.axis} is vertical.</strong> Soft gains hold less against gravity: arm with the axis supported and watch it hold.</p>{/if}
  {/if}
  {#if factoryError}<p class="note error">{factoryError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (factoryOpen = false)}>Back</button>
    <button class="btn primary" onclick={writeFactory} disabled={factoryWorking}>{factoryWorking ? 'Writing…' : 'Write to drive'}</button>
  {/snippet}
</Dialog>

<style>
  .cfg { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(360px, 1fr); gap: 28px; align-items: start; max-width: 1500px; }
  :global(.dlg) .nm { font-size: 22px; font-weight: 600; line-height: 1; }
  .retune { border-left: 4px solid var(--blue); padding-left: 12px; }
  .retune ul { margin: 4px 0 10px; padding-left: 18px; display: grid; gap: 2px; }
  .retune p { margin: 4px 0; }
  .start { border-left-color: var(--amber); }
  .start .offer, .learned .offer { display: grid; grid-template-columns: 28px minmax(0, 1fr) auto auto; gap: 10px; align-items: center; padding: 4px 0; }
  .start .ax, .learned .ax { font-weight: 700; font-size: 20px; }
  .start .what, .learned .what { font-size: 14.5px; }
  .adv { border-top: 1px solid var(--rule); padding-top: 8px; }
  .adv summary { cursor: pointer; font-weight: 500; width: max-content; padding: 2px 0; color: var(--ink-2); }
  .algo { max-width: 260px; margin-top: 10px; }
  .advgrid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 14px; margin-top: 10px; align-items: end; }
  .setup { padding-top: 12px; }
  .setup .section-head h1 { font-size: 22px; }
  .ready {
    position: sticky; top: 0; display: grid; gap: 12px; padding: 18px 20px 16px;
    background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--ink); border-radius: var(--r);
  }
  .rhead { display: flex; align-items: baseline; gap: 12px; }
  .rhead h2 { font-size: 24px; line-height: 1.1; }
  .rhead .axes { font-size: 24px; font-weight: 700; }
  .seg.wide { display: flex; }
  .seg.wide > * { flex: 1; justify-content: center; text-align: center; }
  .seg.modes button { min-height: 44px; gap: 8px; font-size: 15.5px; padding: 0 8px; }
  .modeline { margin: -4px 0 0; }
  .prof { display: grid; gap: 6px; }
  .prof p { margin: 0; }
  .prof .warn { color: var(--amber); }
  .plan { display: grid; gap: 10px; padding-top: 10px; border-top: 1px solid var(--rule); }
  .blocker { color: var(--ink-2); font-size: 16px; }
  .ready ul { margin: 0; padding-left: 18px; display: grid; gap: 3px; color: var(--ink-2); font-size: 15px; }
  .moves .nm { font-size: 20px; font-weight: 600; line-height: 1; }
  .moves { font-size: 14px; }
  @media (max-width: 1100px) { .moves :global(th), .moves :global(td) { padding-left: 3px; padding-right: 3px; } .moves { font-size: 13px; } }
  .ready .btn.big { height: 52px; font-size: 20px; }
  .steps-d summary { cursor: pointer; color: var(--blue); width: max-content; }
  .steps { margin: 8px 0; padding-left: 22px; display: grid; gap: 5px; font-size: 15px; }
  .steps li::marker { font-family: var(--num); font-size: 13px; color: var(--ink-3); }
  .heroes { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 10px; }
  .hero {
    display: grid; grid-template-columns: auto 1fr; gap: 16px; align-items: center; padding: 14px 18px;
    background: var(--well); border: 1px solid var(--ink-2); border-left: 8px solid var(--ink-3); border-radius: var(--r);
  }
  .hero.ok { border-left-color: var(--green); }
  .hero.warn { border-left-color: var(--amber-fill); }
  .hero.bad { border-left-color: var(--stop); }
  .hero .ax { font-size: 54px; font-weight: 700; line-height: 0.9; }
  .hero .big { font-size: 30px; font-weight: 700; line-height: 1.05; }
  .hero.ok .big { color: var(--green); }
  .hero p { color: var(--ink-2); font-size: 15.5px; margin-top: 2px; }
  details.summary > summary { cursor: pointer; display: flex; align-items: center; gap: 8px; list-style: none; }
  details.summary > summary::before { content: ''; border-left: 7px solid var(--blue); border-top: 5px solid transparent; border-bottom: 5px solid transparent; }
  details.summary[open] > summary::before { transform: rotate(90deg); }
  details.summary > summary h2 { margin: 0; font-size: 17px; color: var(--blue); font-weight: 500; }
  details.summary[open] > summary { margin-bottom: 10px; }
  .facts { margin: 0; padding-left: 18px; display: grid; gap: 4px; }
  .agree { font-weight: 600; padding: 8px 10px; background: var(--amber-wash); border-left: 4px solid var(--amber-fill); }

  .run { display: grid; gap: 10px; align-content: start; padding-top: 12px; }
  .runhead { display: flex; align-items: center; gap: 20px; min-height: 64px; }
  .title { flex: 1; min-width: 0; }
  .title h1 { display: flex; align-items: center; gap: 12px; }
  .tag.big { height: 28px; font-size: 16px; padding: 0 10px; }
  .now { color: var(--ink-2); margin-top: 2px; font-size: 16px; }
  .now strong { color: var(--ink); font-weight: 600; }
  .clock { display: flex; gap: 18px; margin: 0; }
  .clock dt { font-size: 13.5px; color: var(--ink-3); }
  .clock dd { margin: 0; font-size: 16px; white-space: nowrap; }
  .cancel {
    flex: none; width: 250px; height: 64px; border: 0; border-radius: var(--r); cursor: pointer;
    background: var(--stop); color: #fff; display: grid; align-content: center; justify-items: center; gap: 1px;
    box-shadow: inset 0 -4px 0 var(--stop-deep);
  }
  .cancel span { font-size: 24px; font-weight: 700; line-height: 1; }
  .cancel small { font-size: 13.5px; opacity: 0.9; }
  .cancel:hover { background: var(--stop-deep); }
  .cancel:disabled { opacity: 0.6; cursor: wait; }
  .cancel:focus-visible { box-shadow: var(--focus); }
  .done-acts { display: flex; gap: 8px; }
  .done-acts a { text-decoration: none; }

  .timeline { display: grid; gap: 4px; }
  .tl { display: grid; grid-template-columns: 26px 1fr; align-items: center; gap: 6px; }
  .tl .ax { font-size: 22px; font-weight: 600; line-height: 1; }
  /* flex, not equal grid columns: a longer name gets a wider chevron instead of being cut */
  .tl ol { list-style: none; margin: 0; padding: 0; display: flex; gap: 3px; min-width: 0; }
  .tl li {
    flex: 1 1 auto; min-width: 0;
    height: 26px; display: flex; align-items: center; justify-content: center; gap: 6px; padding: 0 4px;
    font-size: 14px; font-weight: 500; white-space: nowrap; overflow: hidden;
    border: 1px solid var(--edge); color: var(--ink-3); background: transparent;
    clip-path: polygon(0 0, calc(100% - 8px) 0, 100% 50%, calc(100% - 8px) 100%, 0 100%, 8px 50%);
  }
  .tl li:first-child { clip-path: polygon(0 0, calc(100% - 8px) 0, 100% 50%, calc(100% - 8px) 100%, 0 100%); }
  .tl .ph { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .tl li .num { flex: none; }
  @media (max-width: 1500px) { .tl li { font-size: 13px; padding: 0 9px 0 11px; } }
  @media (max-width: 1100px) { .tl li { font-size: 12px; padding: 0 9px 0 10px; justify-content: flex-start; } }
  .tl li.todo { background: var(--panel-raised); }
  .tl li.done { background: var(--ink); border-color: var(--ink); color: #fff; }
  .tl li.now { background: var(--blue); border-color: var(--blue); color: #fff; font-weight: 600; }
  .tl li.skip { background: repeating-linear-gradient(135deg, transparent 0 5px, rgba(0, 0, 0, 0.07) 5px 10px); color: var(--ink-3); }
  .tl li .num { font-size: 12px; }

  .summary { margin-top: 2px; }
  .log.short { height: 220px; }
  .log { height: 100%; overflow: auto; background: var(--well); border: 1px solid var(--edge); border-radius: var(--r); padding: 6px 10px; font-size: 14.5px; }
  .ln { display: grid; grid-template-columns: 92px minmax(12px, auto) 1fr; gap: 8px; padding: 1px 0; line-height: 1.35; font-size: 12.5px; color: var(--ink-2); }
  .ln .t { color: var(--ink-3); }
  .ln strong { font-weight: 600; color: var(--ink); }
  .ln .tx { white-space: pre-wrap; }
  .ln.warn { color: var(--amber); font-weight: 500; }
  .ln.error { color: var(--stop-deep); font-weight: 600; }

  .run { --plot-h: clamp(170px, calc((100vh - 424px) / 2), 340px); }

  @media (max-width: 1500px) {
    .cfg { grid-template-columns: minmax(0, 1.25fr) minmax(320px, 1fr); gap: 20px; }
    .cancel { width: 210px; height: 58px; }
    .tl li { font-size: 13px; }
  }
</style>
