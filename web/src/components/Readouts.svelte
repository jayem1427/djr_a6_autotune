<script lang="ts">
  // The glass strip under the top bar: one readout per axis, always on.
  import { live } from '../lib/live.svelte';
  import { errUnit, num, posDigits, unitLabel } from '../lib/fmt';
  import type { AxisState } from '../lib/types';

  function word(a: AxisState): [string, string] {
    if (a.fault) return ['fault', 'bad'];
    if (a.gang?.fault) return ['2nd drive fault', 'bad'];
    if (live.status?.tune.running && live.tune?.progress[a.name] && !live.tune.finished) return ['tuning', 'busy'];
    if (a.busy) return ['moving', 'busy'];
    if (a.armed) return ['armed', 'ok'];
    return ['not armed', 'off'];
  }

  // How much room one readout has. Four drives on a narrow window get a
  // tighter layout, so no number ever runs into its neighbour.
  let width = $state(window.innerWidth);
  const per = $derived(width / Math.max(1, live.axes.length));
  const fit = $derived(per < 275 ? 'tiny' : per < 335 ? 'tight' : '');
</script>

<svelte:window bind:innerWidth={width} />

<div class="screen strip {fit}" aria-label="Axis readouts">
  {#if !live.connected}
    <p class="idle">
      {#if !live.wsUp && live.everUp}No contact with the server.{:else}No bus connected.{/if}
      <span class="muted">Readouts appear here once a bus is connected.</span>
    </p>
  {:else}
    {#each live.axes as a (a.name)}
      {@const u = live.unitOf(a.name)}
      {@const [w, cls] = word(a)}
      <div class="cell {cls}">
        <div class="name">{a.name}</div>
        <div class="pos num">
          {num(a.armed ? a.pos - a.origin : a.pos, posDigits(u), true)}<span class="unit">{unitLabel(u)}</span>
        </div>
        <div class="state" title={!a.armed && !a.fault ? 'Not armed: this is the position the drive reports' : undefined}>{w}{#if !a.armed && !a.fault}<span class="muted more">, drive position</span>{/if}</div>
        <dl class="num">
          <div><dt>err</dt><dd>{a.armed ? num(a.ferr * 1000, 1, true) : '--'}<span class="unit">{errUnit(u)}</span></dd></div>
          <div><dt>trq</dt><dd>{a.armed ? num(a.torque_pct, 1, true) : '--'}<span class="unit">%</span></dd></div>
          {#if a.gang}
            <div title="Racking: how far the second drive (drive {a.gang.slave}) is from the first. The bus stops at {num(a.gang.racking_limit * 1000, 0)} {errUnit(u)}.">
              <dt>rck</dt><dd>{a.gang.racking != null ? num(a.gang.racking * 1000, 1, true) : '--'}<span class="unit">{errUnit(u)}</span></dd>
            </div>
          {/if}
        </dl>
        <div class="lims" title="Limit inputs">
          <span class="lamp red" class:on={a.limits.neg}></span><span class="sg">&minus;</span>
          <span class="lamp red" class:on={a.limits.pos}></span><span class="sg">+</span>
        </div>
      </div>
    {/each}
  {/if}
</div>

<style>
  .strip { display: flex; border-radius: 0; border-width: 1px 0; min-height: 66px; }
  .idle { align-self: center; padding: 0 24px; font-size: 17px; }
  .idle .muted { margin-left: 10px; font-size: 15px; }
  .cell {
    flex: 1 1 0; min-width: 0; max-width: 520px; padding: 7px 14px 6px 16px;
    display: grid; grid-template-columns: 34px minmax(0, 1fr) auto auto; grid-template-rows: 32px 18px;
    column-gap: 12px; align-items: center;
    border-right: 1px solid #000; box-shadow: inset -1px 0 0 rgba(255, 255, 255, 0.05);
  }
  .name { grid-row: 1 / 3; font-size: 34px; font-weight: 600; line-height: 1; color: var(--screen-ink); }
  .pos { font-size: 27px; line-height: 1; white-space: pre; color: var(--screen-ink); }
  .pos .unit { font-size: 14px; }
  .state { grid-column: 2; grid-row: 2; font-size: 14px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ok .state { color: #5fd690; }
  .busy .state { color: var(--ch1); }
  .bad .state, .bad .pos { color: var(--v-fault); }
  .off .pos, .off .name { color: var(--screen-dim); }
  .off .state { color: var(--screen-dim); }
  dl { grid-column: 3; grid-row: 1 / 3; margin: 0; display: grid; gap: 3px; font-size: 13.5px; }
  dl div { display: grid; grid-template-columns: 30px 7ch auto; align-items: baseline; }
  dt { color: var(--screen-dim); font-family: var(--sans); font-size: 14px; }
  dd { margin: 0; text-align: right; white-space: pre; }
  dl .unit { min-width: 2.2em; text-align: left; font-size: 12px; }
  .lims { grid-column: 4; grid-row: 1 / 3; display: grid; grid-template-columns: auto auto; gap: 5px 4px; align-items: center; }
  .sg { font-family: var(--num); font-size: 12px; color: var(--screen-dim); width: 1ch; }
  .pos { overflow: hidden; }
  @media (max-width: 1500px) {
    .cell { padding: 7px 10px 6px 12px; column-gap: 9px; grid-template-columns: 28px minmax(0, 1fr) auto auto; }
    .name { font-size: 29px; }
    .pos { font-size: 22px; }
    .pos .unit { font-size: 12px; }
  }
  /* Little room per axis: smaller figures, the note after the state dropped. */
  .tight .cell, .tiny .cell { padding: 7px 8px 6px 9px; column-gap: 7px; grid-template-columns: 22px minmax(0, 1fr) auto auto; }
  .tight .name, .tiny .name { font-size: 24px; }
  .tight .pos { font-size: 18px; }
  .tight .pos .unit, .tiny .pos .unit { font-size: 11px; }
  .tight .more, .tiny .more { display: none; }
  .tight dl, .tiny dl { font-size: 12.5px; }
  .tight dl div, .tiny dl div { grid-template-columns: 22px 6ch auto; }
  .tight dt, .tiny dt { font-size: 13px; }
  .tight dl .unit, .tiny dl .unit { min-width: 1.9em; font-size: 11px; }
  .tiny .pos { font-size: 15.5px; }
  .tiny .lims { display: none; }
  .tiny .cell { grid-template-columns: 20px minmax(0, 1fr) auto; column-gap: 6px; }
</style>
