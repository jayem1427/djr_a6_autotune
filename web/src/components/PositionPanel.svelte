<script lang="ts">
  // Position one axis before a run, like a pendant: arm, hold an arrow (or the
  // arrow keys) to walk it anywhere in the jog range, then Set zero here to
  // drop the tuning window where it stands. Jogging is not boxed into the
  // window (issue #13): the window is only where the run moves.
  import { untrack } from 'svelte';
  import { api } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { jog, JOG_STEPS } from '../lib/jog.svelte';
  import { errUnit, num, posDigits, trim, unitLabel } from '../lib/fmt';
  import PositionBar from './PositionBar.svelte';
  import RackingGauge from './RackingGauge.svelte';
  import JogArrow from './JogArrow.svelte';
  import type { AxisState } from '../lib/types';

  let { a, keys = true, jogKeys = true }: {
    a: AxisState; /** Arrow keys jog this axis while held. */ keys?: boolean;
    /** The on-screen jog keys. Off on Tune, where every axis has its own in the axes list (issue #20). */ jogKeys?: boolean;
  } = $props();

  const unit = $derived(live.unitOf(a.name));
  const u = $derived(unitLabel(unit));
  const rel = $derived(a.pos - a.origin);
  const setup = $derived(live.setup?.axes.find((s) => s.name === a.name));
  const maxVel = $derived(setup?.max_vel);
  const st = $derived(jog.stepOf(a.name));
  const speeds = $derived(jog.speedsOf(maxVel));
  const spKey = $derived(jog.speedKeyOf(a.name));
  const kind = $derived(unit === 'deg' ? 'rotary' : setup?.vertical ? 'vertical' : 'linear');
  const blocked = $derived(live.stopLatched || live.tuning);
  const busy = $derived(!!jog.pending[a.name]);
  const fixed = $derived(a.tunable === false);
  const zeroSet = $derived(!!a.zero_set);
  const outside = $derived(zeroSet && (rel < a.travel[0] - 1e-3 || rel > a.travel[1] + 1e-3));
  const range = $derived(a.jog_range ?? [-500, 500]);
  const canJog = $derived(a.armed && !blocked && !(busy && st !== 0));

  // Window sizes: edited here, saved on Enter or when the field is left.
  let wNeg = $state(0), wPos = $state(0);
  let editing = $state(false);
  $effect(() => { if (!editing) { wNeg = -a.travel[0]; wPos = a.travel[1]; } });
  async function saveWindow() {
    editing = false;
    if (!(wNeg >= 0 && wPos >= 0 && wNeg + wPos > 0)) { wNeg = -a.travel[0]; wPos = a.travel[1]; return; }
    if (wNeg === -a.travel[0] && wPos === a.travel[1]) return;
    if (await jog.setWindow(a.name, wNeg, wPos)) live.loadSetup();
  }
  // Measure the room: jog to a safe end, then make that side of the window reach it.
  async function markEnd(side: number) {
    const d = Math.ceil(Math.abs(rel) * 100) / 100; // the spot itself stays inside
    if (!(d > 0)) return;
    const neg = side < 0 ? d : -a.travel[0], pos = side > 0 ? d : a.travel[1];
    if (await jog.setWindow(a.name, neg, pos)) live.loadSetup();
  }
  const enter = (e: KeyboardEvent) => { if (e.key === 'Enter') (e.currentTarget as HTMLInputElement).blur(); };

  // The panel is reused when another axis is opened: a jog of the last one ends there.
  $effect(() => { const name = a.name; untrack(() => jog.holdEndUnless(name)); });

  // Arrow keys: hold to move (Hold mode), or one step per press. Letting go is
  // handled in lib/jog, for whatever axis moves by then.
  $effect(() => {
    if (!keys) return;
    const typing = (t: EventTarget | null) => t instanceof HTMLElement && !!t.closest('input, select, textarea, [contenteditable]');
    // Left/right on every axis; up/down too on a vertical one, where the buttons point that way.
    const dirOf = (k: string) => (k === 'ArrowLeft' ? -1 : k === 'ArrowRight' ? 1
      : kind === 'vertical' && k === 'ArrowDown' ? -1 : kind === 'vertical' && k === 'ArrowUp' ? 1 : 0);
    const down = (e: KeyboardEvent) => {
      const dir = dirOf(e.key);
      // Somebody else's key press (the axes list, the gain ladder walk with the
      // same keys) never also moves an axis.
      if (e.defaultPrevented) return;
      if (!dir || typing(e.target) || e.altKey || e.ctrlKey || e.metaKey) return;
      if (document.querySelector('dialog[open]')) return;
      e.preventDefault();
      if (e.repeat || !canJog) return;
      if (jog.stepOf(a.name) === 0) jog.holdStart(a.name, dir, maxVel);
      else jog.step(a.name, dir, maxVel);
    };
    window.addEventListener('keydown', down);
    return () => { window.removeEventListener('keydown', down); jog.holdEnd(); };
  });
