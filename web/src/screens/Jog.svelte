<script lang="ts">
  // Scope: the axis rows (arm, jog, zero), a live strip of following error
  // and torque, and one test move. The same rows are on Tune.
  import { api, measurementsOf, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { jog } from '../lib/jog.svelte';
  import { C } from '../lib/plot';
  import { VERDICT_TEXT, errUnit, num, trim, unitLabel } from '../lib/fmt';
  import AxisJog from '../components/AxisJog.svelte';
  import StripPlot from '../components/StripPlot.svelte';
  import TracePlot from '../components/TracePlot.svelte';
  import type { Measurement } from '../lib/types';

  const _props: { arg?: string } = $props();

  let watch = $state('');
  let testing = $state(false);
  let testError = $state('');
  let result = $state.raw<Measurement | null>(null);

  const axes = $derived(live.axes);
  const watched = $derived(axes.find((a) => a.name === watch) ?? axes.find((a) => a.armed) ?? axes[0]);
  const wu = $derived(watched ? live.unitOf(watched.name) : 'mm');
  const blocked = $derived(live.stopLatched || live.tuning);
  const setupOf = (name: string) => live.setup?.axes.find((a) => a.name === name);

  async function armAll(on: boolean) {
    for (const a of axes) if (a.armed !== on) await (on ? jog.arm(a.name) : jog.disarm(a.name));
  }

  const stim = $derived(watched ? setupOf(watched.name)?.stimulus : undefined);

  async function testMove() {
    if (!watched) return;
    testing = true; testError = '';
    try {
      const ms = measurementsOf(await api.testMove([watched.name], true));
      result = ms.find((m) => m.axis === watched.name) ?? ms[0] ?? null;
      if (!result) testError = 'No measurement returned.';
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
    <h1>Scope</h1>
    <p>Live following error and torque, and one test move. Arming, jogging and zero are the same rows as on Tune.</p>
  </div>

  {#if !live.connected}
    <div class="empty">
      <p>Not connected</p>
      <a class="btn primary" href="#/setup">Scan for drives</a>
    </div>
  {:else}
    <div class="cols">
      <section class="section">
        <div class="section-head">
          <h2>Axes</h2>
        </div>

        {#each axes as a (a.name)}
          <AxisJog {a} />
        {/each}

        <div class="row all">
          <button class="btn" onclick={() => armAll(true)} disabled={live.stopLatched || axes.every((a) => a.armed)}>Arm all</button>
          <button class="btn" onclick={() => armAll(false)} disabled={live.tuning || !axes.some((a) => a.armed)}>Disarm all</button>
          <span class="small muted">An active limit input latches a stop.</span>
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
                {watched?.name} +{trim(stim.stroke, 3)} {unitLabel(wu)} and back{#if stim.cycles}, {stim.cycles} cycles{/if}{#if stim.feed}, {trim(stim.feed, 0)} {unitLabel(wu)}/min{/if}. No gain change.
              {:else}
                {watched?.name}, one tuning stroke. No gain change.
              {/if}
            </p>
          </div>
          <button class="btn" onclick={testMove} disabled={!watched?.armed || blocked || testing || watched?.busy}>
            {testing ? 'Moving…' : `Run test move, ${watched?.name ?? ''}`}
          </button>
        </div>
        {#if testError}<p class="note error">{testError}</p>{/if}
        {#if !watched?.armed}<p class="small muted">{watched?.name} not armed.</p>{/if}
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
  .all { margin-top: 12px; }

  .side { display: grid; gap: 10px; }
  .side .section-head { margin: 0; }
  .scope { height: 210px; }
  .trace { height: 230px; }
  .test { display: flex; align-items: center; gap: 14px; padding-top: 10px; border-top: 1px solid var(--rule); }
  .res { display: flex; flex-wrap: wrap; gap: 4px 16px; align-items: center; font-size: 15px; }

  @media (max-width: 1500px) {
    .cols { grid-template-columns: minmax(0, 1fr) 400px; gap: 20px; }
    .scope { height: 180px; }
    .trace { height: 200px; }
  }
</style>
