<script lang="ts">
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { dateTime, trim } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import FastCapture from '../components/FastCapture.svelte';
  import type { Backup, ParamSchema, RigidityResult } from '../lib/types';

  const _props: { arg?: string } = $props();

  let axis = $state('');
  let params = $state.raw<Record<string, number>>({});
  let schema = $state.raw<ParamSchema[]>([]);
  let backups = $state.raw<Backup[]>([]);
  let edits = $state<Record<string, string>>({});
  let loadError = $state('');
  let loading = $state(false);
  let writeOpen = $state(false);
  let writeError = $state('');
  let writing = $state(false);
  let note = $state('');
  let restoreTarget = $state<Backup | null>(null);
  let restoreOpen = $state(false);
  let restoreError = $state('');

  let fast = $state(false);
  let rigOpen = $state(false);
  let rigRunning = $state(false);
  let rigError = $state('');
  let rig = $state.raw<RigidityResult | null>(null);

  async function readRigidity() {
    rigRunning = true; rigError = '';
    try {
      rig = await api.rigidity(axis);
      rigOpen = false;
      await load(axis);
    } catch (e) { rigError = msg(e); } finally { rigRunning = false; }
  }
  /** "C01.00 1st position loop gain" -> ["C01.00", "1st position loop gain"] */
  function split(label: string): [string, string] {
    const i = label.indexOf(' ');
    return i > 0 ? [label.slice(0, i), label.slice(i + 1).replace(' loop', '').replace(' speed integral', ' integral')] : [label, ''];
  }
  const rigCols = $derived(rig ? rig.modes.flatMap((m) => (rig!.keys_by_mode[m] ?? []).map((k) => ({ m, k }))) : []);
  const rigLevels = $derived(rig ? rig.levels.filter((l) => rig!.rows.some((r) => r.level === l)) : []);
  function cell(m: string, level: number) { return rig?.rows.find((r) => r.mode_label === m && r.level === level); }

  const names = $derived(live.axisNames ? live.axisNames.split('\u0000') : []);
  $effect(() => { if (names.length && !names.includes(axis)) axis = names[0]; });

  async function load(name: string) {
    if (!name) return;
    loading = true; loadError = '';
    try {
      const [p, b] = await Promise.all([api.params(name), api.backups(name)]);
      if (name !== axis) return;
      params = p.params; schema = p.schema; backups = b; edits = {};
    } catch (e) { loadError = msg(e); } finally { loading = false; }
  }
  $effect(() => { if (live.connected && axis && !fast) load(axis); }); // no SDO reads during a capture
  // a finished tune run changes the gains: read them again
  $effect(() => { if (live.tuneDone && axis) load(axis); });

  const groups = $derived.by(() => {
    const out: { name: string; rows: ParamSchema[] }[] = [];
    for (const s of schema) {
      let g = out.find((x) => x.name === s.group);
      if (!g) out.push((g = { name: s.group, rows: [] }));
      g.rows.push(s);
    }
    return out;
  });

  function check(s: ParamSchema, raw: string): string {
    if (raw.trim() === '') return 'Enter a number';
    const v = Number(raw);
    if (!Number.isFinite(v)) return 'Not a number';
    if (v < s.min || v > s.max) return `Allowed: ${trim(s.min, 4)} to ${trim(s.max, 4)}`;
    return '';
  }

  const changes = $derived(
    schema.filter((s) => s.key in edits && edits[s.key].trim() !== '' && Number(edits[s.key]) !== params[s.key])
      .map((s) => ({ s, from: params[s.key], to: Number(edits[s.key]), problem: check(s, edits[s.key]) })),
  );
  const invalid = $derived(changes.some((c) => c.problem));

  function edit(key: string, raw: string) {
    if (raw.trim() === '' || Number(raw) === params[key]) { const { [key]: _, ...rest } = edits; edits = rest; }
    else edits = { ...edits, [key]: raw };
    note = '';
  }

  async function write() {
    writing = true; writeError = '';
    try {
      const out = await api.writeParams(axis, Object.fromEntries(changes.map((c) => [c.s.key, c.to])));
      params = out.params; edits = {};
      backups = await api.backups(axis);
      note = `Written to ${axis}. The values from before are in backup ${out.backup_id}.`;
      writeOpen = false;
    } catch (e) { writeError = msg(e); } finally { writing = false; }
  }

  async function restore() {
    if (!restoreTarget) return;
    writing = true; restoreError = '';
    try {
      await api.restore(axis, restoreTarget.id);
      note = `Restored "${restoreTarget.label}" to ${axis}.`;
      restoreOpen = false;
      await load(axis);
    } catch (e) { restoreError = msg(e); } finally { writing = false; }
  }
</script>

