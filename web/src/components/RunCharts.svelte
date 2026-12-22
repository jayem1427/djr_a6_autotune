<script lang="ts">
  // The measurement views shared by a live run and a stored one: gain ladder,
  // the selected move's trace, its spectrum, and a fourth cell the caller fills.
  import type { Snippet } from 'svelte';
  import LadderPlot from './LadderPlot.svelte';
  import TracePlot from './TracePlot.svelte';
  import SpectrumPlot from './SpectrumPlot.svelte';
  import LiveScope from './LiveScope.svelte';
  import { live } from '../lib/live.svelte';
  import { unitLabel } from '../lib/fmt';
  import { PHASE_TEXT, VERDICT_TEXT, errUnit, num, phaseOfLabel, stepName } from '../lib/fmt';
  import { api, msg } from '../lib/api';
  import { retune, withSteps } from '../lib/feedback.svelte';
  import type { FeedbackLimits, Mark, Measurement, Unit } from '../lib/types';

  let { measurements: raw, axes, unitOf, picked = $bindable(null), aside, asideTitle = '', liveAxis = '', runId = '' }: {
    measurements: Measurement[]; axes: string[]; unitOf: (axis: string) => Unit;
    picked?: { axis: string; label: string } | null; aside?: Snippet; asideTitle?: string;
    /** The axis moving now, during a run: the Move cell can then show it live. */
    liveAxis?: string;
    /** Its steps can then be marked; a finished run can also be re-tuned from. */
    runId?: string;
  } = $props();
  const measurements = $derived(withSteps(raw));

  // During a run the live scope is the main plot: commanded and actual
  // position together, the following error under it. The ladder, the measured
  // move and its spectrum sit in a row below, smaller.
  let magnify = $state(true);
  let torque = $state(false);
  let detail = $state<'move' | 'spectrum'>('move');
  const lu = $derived(unitOf(liveAxis));
  const buf = $derived(liveAxis ? live.scope[liveAxis] : undefined);

  const LADDERS = ['speed_ff', 'speed', 'position', 'integral', 'feedforward'];
  const ladderOf = (m: Measurement) => {
    const p = m.phase ?? phaseOfLabel(m.label);
    return p === 'notch' || p === 'rescue' ? 'speed' : p;
  };

  let pinAxis = $state('');
  let pinPhase = $state('');

  const latest = $derived(measurements[measurements.length - 1]);
  const axis = $derived(picked?.axis ?? (pinAxis && axes.includes(pinAxis) ? pinAxis : latest?.axis ?? axes[0] ?? ''));
  const mine = $derived(measurements.filter((m) => m.axis === axis));
  const phases = $derived(LADDERS.filter((p) => mine.some((m) => ladderOf(m) === p)));
  const current = $derived(
    (picked && mine.find((m) => m.label === picked!.label)) || mine[mine.length - 1] || null,
  );
  const phase = $derived.by(() => {
    if (pinPhase && (phases.includes(pinPhase) || pinPhase === 'baseline')) return pinPhase;
    const p = current ? ladderOf(current) : '';
    if (phases.includes(p)) return p;
    return phases[phases.length - 1] ?? 'baseline';
  });
  const steps = $derived(mine.filter((m) => (phase === 'baseline' ? /^baseline/.test(m.label) : ladderOf(m) === phase)));
  const baselines = $derived(mine.filter((m) => /^baseline_\d+$/.test(m.label)));
  const baseScore = $derived(baselines.length ? baselines.reduce((s, m) => s + (m.metrics.score ?? 0), 0) / baselines.length : undefined);
  const ghost = $derived(baselines.length && current && !/^baseline/.test(current.label) ? baselines[baselines.length - 1].trace : null);
  const u = $derived(unitOf(axis));
  // The service reports the largest spectral peak on every move. It is a
  // resonance only when the engine judged the move unstable.
  const judged = $derived(current?.verdict === 'ringing' || current?.verdict === 'hf');

  // What the user heard, step by step. Marking changes the run record only.
  let marks = $state.raw<Mark[]>([]);
  let limits = $state.raw<FeedbackLimits | null>(null);
  let markError = $state('');
  let marking = $state(false);
  const canMark = $derived(!!runId && raw.length > 0);
  $effect(() => {
    const id = canMark ? runId : '';
    marks = []; markError = '';
    if (!id) return;
    api.feedback(id).then((r) => { if (id === runId) marks = r.marks; }).catch((e) => (markError = msg(e)));
  });
  const axisMarks = $derived(Object.fromEntries(marks.filter((k) => k.axis === axis).map((k) => [k.step, k])) as Record<number, Mark>);
  const rang = $derived(Object.values(axisMarks).some((k) => k.kind !== 'fine'));
  $effect(() => {
    const id = runId, a = axis;
    if (!canMark || liveAxis || !rang || !a) { limits = null; return; }
    marks; // asked again whenever a mark changes
    api.feedbackLimits(id, a).then((l) => { if (id === runId && a === axis) limits = l; }).catch((e) => { limits = null; markError = msg(e); });
  });
  const mark = $derived(typeof current?.step === 'number' ? axisMarks[current.step] : undefined);
  async function setMark(kind: 'ringing' | 'fine', severity: 'slight' | 'bad' = 'slight') {
    if (!current || typeof current.step !== 'number') return;
    marking = true; markError = '';
    try {
      const same = mark && mark.kind === kind && mark.severity === severity;
      marks = (same ? await api.removeFeedback(runId, current.axis, current.step)
        : await api.addFeedback(runId, { axis: current.axis, step: current.step, kind, severity })).marks;
    } catch (e) { markError = msg(e); } finally { marking = false; }
  }
  async function unmark() {
    if (!mark) return;
    marking = true; markError = '';
    try { marks = (await api.removeFeedback(runId, mark.axis, mark.step)).marks; } catch (e) { markError = msg(e); } finally { marking = false; }
  }

  // During the run: the step picked on the ladder, the one just played, or the
  // one playing now (its mark is sent when its move has been measured).
  const played = $derived(liveAxis ? mine[mine.length - 1]?.step ?? null : null);
  const playing = $derived(typeof played === 'number' && (liveAxis === axis || liveAxis.includes('+')) ? played + 1 : null);
  let waiting = $state.raw<{ axis: string; step: number } | null>(null);
  const markedSteps = $derived(Object.values(axisMarks).filter((k) => k.kind !== 'fine').map((k) => k.step));
  async function rangAt(step: number, a = axis) {
    marking = true; markError = '';
    try { marks = (await api.addFeedback(runId, { axis: a, step, kind: 'ringing', severity: 'slight' })).marks; }
    catch (e) { markError = msg(e); } finally { marking = false; }
  }
  function rangNow() {
    if (playing === null) { if (typeof played === 'number') rangAt(played); return; }
    waiting = waiting?.step === playing && waiting.axis === axis ? null : { axis, step: playing };
  }
  $effect(() => {
    const w = waiting;
    if (!w) return;
    if (!liveAxis) { waiting = null; return; }
    if (measurements.some((m) => m.axis === w.axis && m.step === w.step)) { waiting = null; rangAt(w.step, w.axis); }
  });
  function onKey(e: KeyboardEvent) {
    if (!liveAxis || !canMark || e.repeat || e.ctrlKey || e.metaKey || e.altKey || e.key.toLowerCase() !== 'r') return;
    if (e.target instanceof HTMLElement && e.target.closest('input, select, textarea')) return;
    rangNow();
  }
  /** Opens Tune with the limits listed. The tick and Start there are unchanged. */
  function reTune() {
    if (!limits?.usable) return;
    retune.pending = { runId, axis, limits };
    if (live.tune?.finished) live.dismissTune();
    location.hash = '#/tune';
  }

  function pickAxis(a: string) { pinAxis = a; pinPhase = ''; picked = null; }
  function pickPhase(p: string) { pinPhase = p; picked = null; }
  function follow() { pinAxis = ''; pinPhase = ''; picked = null; }
