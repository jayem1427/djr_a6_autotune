<script lang="ts" module>
  // Step and speed chosen per axis. Kept while the app is open, never saved.
  const picked = $state<Record<string, { step?: number; speed?: number }>>({});
</script>

<script lang="ts">
  import { api, measurementsOf, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { C } from '../lib/plot';
  import { VERDICT_TEXT, errUnit, num, posDigits, trim, unitLabel } from '../lib/fmt';
  import TravelBar from '../components/TravelBar.svelte';
  import StripPlot from '../components/StripPlot.svelte';
  import TracePlot from '../components/TracePlot.svelte';
  import type { AxisState, Measurement } from '../lib/types';

  const _props: { arg?: string } = $props();

  const STEPS = [0.01, 0.1, 1, 10];
  const SPEEDS = [1, 2, 5, 10, 25]; // axis units per second
  const DEFAULT_STEP = 0.1;
  const DEFAULT_SPEED = 2;
  const MAX_SHARE = 0.25; // of the axis maximum; the server enforces the same cap

  /** Speeds offered for an axis: the list, cut off at a quarter of its maximum. */
  function speedsOf(name: string): number[] {
    const max = setupOf(name)?.max_vel;
    if (!max) return SPEEDS;
    const ok = SPEEDS.filter((v) => v <= max * MAX_SHARE + 1e-9);
    return ok.length ? ok : [Number((max * MAX_SHARE).toPrecision(2))];
  }
  const stepOf = (name: string) => picked[name]?.step ?? DEFAULT_STEP;
  function speedOf(name: string): number {
    const list = speedsOf(name);
    const want = picked[name]?.speed ?? DEFAULT_SPEED;
    return list.includes(want) ? want : list.filter((v) => v <= want).pop() ?? list[0];
  }
  const pick = (name: string, what: { step?: number; speed?: number }) => { picked[name] = { ...picked[name], ...what }; };

  let errors = $state<Record<string, string>>({});
  let pending = $state<Record<string, boolean>>({});
  let warns = $state<Record<string, string>>({});
  let watch = $state('');
  let testing = $state(false);
  let testError = $state('');
  let result = $state.raw<Measurement | null>(null);

  const axes = $derived(live.axes);
  const watched = $derived(axes.find((a) => a.name === watch) ?? axes.find((a) => a.armed) ?? axes[0]);
  const wu = $derived(watched ? live.unitOf(watched.name) : 'mm');
  const blocked = $derived(live.stopLatched || live.tuning);
  const setupOf = (name: string) => live.setup?.axes.find((a) => a.name === name);

  async function act(name: string, fn: () => Promise<unknown>) {
    pending = { ...pending, [name]: true };
    try {
      await fn();
      errors = { ...errors, [name]: '' };
    } catch (e) {
      errors = { ...errors, [name]: msg(e) };
    } finally {
      pending = { ...pending, [name]: false };
    }
  }

  async function armOne(name: string) {
    const r = await api.arm(name);
    warns = { ...warns, [name]: r?.warning ?? '' };
  }
  const arm = (a: AxisState) => act(a.name, () => (a.armed ? api.disarm(a.name) : armOne(a.name)));
  function jog(a: AxisState, dir: number) {
    return act(a.name, () => api.jog(a.name, dir * stepOf(a.name), speedOf(a.name)));
  }
  async function armAll(on: boolean) {
    for (const a of axes) if (a.armed !== on) await act(a.name, () => (on ? armOne(a.name) : api.disarm(a.name)));
  }

  const stim = $derived(watched ? setupOf(watched.name)?.stimulus : undefined);

  async function testMove() {
    if (!watched) return;
    testing = true; testError = '';
    try {
      const ms = measurementsOf(await api.testMove([watched.name], true));
      result = ms.find((m) => m.axis === watched.name) ?? ms[0] ?? null;
      if (!result) testError = 'The test move returned no measurement.';
    } catch (e) { testError = msg(e); } finally { testing = false; }
  }

  const lanes = $derived(watched ? [
    { name: 'ERR', unit: errUnit(wu), color: C.ch2, ring: live.scope[watched.name]?.ferr, k: 1000 },
    { name: 'TRQ', unit: '%', color: C.ch3, ring: live.scope[watched.name]?.torque },
  ] : []);
  const seconds = $derived(watched && live.scope[watched.name] ? live.scope[watched.name].ferr.data.length * live.scope[watched.name].dt : 12);
</script>

<div class="page">
  <div class="page-head">
    <h1>Jog</h1>
    <p>Arming switches the drive on and makes this spot zero.</p>
  </div>

  {#if !live.connected}
    <div class="empty">
      <p>No bus connected, so there is nothing to arm.</p>
      <a class="btn primary" href="#/connect">Go to Connect</a>
    </div>
  {:else}
    <div class="cols">
      <section class="section">
        <div class="section-head">
          <h2>Axes</h2>
        </div>

        {#each axes as a (a.name)}
          {@const u = live.unitOf(a.name)}
          {@const rel = a.pos - a.origin}
          {@const st = stepOf(a.name)}
          {@const sp = speedOf(a.name)}
          <div class="axis" class:armed={a.armed}>
            <div class="id">
              <span class="nm">{a.name}</span>
              <button class="btn arm" class:primary={!a.armed} onclick={() => arm(a)}
                disabled={pending[a.name] || (!a.armed && live.stopLatched) || (a.armed && (a.busy || live.tuning))}>
                {a.armed ? 'Disarm' : 'Arm'}
              </button>
            </div>
            <div class="where">
              <div class="pos num" class:off={!a.armed}>
                {a.armed ? num(rel, posDigits(u), true) : '--'}<span class="unit">{unitLabel(u)} from origin</span>
              </div>
              <TravelBar travel={a.travel} rel={a.armed ? rel : 0} unit={u} limits={a.limits} live={a.armed} />
              {#if a.gang}
                <div class="small muted">
                  Second drive {a.gang.slave}{a.gang.direction < 0 ? ', runs the other way' : ''}.
                  Racking <span class="num">{a.gang.racking != null ? num(a.gang.racking * 1000, 1, true) : '--'}</span> {errUnit(u)},
                  peak <span class="num">{a.gang.racking_peak != null ? num(a.gang.racking_peak * 1000, 1) : '--'}</span>,
                  stop at <span class="num">{num(a.gang.racking_limit * 1000, 0)}</span> {errUnit(u)}.
                </div>
                {#if !a.armed && !a.enabled && !a.gang.enabled && a.gang.racking != null && Math.abs(a.gang.racking) > a.gang.racking_limit}
                  <p class="note warn">
                    Racked: the two sides are out of square. Square the axis by hand, then
                    <button class="btn sm" disabled={pending[a.name]}
                      title="Takes the racking reference from where both sides are now. Only after squaring."
                      onclick={() => act(a.name, () => api.rebaseGang(a.name))}>Set as square</button>
                  </p>
                {/if}
              {/if}
            </div>
            <div class="jog">
              <button class="btn big num" onclick={() => jog(a, -1)} disabled={!a.armed || blocked || pending[a.name]}
                aria-label="Jog {a.name} negative by {st} {unitLabel(u)}">&minus;{st}</button>
              <button class="btn big num" onclick={() => jog(a, 1)} disabled={!a.armed || blocked || pending[a.name]}
                aria-label="Jog {a.name} positive by {st} {unitLabel(u)}">+{st}</button>
            </div>
            <div class="pick">
              <span class="pair">
                <span class="label">Step</span>
                <span class="seg" role="group" aria-label="{a.name} jog step, {unitLabel(u)}">
                  {#each STEPS as s}<button class="num" aria-pressed={st === s} onclick={() => pick(a.name, { step: s })}>{s}</button>{/each}
                </span>
              </span>
              <span class="pair">
                <span class="label">Speed</span>
                <span class="seg" role="group" aria-label="{a.name} jog speed, {unitLabel(u)} per second">
                  {#each speedsOf(a.name) as v}<button class="num" aria-pressed={sp === v} onclick={() => pick(a.name, { speed: v })}>{v}</button>{/each}
                </span>
                <span class="small muted">{unitLabel(u)}/s</span>
              </span>
            </div>
            {#if warns[a.name] && a.armed}
              <p class="note warn msg">
                <span>{warns[a.name]}</span><span class="spacer"></span>
                <button class="btn sm quiet" onclick={() => (warns = { ...warns, [a.name]: '' })}>Dismiss</button>
              </p>
            {/if}
            {#if errors[a.name] || a.error || a.fault}
              <p class="note error msg">
                <span>{errors[a.name] || a.error || 'Drive fault'}</span><span class="spacer"></span>
                {#if errors[a.name]}<button class="btn sm quiet" onclick={() => (errors = { ...errors, [a.name]: '' })}>Dismiss</button>{/if}
              </p>
            {/if}
          </div>
        {/each}

        <div class="row all">
          <button class="btn" onclick={() => armAll(true)} disabled={live.stopLatched || axes.every((a) => a.armed)}>Arm all</button>
          <button class="btn" onclick={() => armAll(false)} disabled={live.tuning || !axes.some((a) => a.armed)}>Disarm all</button>
          <span class="small muted">A tripped limit latches a stop.</span>
        </div>
      </section>

      <section class="section side">
        <div class="section-head">
          <h2>Live</h2>
          <span class="spacer"></span>
          <div class="seg" role="group" aria-label="Axis to watch">
            {#each axes as a}<button aria-pressed={watched?.name === a.name} onclick={() => { watch = a.name; result = null; testError = ''; }}>{a.name}</button>{/each}
          </div>
        </div>
        <div class="screen scope"><StripPlot {lanes} {seconds} stacked label="Live following error and torque" /></div>

        <div class="test">
          <div class="grow">
            <h3>Test move</h3>
            <p class="small muted">
              {#if stim?.stroke}
                {watched?.name} travels +{trim(stim.stroke, 3)} {unitLabel(wu)} and back{#if stim.cycles}, {stim.cycles} times{/if}{#if stim.feed}, at {trim(stim.feed, 0)} {unitLabel(wu)}/min{/if}. Gains are not changed.
              {:else}
                {watched?.name} makes one tuning stroke with the gains as they are. Nothing is written.
              {/if}
            </p>
          </div>
          <button class="btn" onclick={testMove} disabled={!watched?.armed || blocked || testing || watched?.busy}>
            {testing ? 'Moving…' : `Run test move on ${watched?.name ?? ''}`}
          </button>
        </div>
        {#if testError}<p class="note error">{testError}</p>{/if}
        {#if !watched?.armed}<p class="small muted">Arm {watched?.name} to run a test move.</p>{/if}
        {#if result}
          <div class="res">
            <span class="tag {result.verdict === 'stable' ? 'ok' : 'bad'}">{VERDICT_TEXT[result.verdict] ?? result.verdict}</span>
            <span>peak <span class="num">{num((result.metrics.ferr_peak ?? NaN) * 1000, 1)}</span><span class="unit">{errUnit(wu)}</span></span>
            <span>RMS <span class="num">{num((result.metrics.ferr_rms ?? NaN) * 1000, 2)}</span><span class="unit">{errUnit(wu)}</span></span>
            <span>torque <span class="num">{num(result.metrics.torque_peak_pct, 1)}</span><span class="unit">%</span></span>
            <span>Ms <span class="num">{num(result.metrics.ms, 2)}</span></span>
            {#if result.metrics.racking_peak != null}<span>racking <span class="num">{num(result.metrics.racking_peak * 1000, 1)}</span><span class="unit">{errUnit(wu)}</span></span>{/if}
          </div>
          <div class="screen trace"><TracePlot trace={result.trace} unit={wu} caption={result.axis} /></div>
        {/if}
      </section>
    </div>
  {/if}
</div>

<style>
  .cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(420px, 0.82fr); gap: 28px; align-items: start; }
  .axis {
    display: grid; grid-template-columns: 138px minmax(0, 1fr) auto; column-gap: 20px; align-items: center;
    padding: 12px 0 11px; border-bottom: 1px solid var(--rule);
  }
  .id { display: flex; align-items: center; gap: 12px; }
  .id .nm { font-size: 40px; font-weight: 600; line-height: 1; width: 36px; }
  .arm { min-width: 84px; }
  .where { display: grid; gap: 7px; min-width: 0; }
  .pos { font-size: 26px; line-height: 1; white-space: pre; }
  .pos.off { color: var(--ink-3); }
  .pos .unit { font-family: var(--sans); font-size: 14px; }
  .jog { display: grid; grid-template-columns: 82px 82px; gap: 6px; }
  .jog .btn { padding: 0; font-size: 16px; min-height: 48px; }
  .pick { grid-column: 2 / -1; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; margin-top: 8px; }
  .pair { display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; }
  .pick .seg button { min-height: 28px; padding: 0 9px; font-size: 14px; }
  .msg { grid-column: 1 / -1; margin-top: 8px; align-items: center; }
  .all { margin-top: 12px; }

  .side { display: grid; gap: 10px; }
  .side .section-head { margin: 0; }
  .scope { height: 210px; }
  .trace { height: 230px; }
  .test { display: flex; align-items: center; gap: 14px; padding-top: 10px; border-top: 1px solid var(--rule); }
  .res { display: flex; flex-wrap: wrap; gap: 4px 16px; align-items: center; font-size: 15px; }

  @media (max-width: 1500px) {
    .cols { grid-template-columns: minmax(0, 1fr) 400px; gap: 20px; }
    .axis { grid-template-columns: 124px minmax(0, 1fr) auto; column-gap: 14px; padding: 9px 0 8px; }
    .id .nm { font-size: 34px; width: 30px; }
    .jog { grid-template-columns: 70px 70px; }
    .jog .btn { min-height: 44px; }
    .scope { height: 180px; }
    .trace { height: 200px; }
  }
</style>