<div class="page">
  <div class="page-head">
    <h1>Drive parameters</h1>
    {#if live.connected && !fast}
      <div class="seg" role="group" aria-label="Axis">
        {#each names as n}<button aria-pressed={axis === n} onclick={() => { axis = n; note = ''; }}>{n}</button>{/each}
      </div>
      <p>The A6-EC stores every write in its EEPROM. To undo a change, restore a backup.</p>
    {/if}
  </div>

  {#if fast}
    <!-- before the connected check: a capture reopens the bus twice -->
    <FastCapture {axis} onclose={() => (fast = false)} />
  {:else if !live.connected}
    <div class="empty"><p>Parameters are read from the drive, so a bus has to be connected.</p><a class="btn primary" href="#/connect">Go to Connect</a></div>
  {:else}
    {#if loadError}<p class="note error gap">{loadError}</p>{/if}
    {#if note}<p class="note ok gap">{note}</p>{/if}
    {#if rig}
      <section class="rig">
        <div class="righead">
          <h2>What each rigidity level sets on {rig.axis}</h2>
          <button class="btn" onclick={() => (rig = null)}>Back to the parameters</button>
        </div>
        {#if rig.simulated}<p class="note warn gap">Simulated drive: this table is made up so the screen has something to show. Run it on the real drive for the real one.</p>{/if}
        {#if !rig.restored}
          <p class="note error gap">The drive was not put back as it was{rig.restore_error ? `: ${rig.restore_error}` : ''}.
            {#if rig.not_restored.length}Still different: {rig.not_restored.map((n) => n.key).join(', ')}.{/if}
            Restore the backup "Before rigidity readout" before you arm {rig.axis}.</p>
        {:else}
          <p class="note ok gap">{rig.axis} is back to the values it had. Nothing moved.{#if rig.files.csv}{' '}Saved as {rig.files.csv}{/if}</p>
        {/if}
        {#if rig.error}<p class="note error gap">Stopped early: {rig.error}</p>{/if}
        {#if rig.cancelled}<p class="note warn gap">Stopped before the last level.</p>{/if}
        {#if rig.manual_mode_changed.length}<p class="note warn gap">The level also changed values in manual mode: {rig.manual_mode_changed.join(', ')}.</p>{/if}
        {#if !rigCols.length}
          <p class="empty">No parameter followed the level. This drive may only apply a preset while it is enabled, which this readout never does.</p>
        {:else}
          <div class="rigtbl">
            <table class="data">
              <thead>
                <tr><th rowspan="2">Level</th>{#each rig.modes as m}{#if rig.keys_by_mode[m]?.length}<th class="mode" colspan={rig.keys_by_mode[m].length}>{m} mode</th>{/if}{/each}</tr>
                <tr>{#each rigCols as c, i}{@const [code, name] = split(rig.labels[c.k] ?? c.k)}
                  <th class="r" class:first={i > 0 && rigCols[i - 1].m !== c.m}><span class="num">{code}</span><div class="small">{name}</div><div class="small muted">{rig.units[c.k]}</div></th>{/each}</tr>
              </thead>
              <tbody>
                {#each rigLevels as level}
                  <tr class:cur={level === rig.baseline[rig.level_key]}>
                    <td class="num">{level}{#if level === rig.baseline[rig.level_key]}<span class="small muted"> set now</span>{/if}</td>
                    {#each rig.modes as m}{@const row = cell(m, level)}{@const ks = rig.keys_by_mode[m] ?? []}
                      {#if ks.length}
                        {#if !row || row.error}<td class="refused" colspan={ks.length}>{row ? 'The drive refused this level' : ''}</td>
                        {:else}{#each ks as k}<td class="r num">{trim(row.values?.[k], 4)}</td>{/each}{/if}
                      {/if}
                    {/each}
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        {/if}
      </section>
    {:else}
    <div class="cols">
      <section class="tbl">
        <table class="data">
          <thead><tr><th>Parameter</th><th></th><th class="r">Value</th><th>Unit</th><th>Range</th><th>Notes</th></tr></thead>
          <tbody>
            {#each groups as g}
              <tr class="group"><td colspan="6">{g.name}</td></tr>
              {#each g.rows as s (s.key)}
                {@const raw = edits[s.key]}
                {@const problem = raw !== undefined ? check(s, raw) : ''}
                <tr class:ro={!s.writable}>
                  <td class="num key">{s.key}</td>
                  <td class="lbl"><label for="p-{s.key}">{s.label}</label></td>
                  <td class="r val">
                    {#if s.writable}
                      <input id="p-{s.key}" class="input num" class:changed={raw !== undefined} class:bad={!!problem} inputmode="decimal" autocomplete="off"
                        value={raw ?? trim(params[s.key], 4).replace('−', '-')} oninput={(e) => edit(s.key, e.currentTarget.value)}
                        aria-invalid={!!problem} disabled={live.tuning} />
                    {:else}
                      <span class="num" id="p-{s.key}">{trim(params[s.key], 4)}</span>
                    {/if}
                  </td>
                  <td class="u">{s.unit}</td>
                  <td class="num rng">{#if s.writable}{trim(s.min, 4)} to {trim(s.max, 4)}{:else}<span class="sans">read only</span>{/if}</td>
                  <td class="help">{#if problem}<span class="err">{problem}</span>{:else}{s.help}{/if}</td>
                </tr>
              {/each}
            {/each}
          </tbody>
        </table>
        {#if loading && !schema.length}<p class="empty">Reading parameters from {axis}.</p>{/if}
      </section>

      <aside class="side">
        <section class="section">
          <h2>Changes to write to {axis}</h2>
          {#if !changes.length}
            <p class="muted">Nothing changed. Edit a value in the table and it is listed here before anything is sent.</p>
          {:else}
            <table class="data diff">
              <tbody>
                {#each changes as c}
                  <tr class:bad={!!c.problem}>
                    <td><span class="num key">{c.s.key}</span><div class="small">{c.s.label}</div></td>
                    <td class="r num">{trim(c.from, 4)}</td>
                    <td class="to" aria-label="to"><svg viewBox="0 0 16 10" width="16" height="10"><path d="M0 5h13M9 1l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" /></svg></td>
                    <td class="r num new">{Number.isFinite(c.to) ? trim(c.to, 4) : '?'}<span class="unit">{c.s.unit}</span></td>
                  </tr>
                {/each}
              </tbody>
            </table>
            <div class="row">
              <button class="btn primary" onclick={() => { writeError = ''; writeOpen = true; }} disabled={invalid || live.tuning}>Review and write</button>
              <button class="btn" onclick={() => (edits = {})}>Discard</button>
            </div>
            {#if invalid}<p class="small err">Fix the values marked in the table first.</p>{/if}
          {/if}
        </section>

        <section class="section">
          <h2>Backups of {axis}</h2>
          {#if !backups.length}
            <p class="muted">No backups yet. One is saved before every write and every tune run.</p>
          {:else}
            <ul class="bk">
              {#each backups as b (b.id)}
                <li>
                  <div class="grow">
                    <div class="bl">{b.label}</div>
                    <div class="num small muted">{dateTime(b.created)}</div>
                  </div>
                  <button class="btn sm" onclick={() => { restoreTarget = b; restoreError = ''; restoreOpen = true; }} disabled={live.tuning}>Restore</button>
                </li>
              {/each}
            </ul>
          {/if}
        </section>

        {#if schema.length}
          <!-- Developer tool: the A6-EC table is already measured (docs/RIGIDITY.md), so this stays out of the way. -->
          <details class="section dev">
            <summary>Developer tools</summary>
            <h2>Rigidity presets</h2>
            <p class="muted">Not needed for tuning. The A6-EC table is already measured and in docs/RIGIDITY.md. This re-reads it from the drive, for a new drive model or firmware. Nothing moves, and {axis} is put back afterwards.</p>
            <button class="btn" onclick={() => { rigError = ''; rigOpen = true; }} disabled={live.tuning}>Read out the presets</button>
            <h2 class="next">Fast capture</h2>
            <p class="muted">Minimum bus cycle of every drive, and one test move at 500 or 250 &micro;s to see vibration above 500 Hz. Not for tuning.</p>
            <button class="btn" onclick={() => (fast = true)} disabled={live.tuning}>Fast capture</button>
          </details>
        {/if}
      </aside>
    </div>
    {/if}
  {/if}
</div>

<Dialog bind:open={rigOpen} title="Read out the rigidity presets of {axis}?">
  <p>With the drive disabled, the app switches on the drive's own gain mode, steps the rigidity level through its whole range, and reads back what the drive filled in. It does this for the standard and the positioning mode.</p>
  <p>A backup is saved first and restored at the end, then checked. Because this drive stores every write, the steps go through its EEPROM: about 70 writes.</p>
  {#if live.axis(axis)?.armed}<p class="note warn">{axis} is armed. Disarm it first: this must not run with the motor powered.</p>{/if}
  {#if rigRunning && live.rigidity}<p class="num small">{live.rigidity.message} ({live.rigidity.step} of {live.rigidity.of})</p>{/if}
  {#if rigError}<p class="note error">{rigError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (rigOpen = false)} disabled={rigRunning}>Back</button>
    <button class="btn primary" onclick={readRigidity} disabled={rigRunning || !!live.axis(axis)?.armed}>{rigRunning ? 'Reading…' : 'Read out'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={writeOpen} title="Write {changes.length} {changes.length === 1 ? 'parameter' : 'parameters'} to {axis}?">
  <table class="data">
    <thead><tr><th>Parameter</th><th class="r">Now</th><th class="r">New</th><th>Unit</th></tr></thead>
    <tbody>
      {#each changes as c}
        <tr><td><span class="num">{c.s.key}</span> {c.s.label}</td><td class="r num">{trim(c.from, 4)}</td><td class="r num"><strong>{trim(c.to, 4)}</strong></td><td>{c.s.unit}</td></tr>
      {/each}
    </tbody>
  </table>
  <p>A backup of all parameters is saved first. The drive stores the new values in EEPROM at once, so they survive a power cycle.</p>
  {#if live.axis(axis)?.armed}<p class="note warn">{axis} is armed. A gain change takes effect on the enabled drive immediately.</p>{/if}
  {#if writeError}<p class="note error">{writeError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (writeOpen = false)}>Back</button>
    <button class="btn primary" onclick={write} disabled={writing}>{writing ? 'Writing…' : 'Write to the drive'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={restoreOpen} title="Restore this backup to {axis}?">
  <p><strong>{restoreTarget?.label}</strong><br /><span class="num small">{dateTime(restoreTarget?.created)}</span></p>
  <p>Every parameter on {axis} goes back to the value in this backup. The current values are saved as a new backup first.</p>
  {#if restoreError}<p class="note error">{restoreError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (restoreOpen = false)}>Back</button>
    <button class="btn primary" onclick={restore} disabled={writing}>{writing ? 'Restoring…' : 'Restore backup'}</button>
  {/snippet}
</Dialog>

<style>
  .dev summary { cursor: pointer; font-weight: 500; width: max-content; color: var(--ink-2); }
  .dev[open] summary { margin-bottom: 8px; }
  .dev .next { margin-top: 18px; }
  .page { display: flex; flex-direction: column; overflow: hidden; }
  .gap { margin-bottom: 10px; }
  .rig { flex: 1; min-height: 0; display: flex; flex-direction: column; }
  .righead { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 10px; }
  .righead h2 { margin: 0; }
  .rigtbl { flex: 1; min-height: 0; overflow: auto; border-top: 2px solid var(--ink); }
  .rigtbl thead th { position: sticky; top: 0; background: var(--panel); vertical-align: bottom; line-height: 1.2; }
  .rigtbl thead tr:nth-child(2) th { top: 30px; }
  .rigtbl th.mode { text-align: left; height: 30px; border-left: 1px solid var(--rule); padding-left: 10px; }
  .rigtbl th.first { border-left: 1px solid var(--rule); }
  .rigtbl tr.cur td { font-weight: 700; background: var(--panel-raised); }
  .rigtbl th, .rigtbl td { padding-left: 8px; padding-right: 8px; }
  .rigtbl .refused { color: var(--ink-3); font-size: 14px; }
  .cols { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 28px; }
  .tbl { overflow: auto; min-height: 0; border-top: 2px solid var(--ink); }
  .side { overflow: auto; min-height: 0; display: grid; gap: 18px; align-content: start; }
  .key { font-size: 13.5px; white-space: nowrap; color: var(--ink-2); }
  .lbl { white-space: nowrap; font-weight: 500; }
  .val { width: 124px; }
  .val .input { height: 30px; width: 108px; }
  .input.bad { border-color: var(--stop); background: var(--red-wash); }
  .u { color: var(--ink-3); white-space: nowrap; font-size: 14px; }
  .rng { font-size: 12.5px; color: var(--ink-3); white-space: nowrap; }
  .rng .sans { font-family: var(--sans); font-size: 14px; }
  .help { font-size: 14px; color: var(--ink-2); line-height: 1.25; }
  .err { color: var(--stop-deep); font-weight: 600; }
  tr.ro td { color: var(--ink-2); }
  table.data td { padding-top: 3px; padding-bottom: 3px; }
  .diff td { padding: 5px 6px; }
  .diff td:first-child { padding-left: 0; }
  .diff .to { color: var(--ink-3); width: 20px; padding: 0; }
  .diff .new { font-weight: 700; }
  .diff tr.bad .new { color: var(--stop-deep); }
  .diff { margin-bottom: 10px; }
  .bk { list-style: none; margin: 0; padding: 0; }
  .bk li { display: flex; align-items: center; gap: 10px; padding: 6px 0; border-bottom: 1px solid var(--rule); }
  .bl { font-size: 15px; line-height: 1.25; }
  @media (max-width: 1500px) {
    .cols { grid-template-columns: minmax(0, 1fr) 320px; gap: 18px; }
    .rng { display: none; }
    .tbl table.data th:nth-child(5) { display: none; }
  }
</style>
