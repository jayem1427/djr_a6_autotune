<script lang="ts">
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { compareState, tuneCfg as cfg } from '../lib/draft.svelte';
  import { retune } from '../lib/feedback.svelte';
  import { PHASES, PHASE_SHORT, PHASE_TEXT, STATUS_TEXT, clock, duration, errUnit, num, say, splitSide, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import RunCharts from '../components/RunCharts.svelte';
  import SummaryTable from '../components/SummaryTable.svelte';
  import ContourView from '../components/ContourView.svelte';
  import type { ContourPlan } from '../lib/types';

  const _props: { arg?: string } = $props();

  const PROFILES = [
    { id: 'conservative', name: 'Conservative', say: 'Most margin. Start here.', speed: 120, pos: 250, step: 1.15, margin: 0.5, db: '6 dB' },
    { id: 'balanced', name: 'Balanced', say: 'Stiffer. Listen afterwards.', speed: 200, pos: 400, step: 1.25, margin: 0.55, db: '5 dB' },
    { id: 'aggressive', name: 'Aggressive', say: 'Closest to the edge.', speed: 400, pos: 800, step: 1.4, margin: 0.65, db: '3.7 dB' },
  ] as const;

  const STEPS: [string, string][] = [
    ['Preflight', 'Checks the drive mode and that the stroke fits. Saves a backup of every parameter.'],
    ['Baseline', 'One warm-up move, then three scored moves with the gains as they are.'],
    ['Speed feedforward', 'Brings speed feedforward up until the axis no longer trails the command at steady speed. Switches it on if the drive has it off.'],
    ['Speed gain', 'Raises the speed loop gain step by step until the axis rings, then settles at the margin below that.'],
    ['Notch', 'If the ringing step shows a clear resonance, puts a notch filter on it and tries again.'],
    ['Position gain', 'Same ladder for the position loop.'],
    ['Integral', 'Tightens the speed integral while it helps.'],
    ['Feedforward', 'Trims speed feedforward and its filter against the final gains, so the axis does not run past the target. Adjusts torque feedforward only if the drive already has it switched on.'],
    ['Verify', 'Measures the final gains and one second at standstill. Backs off or reverts if it is not clean.'],
  ];

  let algos = $state<{ id: string; name: string; summary: string }[]>([]);
  api.algorithms().then((a) => (algos = a)).catch(() => {});
  let atMachine = $state(false);
  let startError = $state('');
  let armWarn = $state('');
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
    const key = `${cfg.axes.join(',')}|${cfg.mode}|${cfg.profile}|${cfg.dryRun}|${live.tune?.runId ?? ''}|${live.stopLatched}|${rt?.runId ?? ''}|${prop?.id ?? ''}`;
    if (key !== agreedFor) { agreedFor = key; atMachine = false; startError = ''; }
  });
  // A re-tune asked for on a finished run: its axis and profile are chosen
  // here, its limits are listed, and Start works as it always does.
  // One asked for over MCP comes the same way, and is started by its id: what
  // runs is what the server holds, not what this page has.
  const prop = $derived(live.proposal);
  const rt = $derived(retune.pending ?? (prop?.kind === 'retune' && prop.limits && prop.run_id
    ? { runId: prop.run_id, axis: prop.axis, limits: prop.limits } : null));
  const rtProp = $derived(!retune.pending && prop?.kind === 'retune' ? prop : null);
  // The limits were worked out against the parent run's profile: keep it.
  const rtAxis = $derived(!!rt && cfg.axes.length === 1 && cfg.axes[0] === rt.axis);
  const rtOn = $derived(rtAxis && !!rt && cfg.profile === rt.limits.profile);
  let rtSeen: unknown = null;
  $effect(() => {
    if (!rt || rt === rtSeen || !live.connected || !live.axis(rt.axis)) return;
    rtSeen = rt;
    cfg.axes = [rt.axis];
    cfg.profile = rt.limits.profile;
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
      restored = `${axis}: backup ${label || backup_id} restored.`;
      await live.loadProposal();
    } catch (e) { const m = msg(e); await live.loadProposal(); propError = m; } finally { restoring = false; atRestore = false; }
  }
  let armBusy = $state<Record<string, boolean>>({});
  let armError = $state<Record<string, string>>({});
  async function disarm(name: string) {
    armBusy = { ...armBusy, [name]: true };
    try { await api.disarm(name); armError = { ...armError, [name]: '' }; }
    catch (e) { armError = { ...armError, [name]: msg(e) }; } finally { armBusy = { ...armBusy, [name]: false }; }
  }

  // The finished run in plain words, one headline per axis.
  function headline(axis: string, sm: any, dry: boolean): { big: string; line: string; cls: string } {
    const b = splitSide(sm.before).metrics.ferr_rms, a = splitSide(sm.after).metrics.ferr_rms;
    const eu = errUnit(live.unitOf(axis));
    const ratio = b && a ? b / a : NaN;
    const span = b !== undefined && a !== undefined ? `Following error ${trim(b * 1000, 1)} to ${trim(a * 1000, 1)} ${eu} RMS` : '';
    const times = Number.isFinite(ratio) && ratio >= 1.05 ? `${trim(ratio, ratio >= 10 ? 0 : 1)}× closer` : '';
    switch (sm.status) {
      case 'improved': return { big: times || 'Improved', line: dry ? `${span}, if these gains were written` : span, cls: 'ok' };
      case 'margin_limited': return { big: 'Set to a safe margin', line: 'It was already near its limit, so the gains were moved back to the margin. ' + span, cls: 'warn' };
      case 'no_change': return { big: 'Already well tuned', line: 'No step was clearly better, so the gains were left as they were.', cls: 'info' };
      case 'failed': return { big: 'Put back as it was', line: 'The final check was not clean, so the original gains were restored.', cls: 'bad' };
      case 'cancelled': return { big: 'Cancelled', line: 'The original gains were restored.', cls: 'warn' };
      default: return { big: STATUS_TEXT[sm.status ?? ''] ?? (times || 'Finished'), line: span, cls: 'info' };
    }
  }
  const undoable = $derived.by(() => {
    const f = live.tune?.finished;
    if (!f || live.tune?.request?.dry_run) return [] as [string, string][];
    return Object.entries<any>(f.summary)
      .filter(([, v]) => v?.backup_before && (v.status === 'improved' || v.status === 'margin_limited'))
      .map(([k, v]) => [k, v.backup_before] as [string, string]);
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
  const blocker = $derived(
    !live.connected ? 'Connect to a bus first.'
      : live.stopLatched ? 'A stop is latched. Clear it first.'
      : !live.axes.some((a) => a.tunable !== false) ? 'None of these drives has a gain map, so there is nothing to tune. They can still be jogged and monitored.'
      : !cfg.axes.length ? 'Choose the axes to tune.'
      : together && cPlanError ? cPlanError
      : '',
  );

  const plan = $derived(cfg.axes.map((name) => {
    const s = setupOf(name);
    const a = live.axis(name);
    const stroke = s?.stimulus?.stroke;
    const travel = a?.travel ?? [-(s?.travel_neg ?? 0), s?.travel_pos ?? 0];
    return {
      name, unit: s?.unit ?? 'mm', stroke, feed: s?.stimulus?.feed, cycles: s?.stimulus?.cycles, travel,
      vertical: !!s?.vertical, short: stroke !== undefined && stroke > travel[1],
      noLimit: !!s && !s.limit_inputs.length,
    };
  }));

  const toArm = $derived.by(() => { live.status; return cfg.axes.filter((n) => !live.axis(n)?.armed); });

  // Start arms the chosen axes that are not armed yet, then starts the run.
  // If either step is refused, the axes this press armed are disarmed again.
  async function start() {
    starting = true; startError = ''; armWarn = '';
    const armedHere: string[] = [];
    try {
      picked = null;
      for (const name of cfg.axes) {
        if (live.axis(name)?.armed) continue;
        const r = await api.arm(name);
        armedHere.push(name);
        if (r?.warning) armWarn = `${name}: ${r.warning}`;
      }
      if (propOn && rtProp) await api.acceptProposal(rtProp.id, atMachine);
      else {
        const req = cfg.request();
        if (rt && rtOn) { req.options = { ...req.options, ...rt.limits.options }; req.parent_run = rt.runId; }
        await api.tune(req, atMachine);
      }
      if (rtOn) retune.pending = null;
      atMachine = false;
    } catch (e) {
      startError = msg(e);
      for (const name of armedHere) { try { await api.disarm(name); } catch { /* reported by the axis row */ } }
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

  const elapsed = $derived(run ? ((run.finished ? run.finishedWall : now) - run.startedWall) / 1000 : 0);
  const active = $derived(live.status?.tune.axis ?? '');
  const statusClass = (s?: string) => (s === 'improved' ? 'ok' : s === 'failed' ? 'bad' : s === 'margin_limited' || s === 'cancelled' ? 'warn' : 'info');
</script>

{#if run}
  <div class="page run">
    <div class="runhead">
      <div class="title">
        {#if running}
          <h1>{runContour ? `Measuring ${runAxes.join(' and ')} together` : `Tuning ${runAxes.join(', ')}`}</h1>
          <p class="now">
            {#if runContour && run.progress[pairKey]}
              <strong>{pairKey}{run.progress[pairKey].of ? `, move ${run.progress[pairKey].step} of ${run.progress[pairKey].of}` : ''}.</strong> {say(run.progress[pairKey].message)}
            {:else if active && run.progress[active]}
              <strong>{active}, {PHASE_TEXT[run.progress[active].phase]?.toLowerCase() ?? run.progress[active].phase}.</strong> {say(run.progress[active].message)}
            {:else if run.history === 'loading'}Reading the run so far.{:else}Starting.{/if}
          </p>
        {:else}
          <h1>Run finished <span class="tag big {statusClass(run.finished?.status)}">{STATUS_TEXT[run.finished?.status ?? ''] ?? run.finished?.status}</span></h1>
          <p class="now">
            {#if undone === run.runId}The gains from before the run are back on the drives.
            {:else if run.finished?.status === 'dry_run' || runContour}Nothing was written to the drives.
            {:else if run.finished?.status === 'cancelled' || run.finished?.status === 'failed'}The gains from before the run are back on the drives.
            {:else}The new gains are stored on the drives.{/if}
            {#if run.finished?.error}<br />{run.finished.error}{/if}
          </p>
        {/if}
      </div>
      <dl class="clock">
        <div><dt>Elapsed</dt><dd class="num">{duration(elapsed)}</dd></div>
        {#if running && run.estimate}<div><dt>Estimate</dt><dd class="num">{duration(run.estimate)}</dd></div>{/if}
        {#if run.request && runContour}<div><dt>Mode</dt><dd>measure only</dd></div>
        {:else if run.request}<div><dt>Profile</dt><dd>{run.request.profile}{run.request.dry_run ? ', dry run' : ''}</dd></div>{/if}
      </dl>
      {#if running}
        <button class="cancel" onclick={cancel} disabled={cancelling}>
          <span>Cancel run</span>
          <small>{runContour ? 'stops the move, both axes hold' : 'stops the move, restores the gains'}</small>
        </button>
      {:else}
        <div class="done-acts">
          {#if undoable.length && undone !== run.runId}
            <button class="btn" onclick={() => { undoError = ''; undoOpen = true; }}>Undo</button>
            <a class="btn" href="#/compare" onclick={() => compareState.preset(undoable[0][0], [undoable[0][1], 'current'])}
              title="Play the same move on the old gains and the new ones, back to back">Compare with before</a>
          {/if}
          <a class="btn" href="#/runs/{encodeURIComponent(run.runId)}">Open the run record</a>
          <button class="btn primary" onclick={() => live.dismissTune()}>Done</button>
        </div>
      {/if}
    </div>
    {#if cancelError}<p class="note error">{cancelError}</p>{/if}
    {#if prop && !running}
      <p class="note">Proposed via MCP: {prop.kind === 'restore' ? `restore a backup on ${prop.axis}` : `re-tune ${prop.axis} below step ${prop.limits?.step}`}. <button class="btn sm" onclick={() => live.dismissTune()}>Show</button></p>
    {/if}
    {#if run.history === 'partial' && running}
      <p class="note">Earlier steps of this run could not be read back. The whole run will be under History when it finishes.</p>
    {/if}

    {#if runContour}
      <section class="section">
        <div class="section-head"><h2>Path from above</h2><span class="muted small">measure only, nothing is written</span></div>
        <ContourView results={run.contour} report={run.finished?.summary?.[pairKey]?.contour ?? null} axes={runAxes} unit={live.unitOf(runAxes[0] ?? '')} />
      </section>
      <section class="section">
        <h2>Event log</h2>
        <div class="log short" bind:this={logEl} role="log" aria-label="Run events">
          {#each lines as l}
            <div class="ln {l.level}"><span class="num t">{clock(l.wall)}</span><span>{say(l.message)}</span></div>
          {:else}
            <p class="muted small">Waiting for the first event.</p>
          {/each}
        </div>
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
        <summary><h2>Every gain and measurement, before and after</h2></summary>
        <SummaryTable summary={run.finished.summary} unitOf={(a) => live.unitOf(a)} order={runAxes} />
      </details>
    {/if}

    <RunCharts measurements={run.measurements} axes={runAxes} unitOf={(a) => live.unitOf(a)} bind:picked asideTitle="Event log" runId={run.history !== 'loading' ? run.runId : ''} liveAxis={running ? (active || runAxes[0] || '') : ''}>
      {#snippet aside()}
        <div class="log" bind:this={logEl} role="log" aria-label="Run events">
          {#each lines as l}
            <div class="ln {l.level}"><span class="num t">{clock(l.wall)}</span><span>{say(l.message)}</span></div>
          {:else}
            <p class="muted small">Waiting for the first event.</p>
          {/each}
        </div>
      {/snippet}
    </RunCharts>
    {/if}
  </div>
{:else}
  <div class="page">
    <div class="page-head">
      <h1>Tune</h1>
    </div>
    {#if !live.connected}
      <div class="empty"><p>Connect to the drives first.</p><a class="btn primary" href="#/connect">Go to Connect</a></div>
    {:else}
    <div class="cfg">
      <div class="stack">
        {#if prop?.kind === 'restore'}
          <section class="section retune">
            <div class="section-head">
              <h2>Proposed: restore a backup on {prop.axis}</h2>
              <span class="muted small">via MCP, expires <span class="num">{clock(prop.until ?? 0)}</span></span>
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
            <label class="check"><input type="checkbox" bind:checked={atRestore} disabled={restoring} /> I am at the machine, and I can reach the E&#8209;stop.</label>
            <button class="btn primary sm" onclick={restoreProposed} disabled={!atRestore || restoring}>{restoring ? 'Restoring…' : 'Restore'}</button>
            <button class="btn sm quiet" onclick={refuse} disabled={restoring}>Refuse</button>
          </section>
        {/if}
        {#if propError}<p class="note error">{propError}</p>{/if}
        {#if restored}<p class="note">{restored}</p>{/if}
        {#if rt}
          <section class="section retune">
            <div class="section-head">
              <h2>{rtProp ? 'Proposed: re-tune' : 'Re-tune'} {rt.axis} below step {rt.limits.step}</h2>
              <span class="muted small">of run <a class="num" href="#/runs/{encodeURIComponent(rt.runId)}">{rt.runId}</a>{#if rtProp}, via MCP, expires <span class="num">{clock(rtProp.until ?? 0)}</span>{/if}</span>
            </div>
            {#if rtOn}
              <p>This run keeps to these limits. Everything else is an ordinary tune.</p>
              <ul>
                {#each rt.limits.reasons as r}<li>{r.text}</li>{/each}
                {#each rt.limits.notes as n}<li>{n}</li>{/each}
                {#each rt.limits.warnings ?? [] as w}<li><strong>{w}</strong></li>{/each}
                {#if rt.limits.preview}<li>{rt.limits.preview.text}</li>{/if}
              </ul>
            {:else if rtAxis}
              <p>The limits are for the {rt.limits.profile} profile. With another profile they are not used.</p>
            {:else}
              <p>The limits are for {rt.axis} tuned alone. With the axes chosen now they are not used.</p>
            {/if}
            {#if rtProp}<button class="btn sm quiet" onclick={refuse}>Refuse</button>
            {:else}<button class="btn sm quiet" onclick={() => (retune.pending = null)}>Drop the limits</button>{/if}
          </section>
        {/if}
        <section class="section">
          <h2>Which axes</h2>
          <div class="axl">
            {#each live.axes as a (a.name)}
              {@const s = setupOf(a.name)}
              {@const u = unitLabel(s?.unit)}
              {@const fixed = a.tunable === false}
              {@const on = cfg.axes.includes(a.name)}
              <div class="axrow" class:on class:off={fixed}>
                <input type="checkbox" class="ck" checked={on} disabled={fixed} onchange={() => toggle(a.name)} aria-label="Tune {a.name}" />
                <span class="nm">{a.name}</span>
                <div class="what">
                  {#if fixed}
                    <span>This drive has no gain map, so there is nothing to tune. It can still be jogged and watched.</span>
                  {:else}
                    <span class="num">{s?.stimulus?.stroke ? `${trim(s.stimulus.stroke, 3)} ${u} test move` : 'automatic test move'}</span>
                    {#if showDrive && a.profile_name}<span class="drv">{a.profile_name}</span>{/if}
                  {/if}
                  {#if armError[a.name]}<span class="err">{armError[a.name]}</span>{/if}
                </div>
                {#if fixed}
                  <span class="tag">jog only</span>
                {:else if a.armed}
                  <span class="tag ok">armed</span>
                  <button class="btn sm quiet" onclick={() => disarm(a.name)} disabled={armBusy[a.name] || a.busy}>Disarm</button>
                {:else if on}
                  <span class="tag">armed at start</span>
                {/if}
              </div>
            {/each}
          </div>
          <p class="small muted">Where an axis sits at Start is its zero. <a href="#/jog">Jog it</a> first if it sits near an end.</p>
          {#if cfg.axes.length > 1}
            <div class="how">
              <div class="seg" role="group" aria-label="Several axes">
                <button aria-pressed={cfg.mode === 'sequential'} onclick={() => (cfg.mode = 'sequential')} title="Each axis is tuned in turn while the others hold still">One at a time</button>
                <button aria-pressed={cfg.mode === 'simultaneous'} onclick={() => (cfg.mode = 'simultaneous')} title="All move in the same step, so a change on one that upsets another shows up">All together</button>
                {#if pairable}
                  <button aria-pressed={cfg.mode === 'interpolation'} onclick={() => (cfg.mode = 'interpolation')} title="Both axes trace lines and circles at once and the path error is measured. No gain is changed.">Two axes together (measure only)</button>
                {/if}
              </div>
            </div>
          {/if}
        </section>

        {#if together}
        <section class="section">
          <h2>What this run does</h2>
          <p>Both axes trace diagonals and circles at once, slow creep passes first, then three feeds. It measures how far the tool strays from the commanded path and which axis trails the other. It changes no gain and writes nothing to the drives.</p>
          <p class="small muted">Run it only after each axis has had a tune on its own.</p>
        </section>
        {:else}
        <section class="section">
          <h2>How far to push</h2>
          <div class="profs" role="radiogroup" aria-label="Profile">
            {#each PROFILES as p}
              <label class="prof" class:on={cfg.profile === p.id}>
                <input type="radio" name="profile" value={p.id} bind:group={cfg.profile} disabled={rtAxis && rt?.limits.profile !== p.id} />
                <strong>{p.name}{#if p.id === 'conservative'}<span class="rec">recommended</span>{/if}</strong>
                <span>{p.say}</span>
              </label>
            {/each}
          </div>
          <label class="check"><input type="checkbox" bind:checked={cfg.dryRun} disabled={propOn} /> Dry run: move and measure, but change nothing on the drives</label>
          {#if !propOn}
          <details class="adv">
            <summary>Advanced</summary>
            <table class="data prof-nums" aria-label="What each profile means">
              <thead><tr><th>Profile</th><th class="r">Speed gain cap</th><th class="r">Position gain cap</th><th class="r">Step</th><th class="r">Settles at</th></tr></thead>
              <tbody>
                {#each PROFILES as p}
                  <tr aria-selected={cfg.profile === p.id}>
                    <td>{p.name}</td>
                    <td class="r num">{p.speed}<span class="unit">Hz</span></td>
                    <td class="r num">{p.pos}<span class="unit">rad/s</span></td>
                    <td class="r num">&times;{p.step}</td>
                    <td class="r"><span class="num">{p.margin}</span> &times; the ringing gain <span class="muted">({p.db})</span></td>
                  </tr>
                {/each}
              </tbody>
            </table>
            {#if algos.length}
              <label class="field algo"><span>Algorithm</span>
                <select class="input" bind:value={cfg.algorithm} disabled={algos.length < 2}>
                  {#each algos as a, i}<option value={i ? a.id : ''}>{a.name}</option>{/each}
                </select>
              </label>
              <p class="small muted">{(algos.find((a) => a.id === cfg.algorithm) ?? algos[0]).summary}
                {#if algos.length < 2}It is the only one so far. Results from different algorithms are judged on the Compare screen.{/if}</p>
            {/if}
            <div class="advgrid">
              <label class="field"><span>Margin override</span><input class="input num" type="number" step="0.05" min="0.2" max="0.9" bind:value={cfg.margin} placeholder="profile" /></label>
              <label class="field"><span>Baseline repeats</span><input class="input num" type="number" min="1" max="10" bind:value={cfg.repeats} placeholder="3" /></label>
              <label class="field"><span>Reject steps with Ms above</span><input class="input num" type="number" step="0.1" min="1.1" max="5" bind:value={cfg.msMax} placeholder="report only" /></label>
              <label class="check"><input type="checkbox" bind:checked={cfg.noNotch} /> Never place a notch</label>
              <label class="check"><input type="checkbox" bind:checked={cfg.noFf} /> Leave feedforward alone</label>
            </div>
          </details>
          {/if}
        </section>
        {/if}
      </div>

      <section class="ready">
        <h2>{blocker ? 'Not ready yet' : together ? `Ready to measure ${cfg.axes.join(' and ')} together` : cfg.axes.length === 1 ? `Ready to tune ${cfg.axes[0]}` : `Ready to tune ${cfg.axes.join(', ')}`}</h2>
        {#if blocker}
          <p>{blocker}</p>
        {:else if together}
          {#if cPlan}
            <table class="data moves" aria-label="The area each axis sweeps">
              <thead><tr><th>Axis</th><th class="r">Sweeps from the start point</th></tr></thead>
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
            <p class="note warn"><strong>Both axes move at once, so the tool sweeps an area, not a line.</strong> Clear the whole box above.</p>
            <ul class="facts">
              <li>Measure only: nothing is written to the drives.</li>
              <li>{cPlan.scored_moves ?? ''} scored moves at up to <span class="num">{num(cPlan.feed * Math.max(...cPlan.feed_factors), 1)}</span> {cPlan.unit}/s, about {duration(cPlan.duration_s)} of motion.</li>
            </ul>
            {#if cPlan.notes.length}
              <details class="steps-d">
                <summary>Moves made smaller or slower to fit ({cPlan.notes.length})</summary>
                <ul class="facts">{#each cPlan.notes as n}<li>{n}</li>{/each}</ul>
              </details>
            {/if}
          {:else}
            <p class="muted">Working out the area the two axes sweep.</p>
          {/if}
          <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> I am at the machine, the whole box is clear, and I can reach the E&#8209;stop.</label>
          {#if armWarn}<p class="note warn">{armWarn}</p>{/if}
          {#if startError}<p class="note error">{startError}</p>{/if}
        {:else}
          <table class="data moves" aria-label="The moves of this run">
            <thead><tr><th>Axis</th><th class="r">Test move</th><th class="r">Feed</th><th class="r">Never leaves</th></tr></thead>
            <tbody>
              {#each plan as p}
                <tr>
                  <td class="nm">{p.name}</td>
                  <td class="r num">{p.stroke ? '+' + trim(p.stroke, 3) : 'auto'}<span class="unit">{unitLabel(p.unit)}</span>{#if p.cycles}<span class="unit">&times;</span>{p.cycles}{/if}</td>
                  <td class="r num">{p.feed ? trim(p.feed, 0) : 'auto'}<span class="unit">{unitLabel(p.unit)}/min</span></td>
                  <td class="r num">{num(p.travel[0], 1)} to {num(p.travel[1], 1, true)}<span class="unit">{unitLabel(p.unit)}</span></td>
                </tr>
              {/each}
            </tbody>
          </table>
          <ul class="facts">
            <li>{cfg.dryRun ? 'Dry run: nothing is written to the drives.' : 'New gains are written to the drives. A backup is saved first.'}</li>
            {#each plan.filter((p) => p.vertical) as p}<li><strong>{p.name} is vertical.</strong> Make sure nothing is under the tool.</li>{/each}
            {#each plan.filter((p) => p.short) as p}<li><strong>{p.name}: the stroke is longer than its positive travel.</strong> The engine shortens it or refuses.</li>{/each}
            {#each plan.filter((p) => p.noLimit) as p}<li><strong>{p.name} has no limit input.</strong> Only the travel window protects it.</li>{/each}
          </ul>
          <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> I am at the machine, the path is clear, and I can reach the E&#8209;stop.</label>
          {#if armWarn}<p class="note warn">{armWarn}</p>{/if}
          {#if startError}<p class="note error">{startError}</p>{/if}
        {/if}
        <button class="btn primary big" onclick={start} disabled={!!blocker || !atMachine || starting || (together && !cPlan)}>
          {starting ? 'Starting…' : together ? 'Start: both axes move together now' : cfg.axes.length > 1 ? 'Start: the axes move now' : cfg.axes.length ? `Start: ${cfg.axes[0]} moves now` : 'Start'}
        </button>
        <details class="steps-d">
          <summary>What happens during a run</summary>
          <ol class="steps">
            {#each STEPS as [name, text]}<li><strong>{name}.</strong> {text}</li>{/each}
          </ol>
        </details>
      </section>
    </div>
    {/if}
  </div>
{/if}

<Dialog bind:open={undoOpen} title="Put the old gains back?">
  <p>The gains from before this run are written back to {undoable.map(([a]) => a).join(', ')}. The tuned gains stay in the run record.</p>
  {#if undoError}<p class="note error">{undoError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (undoOpen = false)} disabled={undoing}>Back</button>
    <button class="btn primary" onclick={undo} disabled={undoing}>{undoing ? 'Restoring…' : 'Put the old gains back'}</button>
  {/snippet}
</Dialog>


<style>
  .cfg { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(340px, 1fr); gap: 28px; align-items: start; }
  :global(.dlg) .nm { font-size: 22px; font-weight: 600; line-height: 1; }
  .retune { border-left: 4px solid var(--blue); padding-left: 12px; }
  .retune ul { margin: 4px 0 10px; padding-left: 18px; display: grid; gap: 2px; }
  .retune p { margin: 4px 0; }
  .axl { display: grid; gap: 6px; margin-bottom: 8px; }
  .axrow {
    display: grid; grid-template-columns: 22px 34px minmax(0, 1fr) auto auto; align-items: center; gap: 10px;
    padding: 9px 12px; min-height: 58px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised);
  }
  .axrow.on { border-color: var(--ink); background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .axrow.off { color: var(--ink-3); }
  .axrow .nm { font-size: 28px; font-weight: 600; line-height: 1; }
  .axrow .what { display: grid; gap: 1px; min-width: 0; font-size: 15px; color: var(--ink-2); }
  .axrow .what .num { font-size: 13px; }
  .axrow .drv { font-size: 13.5px; color: var(--ink-3); }
  .axrow .err { color: var(--stop-deep); font-weight: 500; }
  .ck { width: 20px; height: 20px; accent-color: var(--blue); display: block; }
  .how { display: flex; gap: 14px; align-items: center; margin-top: 12px; }
  .profs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-bottom: 12px; }
  .prof {
    display: grid; gap: 4px; align-content: start; padding: 11px 12px 12px; cursor: pointer; position: relative;
    border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised);
  }
  .prof:hover { border-color: var(--ink-3); }
  .prof.on { border-color: var(--ink); background: var(--well); box-shadow: inset 0 4px 0 var(--blue); }
  .prof input { position: absolute; opacity: 0; pointer-events: none; }
  .prof:has(input:focus-visible) { box-shadow: var(--focus); }
  .prof strong { font-size: 18px; font-weight: 600; display: flex; align-items: baseline; gap: 8px; }
  .prof .rec { font-size: 12.5px; font-weight: 600; color: var(--green); text-transform: uppercase; letter-spacing: 0.04em; }
  .prof span { font-size: 15px; color: var(--ink-2); line-height: 1.3; }
  .adv { margin-top: 8px; border-top: 1px solid var(--rule); padding-top: 8px; }
  .adv summary { cursor: pointer; font-weight: 500; width: max-content; padding: 2px 4px; color: var(--ink-2); }
  .prof-nums { margin-top: 6px; }
  .algo { max-width: 260px; margin-top: 10px; }
  .prof-nums tr[aria-selected='true'] td { font-weight: 600; background: var(--well); }
  .advgrid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 14px; margin-top: 10px; align-items: end; }
  .ready {
    position: sticky; top: 12px; display: grid; gap: 12px; padding: 18px 20px 16px;
    background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--ink); border-radius: var(--r);
  }
  .ready h2 { font-size: 24px; line-height: 1.1; }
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
  .ln { display: grid; grid-template-columns: 62px 1fr; gap: 8px; padding: 1px 0; line-height: 1.3; }
  .ln .t { font-size: 12px; color: var(--ink-3); padding-top: 2px; }
  .ln.step { color: var(--ink); }
  .ln.info, .ln.meas { color: var(--ink-2); }
  .ln.warn { color: var(--amber); font-weight: 500; }
  .ln.error { color: var(--stop-deep); font-weight: 600; }

  .run { --plot-h: clamp(170px, calc((100vh - 424px) / 2), 340px); }

  @media (max-width: 1500px) {
    .cfg { grid-template-columns: minmax(0, 1.7fr) minmax(280px, 1fr); gap: 20px; }
    .cancel { width: 210px; height: 58px; }
    .tl li { font-size: 13px; }
  }
</style>
