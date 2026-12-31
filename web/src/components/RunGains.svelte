<script lang="ts">
  // Load a past run's gains onto the drives (issue #30): per axis the result
  // of the run, or the gains from before it. Each run that writes saves both
  // as backups; this finds them by run instead of by timestamp.
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { trim } from '../lib/fmt';
  import Dialog from './Dialog.svelte';
  import type { RunGains } from '../lib/types';

  let { runId }: { runId: string } = $props();

  let info = $state.raw<RunGains | null>(null);
  let error = $state('');
  async function load() {
    try { info = await api.runGains(runId); error = ''; } catch (e) { info = null; error = msg(e); }
  }
  // again when the run changes, on connect / disconnect, and when a run ends
  $effect(() => { runId; live.connected; live.tuning; load(); });

  type Which = 'result' | 'before';
  const WHAT: Record<Which, string> = { result: 'Result of this run', before: 'Gains from before' };
  let open = $state(false);
  let target = $state<{ axis: string; which: Which; vertical: boolean } | null>(null);
  let changes = $state.raw<{ key: string; label: string; unit: string; old: number | null; new: number }[] | null>(null);
  let working = $state(false);
  let dlgError = $state('');
  let done = $state('');

  async function ask(axis: string, which: Which, backup: string, vertical: boolean) {
    target = { axis, which, vertical }; changes = null; dlgError = ''; done = ''; open = true;
    try { changes = (await api.previewRunGains(runId, axis, which)).changes; } catch (e) { dlgError = msg(e); }
  }
  async function write() {
    if (!target) return;
    working = true; dlgError = '';
    try {
      const out = await api.loadRunGains(runId, target.axis, target.which);
      done = `${target.axis}: ${WHAT[target.which].toLowerCase()} written, ${out.restored.length} parameters${out.left_off ? ', drive left off (stop latched)' : ''}. Backup of the previous gains: ${out.backup_id || 'none, nothing changed'}.`;
      open = false;
    } catch (e) { dlgError = msg(e); } finally { working = false; }
  }
</script>

{#if info && info.axes.length}
  <section class="section gains" aria-label="Gains of this run">
    <div class="section-head">
      <h2>Gains of this run</h2>
      {#if info.why}<span class="muted small">Load gains: {info.why}.</span>{/if}
    </div>
    <table class="data">
      <thead><tr><th>Axis</th><th>Result of this run</th><th>Gains from before</th><th></th></tr></thead>
      <tbody>
        {#each info.axes as r (r.axis)}
          <tr>
            <td class="ax">{r.axis}</td>
            {#each ['result', 'before'] as const as w}
              <td>
                {#if r[w]}
                  <button class="btn sm" onclick={() => ask(r.axis, w, r[w], r.vertical)}
                    disabled={!!info.why || live.tuning} title="Backup {r[w]}">Load {w === 'result' ? 'result' : 'previous'} on {r.axis}</button>
                {:else}<span class="muted small">none</span>{/if}
              </td>
            {/each}
            <td class="muted small">{r.missing.join('; ')}</td>
          </tr>
        {/each}
      </tbody>
    </table>
    {#if done}<p class="note ok">{done}</p>{/if}
    {#if error}<p class="note error">{error}</p>{/if}
  </section>
{:else if error}
  <p class="note error">{error}</p>
{/if}

<Dialog bind:open title="Load gains on {target?.axis ?? ''}">
  {#if target}
    <p><strong>{WHAT[target.which]}</strong>, run <span class="num">{runId}</span>.</p>
    {#if changes === null && !dlgError}
      <p class="muted">Reading the drive…</p>
    {:else if changes && !changes.length}
      <p>Drive {target.axis} already holds these gains. Nothing to write.</p>
    {:else if changes}
      <table class="data">
        <thead><tr><th>Parameter</th><th class="r">Present</th><th class="r">New</th><th>Unit</th></tr></thead>
        <tbody>
          {#each changes as c}
            <tr><td><span class="num">{c.key}</span> {c.label}</td><td class="r num">{c.old == null ? '–' : trim(c.old, 4)}</td><td class="r num"><strong>{trim(c.new, 4)}</strong></td><td>{c.unit}</td></tr>
          {/each}
        </tbody>
      </table>
    {/if}
    <p>{target.which === 'result' ? 'Tuning gains only.' : 'Every parameter of the backup from before the run.'} Backup of the present gains saved first. New values are stored in the drive's EEPROM.</p>
    {#if target.vertical}<p class="note warn"><strong>{target.axis} is vertical.</strong> The write switches the drive off for a moment: the brake holds {target.axis}.</p>{/if}
    {#if live.axis(target.axis)?.armed}<p class="note warn">{target.axis} is armed. Gain changes act on the enabled drive immediately.</p>{/if}
  {/if}
  {#if dlgError}<p class="note error">{dlgError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (open = false)}>Back</button>
    <button class="btn primary" onclick={write} disabled={working || !changes?.length}>{working ? 'Writing…' : 'Write to drive'}</button>
  {/snippet}
</Dialog>

<style>
  .gains .data { font-size: 15px; width: auto; }
  .gains td, .gains th { padding: 4px 14px 4px 0; }
  .gains .ax { font-weight: 700; font-size: 20px; }
</style>
