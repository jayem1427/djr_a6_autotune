<script lang="ts">
  // Every axis on one line: tick to include it in the run, state, its own jog
  // keys (or Arm while it is off) and position, so every axis can be walked
  // from one screen (issue #20). Clicking a line opens that axis in the
  // position panel below, where its zero and tuning window are set.
  import { tick } from 'svelte';
  import { live } from '../lib/live.svelte';
  import { jog, JOG_STEPS } from '../lib/jog.svelte';
  import { num, posDigits, unitLabel } from '../lib/fmt';
  import JogArrow from './JogArrow.svelte';
  import type { AxisState } from '../lib/types';

  let { selected = $bindable(''), ticked, ontick }: {
    selected: string; ticked: string[]; ontick: (name: string) => void;
  } = $props();

  function stateOf(a: AxisState): [string, string] {
    if (a.tunable === false) return [a.armed ? 'jog only' : 'off, jog only', ''];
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

  // Arm and the jog keys come and go with the drive (Arm, STOP). When the one
  // that has the keyboard goes, the keyboard stays on its line: on the page
  // itself the next Up / Down would jog a vertical axis.
  let at = ''; // the line that has the keyboard, '' = none
  const onLine = (e: FocusEvent) => { at = (e.target as HTMLElement).closest('.row')?.id ?? ''; };
  const offLine = (e: FocusEvent) => { const t = e.target as HTMLButtonElement; if (t.isConnected && !t.disabled) at = ''; };
  $effect(() => {
    for (const a of live.axes) { void a.armed; void jog.pending[a.name]; }
    void blocked;
    tick().then(() => {
      const el = document.activeElement as HTMLButtonElement | null;
      if (at && (!el || el === document.body || el.disabled)) document.getElementById(at)?.focus();
    });
  });

  const setupOf = (name: string) => live.setup?.axes.find((s) => s.name === name);
  const kindOf = (a: AxisState) => (live.unitOf(a.name) === 'deg' ? 'rotary' : setupOf(a.name)?.vertical ? 'vertical' : 'linear');
  const blocked = $derived(live.stopLatched || live.tuning);
  // One jog mode and one speed for every axis, picked once under the list.
  const ref = $derived(live.axis(selected) ?? live.axes[0]);
  const st = $derived(ref ? jog.stepOf(ref.name) : 0);
  const spKey = $derived(ref ? jog.speedKeyOf(ref.name) : 'slow');
  const pickAll = (what: { step?: number; speed?: 'slow' | 'fast' }) => { for (const a of live.axes) jog.pick(a.name, what); };
  const speedText = $derived.by(() => {
    const seen = new Map<string, number>();
    for (const a of live.axes) {
      const u = unitLabel(live.unitOf(a.name));
      const v = jog.speedsOf(setupOf(a.name)?.max_vel)[spKey];
      if (!seen.has(u) || v < seen.get(u)!) seen.set(u, v);
    }
    return [...seen].map(([u, v]) => `${v} ${u}/s`).join(', ');
  });
</script>

<div class="al" role="listbox" aria-label="Axes" tabindex="-1" onkeydown={key} onfocusin={onLine} onfocusout={offLine}>
  {#each live.axes as a (a.name)}
    {@const [txt, cls] = stateOf(a)}
    {@const u = live.unitOf(a.name)}
    {@const maxVel = setupOf(a.name)?.max_vel}
    {@const busy = !!jog.pending[a.name]}
    {@const can = a.armed && !blocked && !(busy && jog.stepOf(a.name) !== 0)}
    <div id="axrow-{a.name}" class="row" class:sel={selected === a.name} role="option" aria-selected={selected === a.name}
      tabindex={selected === a.name ? 0 : -1} onclick={() => (selected = a.name)}
      onkeydown={(e) => { if (e.key === ' ' && e.target === e.currentTarget) { e.preventDefault(); if (a.tunable !== false) ontick(a.name); } }}>
      <input type="checkbox" class="ck" checked={ticked.includes(a.name)} disabled={a.tunable === false}
        onclick={(e) => e.stopPropagation()} onchange={() => ontick(a.name)} aria-label="Tune {a.name}" title="Include {a.name} in the run" />
      <span class="nm">{a.name}</span>
      <span class="tag {cls}">{txt}</span>
      <span class="jog" role="group" aria-label="Jog {a.name}">
        {#if a.armed}
          {#each [-1, 1] as dir}
            {@const s = jog.stepOf(a.name)}
            <button class="btn jk" class:held={jog.holding?.axis === a.name && jog.holding.dir === dir}
              onclick={(e) => { e.stopPropagation(); selected = a.name; jog.step(a.name, dir, maxVel); }}
              onpointerdown={(e) => { selected = a.name; jog.holdStart(a.name, dir, maxVel, e); }} onpointerup={jog.holdEnd} onpointercancel={jog.holdEnd}
              onlostpointercapture={jog.holdEnd} oncontextmenu={(e) => e.preventDefault()}
              disabled={!can}
              title={s === 0 ? 'Hold to move, release to stop' : `${dir < 0 ? '−' : '+'}${s} ${unitLabel(u)}`}
              aria-label={s === 0 ? `Hold to jog ${a.name} ${dir < 0 ? 'negative' : 'positive'}` : `Jog ${a.name} ${dir < 0 ? 'negative' : 'positive'} by ${s} ${unitLabel(u)}`}>
              <span class="sgn">{dir < 0 ? '−' : '+'}</span><JogArrow {dir} kind={kindOf(a)} size={20} />
            </button>
          {/each}
        {:else}
          <button class="btn sm arm" onclick={(e) => { e.stopPropagation(); selected = a.name; jog.arm(a.name); }}
            disabled={busy || live.stopLatched || live.tuning} title="Drive on, holding position. No motion.">Arm</button>
        {/if}
      </span>
      <span class="pos num" class:off={!a.armed}>{a.armed ? num(a.pos - a.origin, posDigits(u), true) : '--'}<span class="unit">{unitLabel(u)}</span></span>
      <span class="chev" aria-hidden="true"></span>
    </div>
  {/each}
</div>
{#if live.axes.some((a) => a.armed)}
  <div class="picks">
    <span class="label">Jog</span>
    <span class="seg" role="group" aria-label="Jog mode, every axis">
      {#each JOG_STEPS as s}<button class="num" aria-pressed={st === s} onclick={() => pickAll({ step: s })}>{s === 0 ? 'Hold' : String(s)}</button>{/each}
    </span>
    <span class="label">Speed</span>
    <span class="seg" role="group" aria-label="Jog speed, every axis">
      {#each (['slow', 'fast'] as const) as k}<button aria-pressed={spKey === k} onclick={() => pickAll({ speed: k })}>{k === 'slow' ? 'Slow' : 'Fast'}</button>{/each}
    </span>
    <span class="small muted num">{speedText}</span>
    <span class="spacer"></span>
    {#if ref}<span class="small muted kbd"><kbd>←</kbd><kbd>→</kbd> {ref.name}</span>{/if}
  </div>
{/if}

<style>
  .al { display: grid; border-top: 1px solid var(--rule); }
  .row {
    display: grid; grid-template-columns: 22px 34px minmax(0, 1fr) auto minmax(118px, auto) 14px; align-items: center; gap: 12px;
    min-height: 50px; padding: 0 12px 0 10px; border-bottom: 1px solid var(--rule); cursor: pointer; position: relative;
  }
  .row:hover { background: var(--panel-raised); }
  .row.sel { background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .row:focus-visible { outline: none; box-shadow: inset 0 0 0 2px var(--blue); }
  .ck { width: 20px; height: 20px; margin: 0; accent-color: var(--blue); cursor: pointer; }
  .nm { font-size: 24px; font-weight: 700; line-height: 1; }
  .tag { justify-self: start; }
  .jog { display: flex; gap: 6px; justify-content: flex-end; min-width: 134px; }
  .jk {
    position: relative; width: 64px; min-height: 40px; padding: 0; touch-action: none; user-select: none;
    transition: background-color 80ms, color 80ms;
  }
  .jk .sgn { position: absolute; top: 2px; left: 5px; font-family: var(--num); font-size: 11px; line-height: 1; color: var(--ink-3); }
  .jk.held, .jk.held:hover:not(:disabled) { background: var(--ink); color: var(--panel); border-color: var(--ink); box-shadow: inset 0 2px 6px rgb(0 0 0 / 0.35); }
  .jk.held .sgn { color: inherit; opacity: 0.7; }
  .arm { min-width: 134px; }
  .pos { font-size: 18px; white-space: pre; text-align: right; }
  .pos.off { color: var(--ink-3); }
  .chev { width: 8px; height: 8px; border-right: 2px solid var(--ink-3); border-top: 2px solid var(--ink-3); transform: rotate(45deg); }
  .row.sel .chev { border-color: var(--blue); }
  .picks { display: flex; align-items: center; gap: 8px 10px; flex-wrap: wrap; padding: 8px 2px 0; }
  .picks .seg button { min-height: 30px; padding: 0 12px; font-size: 14px; }
  .picks .spacer { flex: 1; }
  .kbd { display: inline-flex; align-items: center; gap: 3px; }
  .kbd kbd { font-family: var(--num); font-size: 12px; padding: 0 5px; border: 1px solid var(--edge); border-bottom-width: 2px; border-radius: 3px; background: var(--panel-raised); }
</style>
