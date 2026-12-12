<script lang="ts">
  // A two-axes-together run: the path of one move from above, a table per
  // feed, and the run's summary in sentences. Used live on the Tune screen
  // and again from the run record under History.
  import ContourPlot from './ContourPlot.svelte';
  import { num, say } from '../lib/fmt';
  import type { ContourReport, ContourResult } from '../lib/types';

  let { results, report = null, axes, unit = 'mm' }: {
    results: ContourResult[]; report?: ContourReport | null; axes: string[]; unit?: string;
  } = $props();

  let pickedIdx = $state<number | null>(null);
  const shown = $derived(results.length ? results[Math.min(pickedIdx ?? results.length - 1, results.length - 1)] : null);
  const idxShown = $derived(shown ? results.indexOf(shown) : -1);
  const um = (v?: number) => num(v === undefined ? NaN : v * 1000, 1);
  const ms = (v?: number) => num(v === undefined ? NaN : v * 1000, 2);
  const axisOf = (a?: string) => (a === 'x' ? axes[0] : a === 'y' ? axes[1] : a ?? '');

  // One row per feed, built from the moves so it fills in while the run goes.
  const rows = $derived.by(() => {
    const groups = new Map<string, ContourResult[]>();
    for (const r of results) {
      if (!r.scored) continue;
      const key = String(r.feed_factor ?? r.feed.toFixed(3));
      groups.set(key, [...(groups.get(key) ?? []), r]);
    }
    const mean = (v: number[]) => (v.length ? v.reduce((a, b) => a + b, 0) / v.length : undefined);
    const out = [...groups.values()].map((g) => {
      const d = g.filter((r) => r.kind === 'diagonal');
      const c = g.filter((r) => r.kind === 'circle');
      const tx = mean(d.map((r) => r.tau?.[0] ?? 0)), ty = mean(d.map((r) => r.tau?.[1] ?? 0));
      return {
        feed: mean(d.map((r) => r.feed)) ?? Math.max(...g.map((r) => r.feed)),
        shift: mean(d.map((r) => r.shift ?? 0)),
        predicted: mean(d.map((r) => r.predicted_shift ?? 0)),
        circleFeed: c.length ? Math.min(...c.map((r) => r.feed)) : undefined,
        peak: c.length ? Math.max(...c.map((r) => r.contour_peak ?? 0)) : undefined,
        rms: c.length ? Math.max(...c.map((r) => r.contour_rms ?? 0)) : undefined,
        tx, ty,
        ahead: tx === undefined || ty === undefined || Math.abs(tx - ty) < 1e-6 ? '' : tx < ty ? axes[0] : axes[1],
      };
    });
    return out.sort((a, b) => a.feed - b.feed);
  });
</script>

<div class="cv-grid">
  <div class="cv-plot">
    <div class="screen plot square">
      <ContourPlot result={shown} {axes} {unit} caption={shown ? `${shown.name}, ${num(shown.feed, 1)} ${unit}/s` : ''} />
    </div>
    {#if results.length}
      <div class="moves" role="group" aria-label="Pick a move to draw">
        {#each results as r, i}
          <button class="btn sm" aria-pressed={i === idxShown} onclick={() => (pickedIdx = i)} title="{r.name} at {num(r.feed, 1)} {unit}/s">{i + 1}</button>
        {/each}
      </div>
    {/if}
  </div>
  <div class="cv-side">
    <table class="data" aria-label="Contour error per feed">
      <thead>
        <tr>
          <th class="r">Feed</th><th class="r">Diagonal shift</th><th class="r">Predicted</th>
          <th class="r">Circle peak</th><th class="r">Circle RMS</th><th>Ahead</th>
          <th class="r">Lag {axes[0]}</th><th class="r">Lag {axes[1]}</th>
        </tr>
      </thead>
      <tbody>
        {#each rows as r}
          <tr>
            <td class="r num">{num(r.feed, 1)}<span class="unit">{unit}/s</span></td>
            <td class="r num">{um(r.shift)}<span class="unit">µm</span></td>
            <td class="r num">{um(r.predicted)}<span class="unit">µm</span></td>
            <td class="r num">{um(r.peak)}<span class="unit">µm</span>{#if r.circleFeed !== undefined && r.circleFeed < r.feed - 1e-6}<span class="unit" title="The circle ran slower so it stays inside the axis limits">at {num(r.circleFeed, 1)}</span>{/if}</td>
            <td class="r num">{um(r.rms)}<span class="unit">µm</span></td>
            <td>{r.ahead || 'even'}</td>
            <td class="r num">{ms(r.tx)}<span class="unit">ms</span></td>
            <td class="r num">{ms(r.ty)}<span class="unit">ms</span></td>
          </tr>
        {:else}
          <tr><td colspan="8" class="muted">No scored move yet. The first passes are slow creep passes and are not scored.</td></tr>
        {/each}
      </tbody>
    </table>
    {#if shown?.scored && shown.kind === 'diagonal'}
      <p class="small muted">Move {idxShown + 1}: off the line by {um(shown.shift)} µm, {axisOf(shown.ahead) || 'neither axis'} ahead.</p>
    {:else if shown?.scored}
      <p class="small muted">Move {idxShown + 1}: peak {um(shown.contour_peak)} µm off the circle.</p>
    {/if}
    {#if report?.summary?.length}
      <div class="said">
        {#each report.summary as s}<p>{say(s)}</p>{/each}
      </div>
    {/if}
  </div>
</div>

<style>
  .cv-grid { display: grid; grid-template-columns: minmax(280px, 460px) minmax(0, 1fr); gap: 18px; align-items: start; }
  .cv-plot { display: grid; gap: 8px; }
  .square { aspect-ratio: 1 / 0.92; height: auto; min-height: 260px; }
  .moves { display: flex; flex-wrap: wrap; gap: 4px; }
  .moves .btn { min-width: 34px; }
  .cv-side { display: grid; gap: 10px; min-width: 0; overflow-x: auto; }
  .said { display: grid; gap: 6px; }
  .said p { font-size: 15px; }
  @media (max-width: 900px) { .cv-grid { grid-template-columns: 1fr; } }
</style>
