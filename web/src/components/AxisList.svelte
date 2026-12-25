<script lang="ts">
  // Every axis on one line: tick to include it in the run, state, position.
  // Clicking a line opens that axis in the position panel below.
  import { live } from '../lib/live.svelte';
  import { num, posDigits, unitLabel } from '../lib/fmt';
  import type { AxisState } from '../lib/types';

  let { selected = $bindable(''), ticked, ontick }: {
    selected: string; ticked: string[]; ontick: (name: string) => void;
  } = $props();

  function stateOf(a: AxisState): [string, string] {
    if (a.tunable === false) return ['jog only', ''];
    if (a.fault) return ['fault', 'bad'];
    if (!a.armed) return ['off', ''];
    const rel = a.pos - a.origin;
    if (a.zero_set && (rel < a.travel[0] - 1e-3 || rel > a.travel[1] + 1e-3)) return ['outside window', 'warn'];
    if (a.zero_set) return ['ready', 'ok'];
    return ['zero not set', 'warn'];
  }
  function key(e: KeyboardEvent) {
    if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
    const names = live.axes.map((a) => a.name);
    const i = names.indexOf(selected);
    const next = names[Math.max(0, Math.min(names.length - 1, i + (e.key === 'ArrowDown' ? 1 : -1)))];
    if (next) { selected = next; e.preventDefault(); (document.getElementById(`axrow-${next}`) as HTMLElement | null)?.focus(); }
  }
</script>

<div class="al" role="listbox" aria-label="Axes" tabindex="-1" onkeydown={key}>
  {#each live.axes as a (a.name)}
    {@const [txt, cls] = stateOf(a)}
    {@const u = live.unitOf(a.name)}
    <div id="axrow-{a.name}" class="row" class:sel={selected === a.name} role="option" aria-selected={selected === a.name}
      tabindex={selected === a.name ? 0 : -1} onclick={() => (selected = a.name)}
      onkeydown={(e) => { if (e.key === ' ' && e.target === e.currentTarget) { e.preventDefault(); if (a.tunable !== false) ontick(a.name); } }}>
      <input type="checkbox" class="ck" checked={ticked.includes(a.name)} disabled={a.tunable === false}
        onclick={(e) => e.stopPropagation()} onchange={() => ontick(a.name)} aria-label="Tune {a.name}" title="Include {a.name} in the run" />
      <span class="nm">{a.name}</span>
      <span class="tag {cls}">{txt}</span>
      <span class="pos num" class:off={!a.armed}>{a.armed ? num(a.pos - a.origin, posDigits(u), true) : '--'}<span class="unit">{unitLabel(u)}</span></span>
      <span class="chev" aria-hidden="true"></span>
    </div>
  {/each}
</div>

<style>
  .al { display: grid; border-top: 1px solid var(--rule); }
  .row {
    display: grid; grid-template-columns: 22px 34px minmax(0, 1fr) auto 14px; align-items: center; gap: 12px;
    min-height: 42px; padding: 0 12px 0 10px; border-bottom: 1px solid var(--rule); cursor: pointer; position: relative;
  }
  .row:hover { background: var(--panel-raised); }
  .row.sel { background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .row:focus-visible { outline: none; box-shadow: inset 0 0 0 2px var(--blue); }
  .ck { width: 20px; height: 20px; margin: 0; accent-color: var(--blue); cursor: pointer; }
  .nm { font-size: 24px; font-weight: 700; line-height: 1; }
  .tag { justify-self: start; }
  .pos { font-size: 18px; white-space: pre; text-align: right; }
  .pos.off { color: var(--ink-3); }
  .chev { width: 8px; height: 8px; border-right: 2px solid var(--ink-3); border-top: 2px solid var(--ink-3); transform: rotate(45deg); }
  .row.sel .chev { border-color: var(--blue); }
</style>