</script>

<section class="pp" aria-label="Position {a.name}">
  <header>
    <span class="nm">{a.name}</span>
    {#if a.armed}
      <span class="pos num">{num(rel, posDigits(unit), true)}</span><span class="u">{u}</span>
      <span class="from muted">from {zeroSet ? 'zero' : 'arm point'}</span>
    {/if}
    <span class="spacer"></span>
    {#if fixed}<span class="tag">jog only</span>
    {:else if !a.armed}<span class="tag">off</span>
    {:else if outside}<span class="tag warn">outside window</span>
    {:else if zeroSet}<span class="tag ok">zero set</span>
    {:else}<span class="tag warn">zero not set</span>{/if}
    {#if a.armed}
      <button class="btn sm" onclick={() => jog.disarm(a.name)} disabled={busy || a.busy || live.tuning}
        title="Switch the drive off">Switch off</button>
    {/if}
  </header>

  {#if !a.armed}
    <div class="off">
      <button class="btn primary big" onclick={() => jog.arm(a.name)} disabled={busy || live.stopLatched}>Arm {a.name}</button>
      <span class="muted">{a.gang ? `Drives ${a.slave} and ${a.gang.slave} on together` : "Drive on"}, holding position. No motion.</span>
    </div>
  {:else}
    <PositionBar travel={a.travel} {rel} {zeroSet} limits={a.limits} {unit} />

    {#if jogKeys}
    <div class="jogrow">
      <div class="keys">
        {#each [-1, 1] as dir}
          <button class="btn jk num" class:held={jog.holding?.axis === a.name && jog.holding.dir === dir}
            onclick={() => jog.step(a.name, dir, maxVel)}
            onpointerdown={(e) => jog.holdStart(a.name, dir, maxVel, e)} onpointerup={jog.holdEnd} onpointercancel={jog.holdEnd}
            onlostpointercapture={jog.holdEnd} oncontextmenu={(e) => e.preventDefault()}
            disabled={!canJog}
            title={st === 0 ? 'Hold to move, release to stop' : undefined}
            aria-label={st === 0 ? `Hold to jog ${a.name} ${dir < 0 ? 'negative' : 'positive'}` : `Jog ${a.name} ${dir < 0 ? 'negative' : 'positive'} by ${st} ${u}`}>
            <span class="sgn">{dir < 0 ? '−' : '+'}</span>
            <JogArrow {dir} {kind} size={30} />
            {#if st !== 0}<span class="stp">{st} {u}</span>{/if}
          </button>
        {/each}
      </div>
      <div class="picks">
        <span class="label">Jog</span>
        <span class="seg" role="group" aria-label="{a.name} jog mode">
          {#each JOG_STEPS as s}<button class="num" aria-pressed={st === s} onclick={() => jog.pick(a.name, { step: s })}>{s === 0 ? 'Hold' : `${s} ${u}`}</button>{/each}
        </span>
        <span class="small muted kbd">{#if keys}{#if kind === 'vertical'}<kbd>↓</kbd><kbd>↑</kbd>{:else}<kbd>←</kbd><kbd>→</kbd>{/if} keys{/if}</span>
        <span class="label">Speed</span>
        <span class="seg" role="group" aria-label="{a.name} jog speed">
          {#each (['slow', 'fast'] as const) as k}<button aria-pressed={spKey === k} onclick={() => jog.pick(a.name, { speed: k })}
            title="{speeds[k]} {u}/s">{k === 'slow' ? 'Slow' : 'Fast'}</button>{/each}
        </span>
        <span class="small muted num">{speeds[spKey]} {u}/s</span>
      </div>
    </div>
    {/if}

    <div class="zerorow">
      <span class="label">Tuning window</span>
      <label class="win" title="How far a run may move {a.name} toward minus from zero">
        <span class="sgn">−</span>
        <input class="input num" type="number" min="0" step="any" bind:value={wNeg} disabled={busy || blocked}
          onfocus={() => (editing = true)} onblur={saveWindow} onkeydown={enter} aria-label="{a.name} tuning window, minus side" />
        <button class="btn sm quiet here" onclick={() => markEnd(-1)} disabled={!zeroSet || rel > -0.01 || busy || blocked || a.busy}
          title="Minus side of the window = distance from zero to here">here</button>
      </label>
      <label class="win" title="How far a run may move {a.name} toward plus from zero">
        <span class="sgn">+</span>
        <input class="input num" type="number" min="0" step="any" bind:value={wPos} disabled={busy || blocked}
          onfocus={() => (editing = true)} onblur={saveWindow} onkeydown={enter} aria-label="{a.name} tuning window, plus side" />
        <button class="btn sm quiet here" onclick={() => markEnd(1)} disabled={!zeroSet || rel < 0.01 || busy || blocked || a.busy}
          title="Plus side of the window = distance from zero to here">here</button>
      </label>
      <span class="small muted">{u}</span>
      <span class="spacer"></span>
      <button class="btn" class:primary={!zeroSet || outside} onclick={() => jog.setZero(a.name)}
        disabled={a.busy || blocked || busy}
        title="This spot becomes zero. The run moves inside the window around it. The drive stays on.">Set zero here</button>
    </div>
    <p class="fine small muted">
      Jog range {num(range[0], 0)} to {num(range[1], 0, true)} {u} from zero. End stops unknown to the app: watch the axis. STOP or Esc halts.
    </p>
    {#if a.gang}<RackingGauge gang={a.gang} unit={unit} lead={a.slave} />{/if}
  {/if}

  {#if a.gang && !a.armed && !a.enabled && !a.gang.enabled && a.gang.racking != null && Math.abs(a.gang.racking) > a.gang.racking_limit}
    <p class="note warn">
      Racking over limit. Square the axis by hand, then
      <button class="btn sm" disabled={busy} title="Racking reference = present position of both sides. Only after squaring."
        onclick={() => jog.act(a.name, () => api.rebaseGang(a.name))}>Set as square</button>
    </p>
  {/if}
  {#if jog.warns[a.name] && a.armed}
    <p class="note warn"><span>{jog.warns[a.name]}</span><span class="spacer"></span>
      <button class="btn sm quiet" onclick={() => (jog.warns = { ...jog.warns, [a.name]: '' })}>Dismiss</button></p>
  {/if}
  {#if jog.errors[a.name] || a.error || a.fault}
    <p class="note error"><span>{jog.errors[a.name] || a.error || 'Drive fault'}</span><span class="spacer"></span>
      {#if jog.errors[a.name]}<button class="btn sm quiet" onclick={() => (jog.errors = { ...jog.errors, [a.name]: '' })}>Dismiss</button>{/if}</p>
  {/if}
  {#if outside}
    <p class="note warn">{a.name} at {num(rel, 2, true)} {u}, outside the window. Jog back inside, or Set zero here.</p>
  {/if}
</section>

<style>
  .pp { display: grid; gap: 10px; padding: 14px 18px 14px; background: var(--well); border: 1px solid var(--edge); border-radius: var(--r); }
  header { display: flex; align-items: baseline; gap: 8px; min-height: 36px; }
  header .tag, header .btn { align-self: center; }
  header .btn { margin-left: 6px; }
  .nm { font-size: 34px; font-weight: 700; line-height: 1; margin-right: 14px; }
  .spacer { flex: 1; }
  .off { display: flex; align-items: center; gap: 16px; padding: 6px 0 4px; }
  .pos { font-size: 34px; line-height: 1; letter-spacing: -0.01em; }
  .u { font-size: 16px; color: var(--ink-2); }
  .from { margin-left: 6px; font-size: 15px; }
  .jogrow { display: flex; align-items: center; gap: 22px; flex-wrap: wrap; }
  .keys { display: grid; grid-template-columns: 108px 108px; gap: 8px; align-self: stretch; }
  .jk {
    position: relative; min-height: 72px; padding: 0; touch-action: none; user-select: none;
    display: inline-flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
    transition: background-color 80ms, color 80ms;
  }
  .jk .sgn { position: absolute; top: 4px; left: 8px; font-family: var(--num); font-size: 13px; line-height: 1; color: var(--ink-3); }
  .jk .stp { font-family: var(--num); font-size: 12px; line-height: 1; color: var(--ink-2); }
  .jk.held, .jk.held:hover:not(:disabled) { background: var(--ink); color: var(--panel); border-color: var(--ink); box-shadow: inset 0 2px 6px rgb(0 0 0 / 0.35); }
  .jk.held .sgn, .jk.held .stp { color: inherit; opacity: 0.7; }
  .picks { display: grid; grid-template-columns: auto auto auto; align-items: center; justify-items: start; gap: 8px 10px; }
  .picks .seg { justify-self: stretch; }
  .picks .seg button { flex: 1; min-height: 30px; padding: 0 12px; font-size: 14px; }
  .kbd { display: inline-flex; align-items: center; gap: 3px; }
  .kbd kbd { font-family: var(--num); font-size: 12px; padding: 0 5px; border: 1px solid var(--edge); border-bottom-width: 2px; border-radius: 3px; background: var(--panel-raised); }
  .zerorow { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding-top: 10px; border-top: 1px solid var(--rule); }
  .win { display: inline-flex; align-items: center; gap: 4px; }
  .win .sgn { font-family: var(--num); font-size: 15px; color: var(--ink-2); width: 10px; text-align: center; }
  .win .input { width: 80px; }
  .win .here { padding: 0 6px; min-height: 26px; font-size: 13px; }
  .fine { margin: -4px 0 0; }
  .note { margin: 0; }
  @media (max-width: 1500px) {
    .pp { padding: 12px 14px; gap: 8px; }
    .pos { font-size: 30px; }
    .keys { grid-template-columns: 96px 96px; }
    .jk { min-height: 68px; }
  }
</style>
