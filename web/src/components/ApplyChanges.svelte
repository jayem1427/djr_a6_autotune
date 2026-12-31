<script lang="ts">
  // "Apply changes?" at the end of a run that wrote gains (issue #18). The new
  // gains are on the drives already (the A6-EC stores every write in EEPROM):
  // ticked axes keep them, unticked axes get the gains from before the run
  // written back. Nothing is decided until the button is pressed; closing the
  // bus without an answer writes the old gains back.
  import { api, msg } from '../lib/api';

  let { runId, axes, vertical = [], rows = {}, onanswer }: {
    runId: string; axes: string[]; vertical?: string[]; onanswer?: (axes: Record<string, string>) => void;
    /** One line per axis, e.g. "5.5 → 1.3 µm RMS". */
    rows?: Record<string, string>;
  } = $props();

  let keep = $state<string[]>([]);
  let seen = '';
  $effect(() => { const k = `${runId}|${axes.join(',')}`; if (k !== seen) { seen = k; keep = [...axes]; } });
  let working = $state(false);
  let error = $state('');
  const back = $derived(axes.filter((a) => !keep.includes(a)));
  const backVertical = $derived(back.filter((a) => vertical.includes(a)));
  const label = $derived(
    !keep.length ? `Put previous gains back on ${axes.join(', ')}`
      : !back.length ? `Apply to ${keep.join(', ')}`
      : `Apply to ${keep.join(', ')}, put back ${back.join(', ')}`,
  );
  const flip = (a: string) => (keep = keep.includes(a) ? keep.filter((x) => x !== a) : axes.filter((x) => x === a || keep.includes(x)));

  async function answer(which: string[] = keep) {
    working = true; error = '';
    try {
      const out = await api.applyRun(runId, which);
      const failed = Object.entries(out.axes).filter(([, v]) => v.startsWith('write-back failed'));
      if (failed.length) error = failed.map(([a, v]) => `${a}: ${v}`).join('. ');
      onanswer?.(out.axes);
    } catch (e) { error = msg(e); } finally { working = false; }
  }
</script>

<section class="apply" aria-label="Apply changes">
  <div class="head">
    <h2>Apply changes?</h2>
    <span class="muted small">Ticked: new gains stay. Unticked: gains from before the run written back.</span>
  </div>
  <div class="ticks" role="group" aria-label="Drives to apply the new gains to">
    {#each axes as a}
      <label class="tick" class:on={keep.includes(a)}>
        <input type="checkbox" checked={keep.includes(a)} onchange={() => flip(a)} disabled={working} />
        <span class="ax">{a}</span>
        <span class="what">{keep.includes(a) ? 'new gains' : 'previous gains'}</span>
        {#if rows[a]}<span class="num row">{rows[a]}</span>{/if}
      </label>
    {/each}
  </div>
  {#each backVertical as a}
    <p class="note warn"><strong>{a} is vertical.</strong> Writing the previous gains switches the drive off for a moment: the brake holds {a}.</p>
  {/each}
  {#if error}<p class="note error">{error}</p>{/if}
  <div class="keys">
    <button class="btn primary big" onclick={() => answer()} disabled={working}>{working ? 'Writing…' : label}</button>
    <!-- Discard is always in sight (issue #27): every axis of the run gets its gains from before the run. -->
    <button class="btn discard" onclick={() => answer([])} disabled={working}
            title="Writes the gains from before the run back on {axes.join(', ')}">Discard: previous gains back on {axes.join(', ')}</button>
  </div>
</section>

<style>
  .apply {
    display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 8px 18px; padding: 12px 18px;
    background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--blue); border-radius: var(--r);
  }
  .head { display: grid; gap: 2px; }
  .apply > p { grid-column: 1 / -1; }
  .head h2 { font-size: 24px; line-height: 1.1; }
  .ticks { display: flex; gap: 10px; flex-wrap: wrap; }
  .tick {
    display: grid; grid-template-columns: auto auto 1fr; grid-template-rows: auto auto; column-gap: 10px; align-items: center;
    padding: 8px 14px 8px 10px; min-width: 190px; cursor: pointer;
    border: 1px solid var(--edge); border-radius: var(--r); background: var(--panel-raised);
  }
  .tick.on { border-color: var(--ink); background: #fff; box-shadow: inset 4px 0 0 var(--blue); }
  .tick input { grid-row: 1 / 3; width: 22px; height: 22px; margin: 0; accent-color: var(--blue); }
  .tick .ax { grid-row: 1 / 3; font-size: 30px; font-weight: 700; line-height: 1; }
  .tick .what { font-size: 15px; font-weight: 600; }
  .tick .row { grid-column: 3; font-size: 13px; color: var(--ink-2); }
  .keys { grid-column: 3; grid-row: 1; display: grid; gap: 6px; }
  .apply .btn.big { height: 50px; font-size: 19px; min-width: 240px; }
  .apply .discard { height: 36px; font-size: 15px; }
  .note { margin: 0; }
</style>
