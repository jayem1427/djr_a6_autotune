<script lang="ts">
  // START live replay bar (issue #16): play a recorded run at the speed it was
  // recorded, through the normal Tune run view, next to a video of the machine.
  // The run clock is time since the run started, as recorded, to sync by hand.
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { runClock } from '../lib/fmt';
  import type { ReplayRun } from '../lib/types';

  const SPEEDS = [0.25, 0.5, 1, 2, 4];

  let runs = $state<ReplayRun[]>([]);
  let error = $state('');
  let busy = $state(false);
  let dragging = $state<number | null>(null);

  const p = $derived(live.status?.replay_player ?? null);
  const shown = $derived(dragging ?? p?.t ?? 0);

  api.replayRuns().then((r) => (runs = r.runs)).catch(() => { runs = []; });

  async function act(fn: () => Promise<unknown>) {
    busy = true; error = '';
    try { await fn(); } catch (e) { error = msg(e); } finally { busy = false; }
  }
  function load(id: string) {
    if (!id) return;
    act(async () => { await api.replayLoad(id); location.hash = '#/tune'; });
  }
  function toggle() {
    act(async () => {
      if (p?.playing) await api.replayPause();
      else { await api.replayPlay(); if (!location.hash.startsWith('#/tune')) location.hash = '#/tune'; }
    });
  }
  function seek(t: number) {
    dragging = null;
    act(() => api.replaySeek(t));
  }
</script>

<div class="bar" role="group" aria-label="Replay">
  <strong>Replay.</strong>
  <span class="what">Recorded on a mill. Readouts{p ? '' : ' and scope'} simulated. No motion.</span>
  {#if runs.length}
    <label class="field">
      <select class="input run" aria-label="Recorded run" value={p?.run_id ?? ''} onchange={(e) => load(e.currentTarget.value)} disabled={busy || (live.tuning && !p)}
        title="Played at the speed it was recorded, on the Tune page">
        {#if !p}<option value="">Live replay: choose a run</option>{/if}
        {#each runs as r (r.id)}<option value={r.id}>{r.label}</option>{/each}
      </select>
    </label>
    {#if p}
      <button class="btn sm" class:primary={!p.playing} onclick={toggle} disabled={busy}>{p.playing ? 'Pause run' : p.ended ? 'Play run again' : 'Play run'}</button>
      <input class="seek" type="range" min="0" max={p.duration} step="0.1" value={shown} aria-label="Run clock"
        oninput={(e) => (dragging = +e.currentTarget.value)} onchange={(e) => seek(+e.currentTarget.value)} />
      <span class="clock num" title="Time since the run started, as recorded"><b>{runClock(shown)}</b> / {runClock(p.duration)}</span>
      <label class="field">
        <span>Speed</span>
        <select class="input" value={p.speed} onchange={(e) => act(() => api.replaySpeed(+e.currentTarget.value))} disabled={busy}>
          {#each SPEEDS as s}<option value={s}>{s}&times;</option>{/each}
        </select>
      </label>
    {/if}
  {/if}
  {#if error}<span class="err">{error}</span>{/if}
</div>
<!-- END live replay bar -->

<style>
  .bar {
    flex: none; display: flex; align-items: center; flex-wrap: wrap; gap: 4px 12px; padding: 4px 16px 4px 20px; font-size: 15px;
    background: var(--amber-wash); border-bottom: 1px solid #e2c988; box-shadow: inset 4px 0 0 var(--amber-fill);
  }
  .what { color: var(--ink-2); }
  .field { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; color: var(--ink-2); }
  .field select { min-height: 30px; padding: 0 6px; font-size: 14px; color: var(--ink); }
  .run { max-width: 330px; }
  .seek { flex: 1 1 200px; min-width: 160px; accent-color: var(--blue); }
  .clock { font-size: 15px; white-space: nowrap; }
  .clock b { font-size: 19px; font-weight: 700; }
  .err { color: var(--stop); font-weight: 600; }
</style>