</script>

<svelte:window onkeydown={onKey} />

{#snippet ladderCell()}
    <div class="head">
      <h2>Gain ladder</h2>
      {#if axes.length > 1}
        <div class="seg" role="group" aria-label="Axis">
          {#each axes as a}<button aria-pressed={axis === a} onclick={() => pickAxis(a)}>{a}</button>{/each}
        </div>
      {/if}
      <div class="seg" role="group" aria-label="Phase">
        <button aria-pressed={phase === 'baseline'} onclick={() => pickPhase('baseline')}>Baseline</button>
        {#each phases as p}<button aria-pressed={phase === p} onclick={() => pickPhase(p)}>{PHASE_TEXT[p].replace(' gain', '')}</button>{/each}
      </div>
      <span class="spacer"></span>
      {#if picked || pinAxis || pinPhase}<button class="btn sm quiet" onclick={follow}>Show latest</button>{/if}
    </div>
    <div class="screen plot">
      <LadderPlot {steps} baseline={baseScore} start={phase === 'baseline' ? undefined : mine[0]?.gains} unit={u} selected={current?.label ?? ''} marks={canMark ? axisMarks : undefined} onpick={(m) => (picked = { axis: m.axis, label: m.label })} />
    </div>
    <div class="legend" aria-label="Verdicts">
      <span><i class="mk stable"></i>stable</span>
      <span><i class="mk ringing"></i>ringing</span>
      <span><i class="mk hf"></i>high-frequency noise</span>
      <span><i class="mk fault"></i>fault</span>
      <span class="muted">Lower is better. Click a step to see its move.</span>
    </div>
{/snippet}

{#snippet markRow()}
  {#if canMark && current && typeof current.step === 'number'}
    <div class="marks">
      <span class="stepno">Step <b class="num">{current.step}</b></span>
      <div class="seg" role="group" aria-label="How step {current.step} sounded">
        <button aria-pressed={!!mark && mark.kind !== 'fine'} disabled={marking} onclick={() => setMark('ringing', mark && mark.kind !== 'fine' ? mark.severity : 'slight')}>This rang</button>
        <button aria-pressed={mark?.kind === 'fine'} disabled={marking} onclick={() => setMark('fine')}>Sounded fine</button>
      </div>
      {#if mark && mark.kind !== 'fine'}
        <label class="check bad"><input type="checkbox" checked={mark.severity === 'bad'} disabled={marking}
          onchange={(e) => setMark('ringing', e.currentTarget.checked ? 'bad' : 'slight')} /> It was bad</label>
      {/if}
      {#if mark}<button class="btn sm quiet" disabled={marking} onclick={unmark}>Unmark</button>{/if}
      <span class="spacer"></span>
      {#if limits?.usable && limits.step}
        <button class="btn primary sm" onclick={reTune}>Re-tune below step {limits.step}</button>
      {/if}
    </div>
    {#if markError}<p class="note error">{markError}</p>{/if}
    {#if limits && rang}
      <ul class="why">
        {#each limits.reasons as r}<li>{r.text}</li>{/each}
        {#each limits.notes as n}<li>{n}</li>{/each}
        {#each limits.warnings ?? [] as w}<li><strong>{w}</strong></li>{/each}
        {#if limits.preview}<li>{limits.preview.text}</li>{/if}
      </ul>
    {:else if !marks.length}
      <p class="small muted">Run a cut or a jog on these gains. If it sounds wrong, pick the step where it started and mark it.</p>
    {/if}
  {/if}
{/snippet}

{#snippet liveMarkRow()}
  <div class="marks">
    <span class="stepno">Rang</span>
    <div class="seg" role="group" aria-label="The step that rang">
      {#if picked && typeof current?.step === 'number' && current.step !== played}
        <button aria-pressed={markedSteps.includes(current.step)} disabled={marking} onclick={() => rangAt(current!.step!)}>Step {current.step}</button>
      {/if}
      {#if typeof played === 'number'}
        <button aria-pressed={markedSteps.includes(played)} disabled={marking} onclick={() => rangAt(played!)}>Step {played}, played</button>
      {/if}
      {#if playing !== null}
        <button aria-pressed={waiting?.step === playing && waiting.axis === axis} aria-keyshortcuts="R" title="Key R" onclick={rangNow}>Step {playing}, playing</button>
      {/if}
    </div>
    {#if markedSteps.length}<span class="muted small">Marked: <span class="num">{markedSteps.join(', ')}</span></span>{/if}
    <span class="spacer"></span>
    <span class="muted small">Holds the gain below the marked step for the rest of the run.</span>
  </div>
  {#if markError}<p class="note error">{markError}</p>{/if}
{/snippet}

{#snippet moveStats()}
  {#if current}
    <span class="lbl">{current.axis}, {stepName(current.label).toLowerCase()}</span>
    <span class="verdict {current.verdict}" title={current.why || undefined}>{VERDICT_TEXT[current.verdict] ?? current.verdict}</span>
    <span class="spacer"></span>
    {#if !liveAxis}<span class="m">score <b class="num">{num((current.metrics.score ?? NaN) * 1000, 1)}</b></span>{/if}
    <span class="m">peak <b class="num">{num((current.metrics.ferr_peak ?? NaN) * 1000, 1)}</b></span>
    <span class="m">RMS <b class="num">{num((current.metrics.ferr_rms ?? NaN) * 1000, 2)}</b><span class="unit">{errUnit(u)}</span></span>
    {#if !liveAxis}
      <span class="m">torque <b class="num">{num(current.metrics.torque_peak_pct, 0)}</b><span class="unit">%</span></span>
      <span class="m">Ms <b class="num">{num(current.metrics.ms, 2)}</b></span>
    {/if}
    {#if current.metrics.racking_peak != null}
      <span class="m" title="Largest gap between the two drives during this move">racking <b class="num">{num(current.metrics.racking_peak * 1000, 1)}</b><span class="unit">{errUnit(u)}</span></span>
    {/if}
  {/if}
{/snippet}

{#snippet specNote()}
      {#if current?.resonance && judged}
        <span class="m">resonance <b class="num">{num(current.resonance.freq_hz, 1)}</b><span class="unit">Hz</span></span>
      {:else if current?.resonance}
        <span class="m" title="The move was judged stable, so this peak is not treated as a resonance. It is often the test move itself.">no resonance; largest peak <b class="num">{num(current.resonance.freq_hz, 1)}</b><span class="unit">Hz</span></span>
      {:else if current}
        <span class="m muted">no resonance found</span>
      {/if}
{/snippet}

{#snippet movePlot()}<div class="screen plot"><TracePlot trace={current?.trace ?? null} {ghost} unit={u} /></div>{/snippet}
{#snippet specPlot()}<div class="screen plot"><SpectrumPlot spectrum={current?.spectrum ?? null} resonance={current?.resonance ?? null} {judged} gains={current?.gains ?? {}} unit={u} /></div>{/snippet}

{#if liveAxis}
  <div class="grid live">
    <section class="cell hero">
      <div class="head">
        <h2>Live</h2>
        <span class="lbl">{liveAxis}, commanded and actual position, following error</span>
        <span class="spacer"></span>
        <div class="seg" role="group" aria-label="Live plot options">
          <button aria-pressed={magnify} onclick={() => (magnify = !magnify)} title="The two position lines are micrometres apart. This draws the distance between them larger, by the factor shown on the plot.">Magnify gap</button>
          <button aria-pressed={torque} onclick={() => (torque = !torque)}>Torque</button>
        </div>
      </div>
      <div class="screen plot"><LiveScope {buf} unit={unitLabel(lu)} errUnit={errUnit(lu)} {magnify} {torque} /></div>
    </section>

    {#if canMark && typeof played === 'number'}<div class="markbar">{@render liveMarkRow()}</div>{/if}

    <section class="cell">{@render ladderCell()}</section>

    <section class="cell">
      <div class="head">
        <div class="seg" role="group" aria-label="Measured move or its spectrum">
          <button aria-pressed={detail === 'move'} onclick={() => (detail = 'move')}>Move</button>
          <button aria-pressed={detail === 'spectrum'} onclick={() => (detail = 'spectrum')}>Spectrum</button>
        </div>
        {#if detail === 'move'}{@render moveStats()}{:else}<span class="spacer"></span>{@render specNote()}{/if}
      </div>
      {#if detail === 'move'}{@render movePlot()}{:else}{@render specPlot()}{/if}
    </section>

    <section class="cell">
      <div class="head"><h2>{asideTitle}</h2></div>
      <div class="aside">{#if aside}{@render aside()}{/if}</div>
    </section>
  </div>
{:else}
  <div class="grid">
    <section class="cell">{@render ladderCell()}</section>

    <section class="cell">
      <div class="head"><h2>Move</h2>{@render moveStats()}</div>
      {@render movePlot()}
    </section>

    {#if canMark}<div class="markbar">{@render markRow()}</div>{/if}

    <section class="cell">
      <div class="head"><h2>{asideTitle}</h2></div>
      <div class="aside">{#if aside}{@render aside()}{/if}</div>
    </section>

    <section class="cell">
      <div class="head"><h2>Spectrum of the following error</h2><span class="spacer"></span>{@render specNote()}</div>
      {@render specPlot()}
    </section>
  </div>
{/if}

<style>
  .grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 12px 20px; }
  .cell { min-width: 0; display: grid; grid-template-rows: auto var(--plot-h, 250px) auto; gap: 6px; align-content: start; }
  .head { display: flex; align-items: center; gap: 10px; min-height: 34px; border-top: 2px solid var(--ink); padding-top: 6px; white-space: nowrap; flex-wrap: wrap; row-gap: 2px; }
  .head .spacer { flex: 1; min-width: 0; }
  .head .seg button { min-height: 26px; padding: 0 9px; font-size: 14px; }
  .plot { min-height: 0; overflow: hidden; }
  .grid.live { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid.live .cell { grid-template-rows: auto var(--plot-h-small, clamp(190px, 24vh, 320px)) auto; }
  .grid.live .hero { grid-column: 1 / -1; grid-template-rows: auto var(--plot-h-live, clamp(240px, 30vh, 420px)); }
  .grid.live .legend .muted { display: none; }
  @media (max-width: 1100px) { .grid.live { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .aside { min-height: 0; overflow: auto; }
  .markbar { grid-column: 1 / -1; display: grid; gap: 6px; padding: 8px 12px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised); }
  .marks { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .marks .spacer { flex: 1; }
  .stepno { font-size: 16px; font-weight: 600; white-space: nowrap; }
  .stepno b { font-size: 16px; }
  .marks .bad { margin: 0; }
  .why { margin: 0; padding-left: 18px; font-size: 14.5px; color: var(--ink-2); display: grid; gap: 2px; }
  .markbar p { margin: 0; }
  .lbl { font-size: 13.5px; }
  .m { font-size: 14.5px; color: var(--ink-2); }
  .m b { font-weight: 700; color: var(--ink); font-size: 13.5px; }
  .m .unit { margin-left: 3px; }
  .verdict { font-weight: 600; font-size: 14.5px; padding: 0 7px; border-radius: 2px; line-height: 21px; background: var(--screen); }
  .verdict.stable { color: var(--v-stable); } .verdict.ringing { color: var(--v-ringing); }
  .verdict.hf { color: var(--v-hf); } .verdict.fault { color: var(--v-fault); }
  .legend { display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: 14px; color: var(--ink-2); align-items: center; }
  .legend span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
  .mk { width: 12px; height: 12px; display: inline-block; background: var(--screen); position: relative; border-radius: 2px; }
  .mk::after { content: ''; position: absolute; inset: 2px; }
  .mk.stable::after { background: var(--v-stable); border-radius: 50%; }
  .mk.ringing::after { background: var(--v-ringing); clip-path: polygon(50% 0, 100% 100%, 0 100%); }
  .mk.hf::after { background: var(--v-hf); clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%); }
  .mk.fault::after { background: var(--v-fault); clip-path: polygon(0 15%, 15% 0, 50% 35%, 85% 0, 100% 15%, 65% 50%, 100% 85%, 85% 100%, 50% 65%, 15% 100%, 0 85%, 35% 50%); }
  @media (max-width: 1500px) {
    .grid { gap: 8px 14px; }
    .m { font-size: 13.5px; }
    .head { gap: 7px; }
  }
</style>
