<script lang="ts">
  // Where the axis is against its tuning window, drawn like a dimension.
  // Before Set zero here the window rides on the pointer: it shows where the
  // window lands if the zero is set now. After it, the window stays put and
  // the pointer moves; outside it the band turns amber. The view widens by
  // itself as the axis is jogged away, so the pointer never leaves the bar.
  import { num, trim, unitLabel } from '../lib/fmt';
  import type { Unit } from '../lib/types';

  let { travel, rel, zeroSet, live = true, unit = 'mm', limits = { neg: false, pos: false } }: {
    travel: [number, number]; rel: number; zeroSet: boolean; live?: boolean; unit?: Unit;
    limits?: { neg: boolean; pos: boolean };
  } = $props();

  // Window in "from zero" units. Riding: centred on the pointer.
  const lo = $derived(zeroSet ? travel[0] : rel + travel[0]);
  const hi = $derived(zeroSet ? travel[1] : rel + travel[1]);
  const zero = $derived(zeroSet ? 0 : rel);
  const span = $derived(Math.max(hi - lo, 1e-6));
  // View: the window plus a margin, grown in round steps to keep the pointer in.
  const view = $derived.by(() => {
    const mid = (lo + hi) / 2;
    let half = span * 0.8;
    const need = Math.abs(rel - mid) + span * 0.15;
    while (half < need) half *= 2;
    return [mid - half, mid + half] as const;
  });
  const pct = (v: number) => Math.min(100, Math.max(0, ((v - view[0]) / (view[1] - view[0])) * 100));
  const outside = $derived(zeroSet && (rel < travel[0] - 1e-3 || rel > travel[1] + 1e-3));
  const digits = $derived(unit === 'deg' ? 1 : 2);
  const u = $derived(unitLabel(unit));
</script>

<div class="pb" class:idle={!live} class:riding={!zeroSet} class:outside role="img"
  aria-label={`Tuning window ${trim(travel[0], 3)} to ${trim(travel[1], 3)} ${u}${zeroSet ? ', zero set' : ', zero not set'}, axis at ${trim(rel, 3)}`}>
  <div class="track">
    <i class="base"></i>
    {#if live}
      <i class="band" style:left="{pct(lo)}%" style:width="{pct(hi) - pct(lo)}%"></i>
      <i class="datum" style:left="{pct(zero)}%"></i>
      <i class="ptr" style:left="{pct(rel)}%"></i>
    {/if}
    {#if limits.neg}<i class="stop l" title="Negative limit input active"></i>{/if}
    {#if limits.pos}<i class="stop r" title="Positive limit input active"></i>{/if}
  </div>
  <div class="scale num">
    {#if live && pct(hi) - pct(lo) < 22}
      <span class="dim" style:left="{(pct(lo) + pct(hi)) / 2}%">{num(travel[0], digits)} / {num(travel[1], digits, true)}<span class="unit">{u}</span></span>
    {:else if live}
      <span class="dim" style:left="{pct(lo)}%">{num(travel[0], digits)}</span>
      <span class="dim r" style:left="{pct(hi)}%">{num(travel[1], digits, true)}<span class="unit">{u}</span></span>
    {:else}
      <span class="dim idle-txt">window {num(travel[0], digits)} to {num(travel[1], digits, true)} {u}</span>
    {/if}
  </div>
</div>

<style>
  .pb { min-width: 0; }
  .track { position: relative; height: 30px; margin: 0 8px; }
  .base { position: absolute; left: -8px; right: -8px; top: 18px; height: 1px; background: var(--edge); }
  .band {
    position: absolute; top: 12px; height: 13px; background: rgba(27, 82, 156, 0.16);
    border-left: 2px solid var(--ink); border-right: 2px solid var(--ink);
    transition: left 0.08s linear, width 0.2s ease;
  }
  .riding .band { background: repeating-linear-gradient(90deg, rgba(27, 82, 156, 0.14) 0 6px, transparent 6px 10px); border-color: var(--ink-3); }
  .outside .band { background: var(--amber-wash); border-color: var(--amber); }
  .datum {
    position: absolute; top: 25px; width: 0; height: 0; margin-left: -6px;
    border-left: 6px solid transparent; border-right: 6px solid transparent; border-bottom: 8px solid var(--ink);
    transition: left 0.08s linear;
  }
  .riding .datum { border-bottom-color: var(--ink-3); }
  .ptr {
    position: absolute; top: 0; width: 14px; height: 12px; margin-left: -7px; background: var(--blue);
    clip-path: polygon(0 0, 100% 0, 50% 100%); transition: left 0.08s linear;
  }
  .outside .ptr { background: var(--amber); }
  .stop { position: absolute; top: 4px; bottom: 0; width: 6px; background: var(--stop); }
  .stop.l { left: -8px; } .stop.r { right: -8px; }
  .scale { position: relative; height: 17px; margin: 0 8px; font-size: 12.5px; color: var(--ink-2); }
  .dim { position: absolute; top: 0; transform: translateX(-50%); white-space: nowrap; transition: left 0.08s linear; }
  .riding .dim { color: var(--ink-3); }
  .idle-txt { position: static; transform: none; color: var(--ink-3); }
  .scale .unit { font-size: 11px; }
  @media (prefers-reduced-motion: reduce) { .band, .datum, .ptr, .dim { transition: none; } }
</style>
