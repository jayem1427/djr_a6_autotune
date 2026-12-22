<script lang="ts">
  // Developer tool (issue #7): one test move at a shorter bus cycle, to see
  // above the 500 Hz a 1 ms cycle can show. Writes nothing to a drive.
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { errUnit, trim } from '../lib/fmt';
  import SpectrumPlot from './SpectrumPlot.svelte';
  import type { DriveCycle, FastCaptureResult } from '../lib/types';

  let { axis, onclose }: { axis: string; onclose: () => void } = $props();

  let drives = $state.raw<DriveCycle[]>([]);
  let result = $state.raw<FastCaptureResult | null>(null);
  let cycle = $state(500);
  let atMachine = $state(false);
  let running = $state(false);
  let error = $state('');

  async function read() {
    try { drives = await api.driveCycles(); } catch (e) { error = msg(e); }
  }
  read();

  const normal = $derived(live.setup?.cycle_us ?? 1000);
  const vertical = $derived(!!live.setup?.axes.find((a) => a.name === axis)?.vertical);
  const min = $derived(Math.max(0, ...drives.map((d) => d.min_cycle_us ?? 0)));
  const allowed = (c: number) => c >= min && c < normal;
  const blocker = $derived(
    !live.connected ? 'Not connected.'
      : live.tuning ? 'A tune run is in progress.'
      : live.stopLatched ? 'Stop is latched.'
      : live.axes.some((a) => a.armed || a.enabled) ? 'Disarm every axis first.'
      : !allowed(cycle) ? `${cycle} µs is not available.` : '',
  );
  $effect(() => { if (live.stopLatched) atMachine = false; });

  async function start() {
    const confirmed = atMachine;
    atMachine = false; running = true; error = ''; result = null;
    try { result = await api.fastCapture(axis, cycle, confirmed); } catch (e) { error = msg(e); } finally { running = false; }
  }

  const SIGNALS = [
    { key: 'ferr_moving', label: 'Following error, moving' },
    { key: 'ferr_rest', label: 'Following error, at rest' },
    { key: 'torque_moving', label: 'Torque, moving', torque: true },
    { key: 'torque_rest', label: 'Torque, at rest', torque: true },
  ] as const;
</script>

