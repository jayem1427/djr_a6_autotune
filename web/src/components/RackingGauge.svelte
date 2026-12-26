<script lang="ts">
  // Racking of a gantry axis: second drive minus first, against the stop
  // limit, as a centre-zero bar. Peak since arm as a tick on each side.
  import { errUnit, num } from '../lib/fmt';
  import type { GangState, Unit } from '../lib/types';

  let { gang, unit = 'mm', lead }: { gang: GangState; unit?: Unit | string; lead: number } = $props();

  const lim = $derived(gang.racking_limit > 0 ? gang.racking_limit : 1);
  const r = $derived(gang.racking);
  const frac = $derived(r == null ? 0 : Math.max(-1, Math.min(1, r / lim)));
  const peak = $derived(gang.racking_peak == null ? null : Math.min(1, Math.abs(gang.racking_peak) / lim));
  const level = $derived(Math.abs(frac) >= 0.75 ? 'bad' : Math.abs(frac) >= 0.4 ? 'warn' : 'ok');
  const eu = $derived(errUnit(unit as Unit));
</script>

<div class="rg" title="Racking: position of drive {gang.slave} minus drive {lead}. The bus stops at ±{num(lim * 1000, 0)} {eu}.">
  <span class="k">Racking</span>
  <span class="drv num">{lead}<span class="lk" aria-hidden="true"></span>{gang.slave}{gang.direction < 0 ? ' mir' : ''}</span>
  <div class="bar" role="meter" aria-label="Racking" aria-valuemin={-lim * 1000} aria-valuemax={lim * 1000} aria-valuenow={r == null ? undefined : r * 1000}>
    <span class="zero"></span>
    {#if peak != null}
      <span class="pk" style="left: {50 - peak * 50}%"></span>
      <span class="pk" style="left: {50 + peak * 50}%"></span>
    {/if}
    <span class="fill {level}" style="left: {frac < 0 ? 50 + frac * 50 : 50}%; width: {Math.abs(frac) * 50}%"></span>
  </div>
  <span class="v num">{r != null ? num(r * 1000, 1, true) : '--'}<span class="unit">{eu}</span></span>
  <span class="lim num">±{num(lim * 1000, 0)}</span>
</div>

<style>
  .rg { display: grid; grid-template-columns: auto auto minmax(80px, 1fr) 84px auto; align-items: center; gap: 10px; }
  .k { font-size: 14px; font-weight: 600; color: var(--ink-2); }
  .drv { display: inline-flex; align-items: center; gap: 4px; font-size: 13px; color: var(--ink-2); }
  .lk { width: 12px; height: 6px; border: 2px solid var(--blue); border-radius: 4px; }
  .bar { position: relative; height: 12px; background: var(--screen); border-radius: 6px; overflow: hidden; }
  .zero { position: absolute; left: 50%; top: 0; bottom: 0; width: 1px; background: var(--screen-dim); }
  .fill { position: absolute; top: 2px; bottom: 2px; border-radius: 3px; transition: left 0.12s linear, width 0.12s linear; }
  .fill.ok { background: var(--v-stable); }
  .fill.warn { background: var(--v-ringing); }
  .fill.bad { background: var(--v-fault); }
  .pk { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background: var(--screen-ink); opacity: 0.55; }
  .v { font-size: 15px; text-align: right; white-space: pre; }
  .lim { font-size: 12.5px; color: var(--ink-3); }
</style>
