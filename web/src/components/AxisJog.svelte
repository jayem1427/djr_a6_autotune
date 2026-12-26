<script lang="ts">
  // One axis: arm, where it is, hold-to-move jog, and "Set zero here". Used on
  // Scope. (Tune has its own list and PositionPanel.)
  import { api } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { jog, JOG_STEPS } from '../lib/jog.svelte';
  import { errUnit, num, posDigits, unitLabel } from '../lib/fmt';
  import PositionBar from './PositionBar.svelte';
  import JogArrow from './JogArrow.svelte';
  import type { AxisState } from '../lib/types';

  let { a, tick = undefined }: {
    a: AxisState;
    /** Tune: a tick box in front of the axis. Left out elsewhere. */
    tick?: { checked: boolean; disabled?: boolean; onchange: () => void; note?: string };
  } = $props();

  const u = $derived(live.unitOf(a.name));
  const rel = $derived(a.pos - a.origin);
  const setup = $derived(live.setup?.axes.find((s) => s.name === a.name));
  const maxVel = $derived(setup?.max_vel);
  const kind = $derived(u === 'deg' ? 'rotary' : setup?.vertical ? 'vertical' : 'linear');
  const st = $derived(jog.stepOf(a.name));
  const speeds = $derived(jog.speedsOf(maxVel));
  const spKey = $derived(jog.speedKeyOf(a.name));
  const blocked = $derived(live.stopLatched || live.tuning);
  const busy = $derived(!!jog.pending[a.name]);
  const fixed = $derived(a.tunable === false);
</script>