<section class="fast">
  <div class="fhead">
    <h2>Fast capture, {axis}</h2>
    <button class="btn" onclick={onclose} disabled={running}>Back to the parameters</button>
  </div>
  <div class="cols">
    <div class="set">
      <table class="data">
        <thead><tr><th>Drive</th><th class="r">Minimum cycle</th><th>Sync types</th></tr></thead>
        <tbody>
          {#each drives as d (d.slave)}
            <tr>
              <td><span class="num">{d.slave}</span>{d.label ? ` ${d.label.replace('axis ', '')}` : ''}</td>
              <td class="r">{#if d.min_cycle_us}<span class="num">{trim(d.min_cycle_us, 1)}</span><span class="unit">&micro;s</span>{:else}not reported{/if}</td>
              <td class="small">{d.sync_types.join(', ') || 'not reported'}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      <div class="pick">
        <span id="fc-cycle">Bus cycle</span>
        <div class="seg" role="group" aria-labelledby="fc-cycle">
          {#each [500, 250] as c}<button class="num" aria-pressed={cycle === c} disabled={running || !allowed(c)} onclick={() => (cycle = c)}>{c} &micro;s</button>{/each}
        </div>
        <span class="small muted">shows up to {trim(500 / cycle, 0)} kHz</span>
      </div>
      <p>The bus reopens at {cycle} &micro;s for the travel check and one test move on {axis}. No gains are written.</p>
      <p>Diagnosis only: gains may not transfer to {trim(normal, 0)} &micro;s.</p>
      {#if vertical}<p class="note warn">{axis} is vertical and is switched off at the end: its brake has to hold it.</p>{/if}
      <label class="check"><input type="checkbox" bind:checked={atMachine} disabled={running} /> I am at the machine, the path is clear, and I can reach the E-stop.</label>
      <button class="btn primary big" onclick={start} disabled={running || !atMachine || !!blocker}>{running ? 'Running' : `Start: ${axis} moves now`}</button>
      {#if running && live.fastCapture}<p class="small"><span class="num">{live.fastCapture.step}/{live.fastCapture.of}</span> {live.fastCapture.message.replace(' us', ' µs')}</p>
      {:else if !running && blocker}<p class="small muted">{blocker}</p>{/if}
      {#if error}<p class="note error">{error}</p>{/if}
    </div>
    {#if result}
      {@const r = result}
      <div class="res">
      <div class="stats">
        <span>Cycle <b class="num">{r.cycle_us}</b><span class="unit">&micro;s</span></span>
        <span>Jitter, worst <b class="num">{trim(r.stats.jitter_us_max, 0)}</b><span class="unit">&micro;s</span></span>
        <span>Jitter, RMS <b class="num">{trim(r.stats.jitter_us_rms, 1)}</b><span class="unit">&micro;s</span></span>
        <span>Missed frames <b class="num">{r.stats.missed_frames ?? '?'}</b> of <b class="num">{r.stats.cycles}</b></span>
        <span>Late cycles <b class="num">{r.stats.late_cycles ?? '?'}</b></span>
      </div>
      <div class="plots">
        {#each SIGNALS as g (g.key)}
          {@const s = r.signals[g.key]}
          {@const torque = 'torque' in g}
          <div class="cell">
            <div class="chead">
              <strong>{g.label}</strong>
              <span class="small">
                {#if s.peak}above {trim(r.normal_nyquist_hz, 0)} Hz: <b class="num">{trim(s.peak.freq_hz, 0)}</b> Hz, <b class="num">{trim(s.peak.amp * (torque ? 1 : 1000), 3)}</b> {torque ? '%' : errUnit(r.unit)}, <b class="num">{trim(s.peak.prominence, 0)}</b>&times; the floor
                {:else}no peak above {trim(r.normal_nyquist_hz, 0)} Hz{/if}
              </span>
            </div>
            <div class="screen plot">
              <SpectrumPlot spectrum={s.spectrum} resonance={s.peak} judged={false} mark="peak" unit={r.unit} {torque} />
            </div>
          </div>
        {/each}
      </div>
      {#if r.files}<p class="small muted path">{r.files}</p>{/if}
      </div>
    {/if}
  </div>
</section>

<style>
  .fast { flex: 1; min-height: 0; display: flex; flex-direction: column; }
  .fhead { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 10px; }
  .fhead h2 { margin: 0; }
  .cols { flex: 1; min-height: 0; display: grid; grid-template-columns: 380px minmax(0, 1fr); gap: 28px; border-top: 2px solid var(--ink); padding-top: 10px; }
  .set { overflow: auto; min-height: 0; display: grid; gap: 12px; align-content: start; }
  .set p, .path { margin: 0; }
  .set table.data td { padding-top: 3px; padding-bottom: 3px; white-space: nowrap; }
  .set .btn.big { justify-self: start; }
  .pick { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .path { overflow-wrap: anywhere; }
  .res { min-width: 0; min-height: 0; display: flex; flex-direction: column; gap: 10px; }
  .stats { display: flex; flex-wrap: wrap; gap: 4px 22px; }
  .plots { flex: 1; min-height: 0; overflow: auto; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: repeat(2, minmax(190px, 1fr)); gap: 14px 20px; }
  .cell { min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .chead { display: flex; align-items: baseline; gap: 4px 12px; flex-wrap: wrap; }
  .plot { flex: 1; min-height: 0; overflow: hidden; }
  @media (max-width: 1500px) { .cols { grid-template-columns: 320px minmax(0, 1fr); gap: 18px; } }
</style>