<div class="axis" class:armed={a.armed} class:picked={tick?.checked}>
  <div class="id">
    {#if tick}
      <input type="checkbox" class="ck" checked={tick.checked} disabled={tick.disabled} onchange={tick.onchange} aria-label="Tune {a.name}" />
    {/if}
    <span class="nm">{a.name}</span>
    <button class="btn arm" class:primary={!a.armed} onclick={() => (a.armed ? jog.disarm(a.name) : jog.arm(a.name))}
      disabled={busy || (!a.armed && live.stopLatched) || (a.armed && (a.busy || live.tuning))}
      title={a.armed ? 'Switch the drive off' : 'Switch the drive on. It holds position.'}>
      {a.armed ? 'Disarm' : 'Arm'}
    </button>
  </div>
  <div class="where">
    <div class="pos num" class:off={!a.armed}>
      {a.armed ? num(rel, posDigits(u), true) : '--'}<span class="unit">{unitLabel(u)} from zero</span>
    </div>
    <PositionBar travel={a.travel} rel={a.armed ? rel : 0} zeroSet={!!a.zero_set} unit={u} limits={a.limits} live={a.armed} />
    {#if a.gang}
      <div class="small muted">
        Second drive {a.gang.slave}{a.gang.direction < 0 ? ', reversed' : ''}.
        Racking <span class="num">{a.gang.racking != null ? num(a.gang.racking * 1000, 1, true) : '--'}</span> {errUnit(u)},
        peak <span class="num">{a.gang.racking_peak != null ? num(a.gang.racking_peak * 1000, 1) : '--'}</span>,
        stop at <span class="num">{num(a.gang.racking_limit * 1000, 0)}</span> {errUnit(u)}.
      </div>
      {#if !a.armed && !a.enabled && !a.gang.enabled && a.gang.racking != null && Math.abs(a.gang.racking) > a.gang.racking_limit}
        <p class="note warn">
          Racking over limit. Square the axis by hand, then
          <button class="btn sm" disabled={busy}
            title="Racking reference = present position of both sides. Only after squaring."
            onclick={() => jog.act(a.name, () => api.rebaseGang(a.name))}>Set as square</button>
        </p>
      {/if}
    {/if}
  </div>
  <div class="jog">
    {#each [-1, 1] as dir}
      <button class="btn big num" class:held={jog.holding?.axis === a.name && jog.holding.dir === dir}
        onclick={() => jog.step(a.name, dir, maxVel)}
        onpointerdown={(e) => jog.holdStart(a.name, dir, maxVel, e)} onpointerup={jog.holdEnd} onpointercancel={jog.holdEnd}
        onlostpointercapture={jog.holdEnd} oncontextmenu={(e) => e.preventDefault()}
        disabled={!a.armed || blocked || (busy && st !== 0)}
        title={!a.armed ? 'Arm the axis first' : st === 0 ? 'Hold to move, let go to stop' : undefined}
        aria-label={st === 0 ? `Hold to jog ${a.name} ${dir < 0 ? 'negative' : 'positive'}` : `Jog ${a.name} ${dir < 0 ? 'negative' : 'positive'} by ${st} ${unitLabel(u)}`}>
        <span class="sgn">{dir < 0 ? '−' : '+'}</span><JogArrow {dir} {kind} size={26} />{#if st !== 0}<span class="stp">{st}</span>{/if}
      </button>
    {/each}
  </div>
  <div class="pick">
    <span class="pair">
      <span class="label">Jog</span>
      <span class="seg" role="group" aria-label="{a.name} jog mode">
        {#each JOG_STEPS as s}<button class="num" aria-pressed={st === s} onclick={() => jog.pick(a.name, { step: s })}>{s === 0 ? 'Hold' : `${s} ${unitLabel(u)}`}</button>{/each}
      </span>
    </span>
    <span class="pair">
      <span class="label">Speed</span>
      <span class="seg" role="group" aria-label="{a.name} jog speed">
        {#each (['slow', 'fast'] as const) as k}<button aria-pressed={spKey === k} onclick={() => jog.pick(a.name, { speed: k })}
          title="{speeds[k]} {unitLabel(u)}/s">{k === 'slow' ? 'Slow' : 'Fast'}</button>{/each}
      </span>
      <span class="small muted num">{speeds[spKey]} {unitLabel(u)}/s</span>
    </span>
    <span class="pair zero">
      <button class="btn sm" class:primary={a.armed && !a.zero_set} onclick={() => jog.setZero(a.name)} disabled={!a.armed || a.busy || blocked || busy}
        title="This spot becomes zero. The run moves inside the tuning window around it. The drive stays on.">Set zero here</button>
      {#if fixed}<span class="tag">jog only</span>
      {:else if !a.armed}<span class="tag">not armed</span>
      {:else if a.zero_set}<span class="tag ok">zero set</span>
      {:else}<span class="tag warn">zero not set</span>{/if}
    </span>
  </div>
  {#if tick?.note}<p class="small muted msg">{tick.note}</p>{/if}
  {#if jog.warns[a.name] && a.armed}
    <p class="note warn msg">
      <span>{jog.warns[a.name]}</span><span class="spacer"></span>
      <button class="btn sm quiet" onclick={() => (jog.warns = { ...jog.warns, [a.name]: '' })}>Dismiss</button>
    </p>
  {/if}
  {#if jog.errors[a.name] || a.error || a.fault}
    <p class="note error msg">
      <span>{jog.errors[a.name] || a.error || 'Drive fault'}</span><span class="spacer"></span>
      {#if jog.errors[a.name]}<button class="btn sm quiet" onclick={() => (jog.errors = { ...jog.errors, [a.name]: '' })}>Dismiss</button>{/if}
    </p>
  {/if}
</div>

<style>
  .axis {
    display: grid; grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 20px; align-items: center;
    padding: 12px 0 11px; border-bottom: 1px solid var(--rule);
  }
  .id { display: flex; align-items: center; gap: 12px; }
  .id .ck { width: 22px; height: 22px; flex: none; }
  .id .nm { font-size: 40px; font-weight: 600; line-height: 1; width: 36px; }
  .arm { min-width: 84px; }
  .where { display: grid; gap: 7px; min-width: 0; }
  .pos { font-size: 26px; line-height: 1; white-space: pre; }
  .pos.off { color: var(--ink-3); }
  .pos .unit { font-family: var(--sans); font-size: 14px; }
  .jog { display: grid; grid-template-columns: 82px 82px; gap: 6px; }
  .jog .btn { position: relative; padding: 0; min-height: 48px; touch-action: none; user-select: none; display: inline-flex; align-items: center; justify-content: center; gap: 4px; }
  .jog .btn .sgn { position: absolute; top: 3px; left: 7px; font-size: 12px; line-height: 1; color: var(--ink-3); }
  .jog .btn .stp { font-size: 13px; }
  .jog .btn.held, .jog .btn.held:hover:not(:disabled) { background: var(--ink); color: var(--panel); border-color: var(--ink); }
  .jog .btn.held .sgn { color: inherit; opacity: 0.7; }
  .pick { grid-column: 2 / -1; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; margin-top: 8px; }
  .pair { display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; }
  .pair.zero { margin-left: auto; }
  .pick .seg button { min-height: 28px; padding: 0 9px; font-size: 14px; }
  .msg { grid-column: 1 / -1; margin-top: 8px; align-items: center; }
  @media (max-width: 1500px) {
    .axis { column-gap: 14px; padding: 9px 0 8px; }
    .id .nm { font-size: 34px; width: 30px; }
    .jog { grid-template-columns: 70px 70px; }
    .jog .btn { min-height: 44px; }
  }
</style>
