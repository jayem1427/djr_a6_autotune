<script lang="ts">
  // A/B: the same test move on two or more saved gain sets, scored side by side.
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { compareState as cs } from '../lib/draft.svelte';
  import { METRIC_ROWS, VERDICT_TEXT, dateTime, errUnit, gainLabel, gainValue, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import TracePlot from '../components/TracePlot.svelte';
  import type { Backup, CompareRow, Contender } from '../lib/types';

  const _props: { arg?: string } = $props();
  const MAX = 4;

  const axes = $derived(live.axes.filter((a) => a.tunable !== false));
  const axis = $derived(axes.find((a) => a.name === cs.axis) ?? axes[0]);
  const unit = $derived(axis ? live.unitOf(axis.name) : 'mm');
  const stim = $derived(live.setup?.axes.find((a) => a.name === axis?.name)?.stimulus);

  let backups = $state<Backup[]>([]);
  let listError = $state('');
  let showAll = $state(false);
  let loadedFor = '';
  async function load() {
    if (!axis) return;
    try { backups = await api.backups(axis.name); listError = ''; } catch (e) { listError = msg(e); }
  }
  $effect(() => {
    const name = live.connected ? axis?.name ?? '' : '';
    if (name === loadedFor) return;
    loadedFor = name;
    backups = [];
    if (name) load();
  });
  // newest first; the automatic "before ..." ones are folded away unless picked
  const sorted = $derived([...backups].sort((a, b) => (b.created || '').localeCompare(a.created || '')));
  const auto = (b: Backup) => /^(pre_|before )/i.test(b.label) || /^Before /.test(b.label);
  const shown = $derived(showAll ? sorted : sorted.filter((b) => !auto(b) || cs.picked.includes(b.id)));
  const hidden = $derived(sorted.length - shown.length);
  const labelOf = (id: string) => (id === 'current' ? 'On the drive now' : backups.find((b) => b.id === id)?.label ?? id);

  function toggle(id: string) {
    cs.picked = cs.picked.includes(id) ? cs.picked.filter((x) => x !== id) : cs.picked.length < MAX ? [...cs.picked, id] : cs.picked;
  }
  function pickAxis(name: string) { cs.axis = name; cs.picked = ['current']; cs.result = null; runError = ''; }

  // save what is on the drive under a name
  let saveName = $state('');
  let saving = $state(false);
  async function saveCurrent() {
    if (!axis) return;
    saving = true;
    try {
      const b = await api.saveBackup(axis.name, saveName.trim() || 'My current tune');
      saveName = '';
      await load();
      if (!cs.picked.includes(b.id) && cs.picked.length < MAX) cs.picked = [...cs.picked.filter((x) => x !== 'current'), b.id];
    } catch (e) { listError = msg(e); } finally { saving = false; }
  }

  // presets from the LinuxCNC tuning tab
  let importOpen = $state(false);
  let importPath = $state('');
  let importing = $state(false);
  let importError = $state('');
  async function importPresets() {
    if (!axis) return;
    importing = true; importError = '';
    try {
      await api.importPresets(axis.name, importPath.trim());
      await load();
      importOpen = false;
    } catch (e) { importError = msg(e); } finally { importing = false; }
  }

  let armBusy = $state(false);
  let armError = $state('');
  let armWarn = $state('');
  async function arm() {
    if (!axis) return;
    armBusy = true;
    try { const r = await api.arm(axis.name); armError = ''; armWarn = r?.warning ?? ''; } catch (e) { armError = msg(e); } finally { armBusy = false; }
  }

  let confirmOpen = $state(false);
  let atMachine = $state(false);
  let running = $state(false);
  let runError = $state('');
  const blocker = $derived(
    !live.connected ? 'Connect to the drives first.'
      : !axis ? 'None of these drives can be tuned, so there is nothing to compare.'
      : live.tuning ? 'A tune run is in progress.'
      : live.stopLatched ? 'A stop is latched. Clear it first.'
      : !axis.armed ? `Arm ${axis.name} first.`
      : cs.picked.length < 2 ? 'Choose at least two gain sets.'
      : '',
  );
  // engine against engine: tune with each from the same start, then compare the results
  const MAX_ENGINES = MAX - 1;
  let algos = $state<{ id: string; name: string; summary: string }[]>([]);
  $effect(() => { if (live.connected && !algos.length) api.algorithms().then((a) => (algos = a)).catch(() => {}); });
  function toggleEngine(id: string) {
    cs.engines = cs.engines.includes(id) ? cs.engines.filter((x) => x !== id) : cs.engines.length < MAX_ENGINES ? [...cs.engines, id] : cs.engines;
  }
  const engineName = (id: string) => algos.find((a) => a.id === id)?.name ?? id;
  const engines = $derived(cs.mode === 'engines');
  const blocker2 = $derived(blocker && !(engines && /^Choose at least two/.test(blocker)) ? blocker
    : engines && cs.engines.length < 1 ? 'Choose at least one engine.' : '');
  const moves = $derived(engines ? (cs.engines.length + 1) * 2 * (cs.repeats + 1) : cs.picked.length * 2 * (cs.repeats + 1));
  async function run() {
    if (!axis) return;
    const confirmed = atMachine;
    confirmOpen = false; atMachine = false; running = true; runError = ''; cs.result = null; cs.h2h = null;
    try {
      if (engines) {
        const out = await api.headToHead(axis.name, cs.engines.map((id) => ({ algorithm: id, label: engineName(id) })), cs.repeats, confirmed);
        cs.h2h = out;
        cs.result = out.compare;
        if (out.error && !out.compare) runError = `Head to head stopped: ${out.error}. The starting gains are back on the drive.`;
      } else {
        cs.result = await api.compare(axis.name, [...cs.picked], cs.repeats, confirmed);
      }
      await load();
    } catch (e) { runError = msg(e); } finally { running = false; }
  }
  const tuneStep = $derived.by(() => {
    const p = axis && live.tune && !live.tune.finished ? live.tune.progress[axis.name] : undefined;
    return p ? `${p.phase}: ${p.message}` : '';
  });
  const h2h = $derived(cs.h2h && cs.h2h.axis === axis?.name ? cs.h2h : null);
  const STATUS_TEXT: Record<string, string> = {
    improved: 'tuned', margin_limited: 'tuned, stopped at its safety margin', no_change: 'kept the start',
    reverted: 'gave up and went back to the start', failed: 'failed', cancelled: 'stopped', 'not run': 'not run',
  };
  const contenderOf = (c: CompareRow): Contender | undefined => h2h?.contenders.find((x) => x.backup_id === c.backup_id);

  const res = $derived(cs.result && cs.result.axis === axis?.name ? cs.result : null);
  // Following error cannot hear: torque noise at standstill sits next to it.
  const ROWS = [...METRIC_ROWS.slice(0, 3), { key: 'rest_noise_pct', label: 'Noise at standstill', unit: '%', digits: 2 }, ...METRIC_ROWS.slice(3).filter((r) => r.key !== 'racking_peak')];
  const first = $derived(res?.candidates[0]);
  const gainKeys = $derived.by(() => {
    if (!res) return [] as string[];
    const keys = [...new Set(res.candidates.flatMap((c) => Object.keys(c.gains ?? {})))];
    return keys.filter((k) => new Set(res.candidates.map((c) => c.gains?.[k])).size > 1);
  });
  const best = (key: string) => {
    if (!res) return '';
    const vals = res.candidates.filter((c) => c.metrics[key] !== undefined && c.metrics[key] !== null);
    return vals.length > 1 ? vals.reduce((a, b) => ((a.metrics[key] as number) <= (b.metrics[key] as number) ? a : b)).id : '';
  };
  const vs = (c: CompareRow, key: string) => {
    const a = first?.metrics[key], b = c.metrics[key];
    if (!first || c.id === first.id || !a || b === undefined || b === null) return '';
    const pct = ((b - a) / a) * 100;
    return Math.abs(pct) < 0.5 ? 'same' : `${pct > 0 ? '+' : '−'}${trim(Math.abs(pct), 0)} %`;
  };

  // keep one: write it to the drive
  let keep = $state<CompareRow | null>(null);
  let keepOpen = $state(false);
  let keeping = $state(false);
  let keepError = $state('');
  let onDrive = $state(''); // backup id known to be on the drive after a Keep
  const isOnDrive = (c: CompareRow) => (onDrive ? c.backup_id === onDrive : c.backup_id === res?.start_id);
  async function doKeep() {
    if (!keep || !axis) return;
    keeping = true; keepError = '';
    try {
      await api.restore(axis.name, keep.backup_id);
      onDrive = keep.backup_id;
      keepOpen = false;
      await load();
    } catch (e) { keepError = msg(e); } finally { keeping = false; }
  }
  $effect(() => { cs.result; onDrive = ''; });
</script>

<div class="page">
  <div class="page-head">
    <h1>Compare</h1>
    <p>{engines ? 'Each engine tunes the axis from the same start, then every result is judged on the same test move.' : 'The same test move on each saved set of gains, back to back, scored the same way.'} The drive ends on the gains it started with.</p>
  </div>
  <div class="seg mode" role="group" aria-label="What to compare">
    <button aria-pressed={!engines} onclick={() => (cs.mode = 'sets')} disabled={running}>Saved gain sets</button>
    <button aria-pressed={engines} onclick={() => (cs.mode = 'engines')} disabled={running}>Tuning engines, head to head</button>
  </div>

  {#if !live.connected}
    <div class="empty"><p>Connect to the drives first.</p><a class="btn primary" href="#/connect">Go to Connect</a></div>
  {:else if !axis}
    <p class="empty">None of these drives can be tuned, so there is nothing to compare.</p>
  {:else}
    <div class="cfg">
      <section class="section">
        <div class="section-head">
          <h2>{engines ? 'Engines for' : 'Gain sets for'}</h2>
          <div class="seg" role="group" aria-label="Axis">
            {#each axes as a}<button aria-pressed={a.name === axis.name} onclick={() => pickAxis(a.name)} disabled={running}>{a.name}</button>{/each}
          </div>
          <span class="spacer"></span>
          {#if axis.armed}<span class="tag ok">armed</span>
          {:else}<button class="btn" onclick={arm} disabled={armBusy || live.stopLatched}>{armBusy ? 'Arming…' : `Arm ${axis.name}`}</button>{/if}
        </div>
        {#if armWarn}<p class="note warn">{armWarn}</p>{/if}
        {#if armError}<p class="note error">{armError}</p>{/if}
        {#if listError}<p class="note error">{listError}</p>{/if}

        {#if engines}
        <div class="sets tall">
          {#each algos as a (a.id)}
            <label class="set" class:on={cs.engines.includes(a.id)}>
              <input type="checkbox" class="ck" checked={cs.engines.includes(a.id)} onchange={() => toggleEngine(a.id)}
                disabled={running || (!cs.engines.includes(a.id) && cs.engines.length >= MAX_ENGINES)} />
              <span class="lb"><strong>{a.name}</strong><span class="wrap">{a.summary}</span></span>
              <code class="small muted">{a.id}</code>
            </label>
          {/each}
        </div>
        <p class="small muted">Each engine runs a full normal tune of {axis.name}, starting from what is on the drive now. Then the start and every result are compared on the same test move. Choose up to {MAX_ENGINES}. Every engine's result is kept as a backup.</p>
        {:else}
        <div class="sets">
          <label class="set" class:on={cs.picked.includes('current')}>
            <input type="checkbox" class="ck" checked={cs.picked.includes('current')} onchange={() => toggle('current')} disabled={running} />
            <span class="lb"><strong>On the drive now</strong><span>What {axis.name} is running with at this moment</span></span>
            <span class="save">
              <input class="input" bind:value={saveName} placeholder="Name it, e.g. My current tune" aria-label="Name for the gains on the drive now"
                onkeydown={(e) => { if (e.key === 'Enter') saveCurrent(); }} />
              <button class="btn sm" onclick={saveCurrent} disabled={saving}>{saving ? 'Saving…' : 'Save a copy'}</button>
            </span>
          </label>
          {#each shown as b (b.id)}
            <label class="set" class:on={cs.picked.includes(b.id)}>
              <input type="checkbox" class="ck" checked={cs.picked.includes(b.id)} onchange={() => toggle(b.id)}
                disabled={running || (!cs.picked.includes(b.id) && cs.picked.length >= MAX)} />
              <span class="lb"><strong>{b.label || b.id}</strong><span>{dateTime(b.created)}</span></span>
              <a class="dl" href={api.presetUrl(axis.name, b.id)} download="{axis.name}_{(b.label || b.id).replace(/[^A-Za-z0-9._-]+/g, '_')}.json"
                title="Download in the file format of the LinuxCNC servo tuning tab's presets">Export</a>
            </label>
          {/each}
        </div>
        <div class="row under">
          {#if hidden > 0}<button class="link" onclick={() => (showAll = true)}>Show {hidden} automatic {hidden === 1 ? 'backup' : 'backups'}</button>{/if}
          <button class="link" onclick={() => { importError = ''; importOpen = true; }}>Import presets from a LinuxCNC tuning tab…</button>
        </div>
        <p class="small muted">Every tune run saves the gains from before it and the gains it found, so both turn up here. Choose up to {MAX}.</p>
        {/if}
      </section>

      <section class="ready">
        {#if running && engines}
          <h2>Head to head on {axis.name}</h2>
          <p>{live.compare?.message || live.h2h?.message || 'Starting.'}</p>
          {#if !live.compare && tuneStep}<p class="small muted">{tuneStep}</p>{/if}
          <div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax={live.h2h?.of ?? 1} aria-valuenow={live.h2h?.step ?? 0}>
            <i style="width: {live.h2h?.of ? (100 * live.h2h.step) / live.h2h.of : 0}%"></i>
          </div>
          <p class="small muted">Stop or Esc halts the move and ends the head to head. The starting gains are put back either way.</p>
        {:else if running}
          <h2>Comparing on {axis.name}</h2>
          <p>{live.compare?.message || 'Starting.'}</p>
          <div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax={live.compare?.of ?? 1} aria-valuenow={live.compare?.step ?? 0}>
            <i style="width: {live.compare?.of ? (100 * live.compare.step) / live.compare.of : 0}%"></i>
          </div>
          <p class="small muted">Stop or Esc halts the move. The starting gains are put back either way.</p>
        {:else}
          <h2>{blocker2 ? 'Not ready yet' : engines ? `Ready: ${cs.engines.length} ${cs.engines.length === 1 ? 'engine' : 'engines'} on ${axis.name}` : `Ready to compare ${cs.picked.length} on ${axis.name}`}</h2>
          {#if blocker2}<p>{blocker2}</p>
          {:else if engines}
            <ul>
              <li><strong>A</strong> The start (on the drive now)</li>
              {#each cs.engines as id, i}<li><strong>{String.fromCharCode(66 + i)}</strong> {engineName(id)}</li>{/each}
            </ul>
          {:else}
            <ul>
              {#each cs.picked as id, i}<li><strong>{String.fromCharCode(65 + i)}</strong> {labelOf(id)}</li>{/each}
            </ul>
          {/if}
          <label class="field rep"><span>Scored moves for each, per pass</span>
            <select class="input num" bind:value={cs.repeats}>{#each [1, 2, 3, 5, 8] as n}<option value={n}>{n}</option>{/each}</select>
          </label>
          <button class="btn primary big" onclick={() => { atMachine = false; confirmOpen = true; }} disabled={!!blocker2}>{engines ? 'Run head to head' : 'Run comparison'}</button>
          <p class="small muted">{engines ? `${cs.engines.length} full ${cs.engines.length === 1 ? 'tune' : 'tunes'}, then two` : 'Two'} passes, in opposite order, so a warming machine does not favour whichever went first. {blocker2 ? '' : `${moves} judging moves${engines ? ' after the tunes' : ''}.`}</p>
        {/if}
        {#if runError}<p class="note error">{runError}</p>{/if}
      </section>
    </div>

    {#if res}
      <section class="section result">
        <div class="section-head">
          <h2>
            {#if res.winner && res.clear}{res.candidates.find((c) => c.id === res.winner)?.label} follows closest
            {:else if res.winner}Too close to call
            {:else}No winner{/if}
          </h2>
          <span class="muted">{res.reason}</span>
        </div>
        {#if h2h}
          <p class="note">Each engine tuned {res.axis} from the same start:
            {#each h2h.contenders as k, i}{i ? '; ' : ' '}<strong>{k.label}</strong> {STATUS_TEXT[k.status] ?? k.status}{#if k.status === 'failed' && k.message} ({k.message}){/if}{/each}.
            Each tune's full run is in History.</p>
          {#if h2h.error}<p class="note warn">{h2h.error}</p>{/if}
        {/if}
        {#if res.error}<p class="note warn">The comparison stopped early: {res.error} The starting gains are back on the drive.</p>{/if}
        <div class="cards" style="--n: {res.candidates.length}">
          {#each res.candidates as c, i (c.id)}
            <article class="card" class:win={res.clear && res.winner === c.id} class:bad={c.verdict !== 'stable' || !!c.too_loud}>
              <header>
                <span class="letter">{String.fromCharCode(65 + i)}</span>
                <div class="who">
                  <strong>{c.label}</strong>{#if contenderOf(c)}<span class="small muted">{contenderOf(c)?.profile}, {STATUS_TEXT[contenderOf(c)?.status ?? ''] ?? contenderOf(c)?.status}</span>{/if}
                  <span>
                    {#if isOnDrive(c)}<span class="tag info">on the drive</span>{/if}
                    {#if res.clear && res.winner === c.id}<span class="tag ok">best</span>{/if}
                    {#if c.verdict !== 'stable'}<span class="tag bad" title={c.why}>{VERDICT_TEXT[c.verdict] ?? c.verdict}</span>{/if}
                    {#if c.too_loud}<span class="tag bad" title={c.too_loud}>too loud</span>{/if}
                  </span>
                </div>
                {#if isOnDrive(c)}
                  <span class="small muted">nothing to do</span>
                {:else}
                  <button class="btn" class:primary={res.clear && res.winner === c.id} onclick={() => { keep = c; keepError = ''; keepOpen = true; }} disabled={live.tuning}>Keep this one</button>
                {/if}
              </header>
              <table class="data">
                <tbody>
                  {#each ROWS as m}
                    {@const v = c.metrics[m.key]}
                    {#if v !== undefined && v !== null}
                      <tr class:top={best(m.key) === c.id && !!m.err} class:loud={m.key === 'rest_noise_pct' && !!c.too_loud}>
                        <td>{m.label}<span class="unit">{m.err ? errUnit(unit) : m.unit ?? ''}</span></td>
                        <td class="r num v">{trim(v * (m.err ? 1000 : 1), m.digits)}{#if m.key === 'score' && c.spread}<span class="pm">±{trim(c.spread * 1000, 1)}</span>{/if}</td>
                        <td class="r num d">{vs(c, m.key)}</td>
                      </tr>
                    {/if}
                  {/each}
                  {#each gainKeys as k}
                    {@const [label, u] = gainLabel(k)}
                    <tr class="gain"><td>{label}<span class="unit">{u}</span></td><td class="r num v">{gainValue(k, c.gains?.[k])}</td><td></td></tr>
                  {/each}
                </tbody>
              </table>
              <div class="screen trace"><TracePlot trace={c.trace ?? null} ghost={i ? first?.trace ?? null : null} {unit} caption={i ? `faint line: ${first?.label}` : ''} /></div>
            </article>
          {/each}
        </div>
        <p class="small muted">Lower is better for score and following error. Means of {res.candidates[0].n} scored moves each; ± is the move-to-move scatter of the score. Percentages are against A.{#if res.noise_limit_pct != null} A set noisier at standstill than {trim(res.noise_limit_pct, 2)} % cannot win (the quietest set had {trim(res.reference_noise_pct ?? 0, 2)} %).{/if} Nothing above a few hundred hertz is heard, so listen to the winner before you trust it.{#if res.files} Moves saved in <code>{res.files}</code>.{/if}</p>
      </section>
    {/if}
  {/if}
</div>

<Dialog bind:open={confirmOpen} title="{axis?.name} is about to move">
  {#if engines}
  <p>{axis?.name} is tuned {cs.engines.length} {cs.engines.length === 1 ? 'time' : 'times'}, once by each engine, each time starting from the gains on the drive now. Each tune moves the axis like a normal tune run and writes gains as it goes.</p>
  <p>Then:</p>
  {/if}
  <p>{axis?.name} makes its test move{#if stim?.stroke} (+{trim(stim.stroke, 3)} {unitLabel(unit)} and back){/if} {moves} times, from where it is armed now, staying within its travel window.</p>
  <ul class="facts">
    <li>Each gain set is written to the drive in turn, measured, and replaced by the next.</li>
    <li>At the end, or on Stop, or on an error, the gains the drive has now are put back.</li>
    <li>A set that rings or trips the following-error limit stops the comparison.</li>
  </ul>
  <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> I am at the machine, the path is clear, and I can reach the E-stop.</label>
  {#snippet footer()}
    <button class="btn" onclick={() => (confirmOpen = false)}>Back</button>
    <button class="btn primary big" onclick={run} disabled={!atMachine}>Start: {axis?.name} moves now</button>
  {/snippet}
</Dialog>

<Dialog bind:open={keepOpen} title="Keep “{keep?.label}” on {axis?.name}?">
  <p>These gains are written to the drive, which stores them. What is on the drive now is backed up first, so you can come back to it from this list.</p>
  {#if keepError}<p class="note error">{keepError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (keepOpen = false)} disabled={keeping}>Back</button>
    <button class="btn primary" onclick={doKeep} disabled={keeping}>{keeping ? 'Writing…' : 'Keep this one'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={importOpen} title="Import tuning-tab presets for {axis?.name}">
  <p>Reads presets saved by the LinuxCNC servo tuning tab so they can be compared here. Give one preset file, or the folder for this axis. The files are only read.</p>
  <label class="field"><span>Path on this PC</span>
    <input class="input num" style="text-align:left" bind:value={importPath} spellcheck="false"
      placeholder="/home/you/linuxcnc/configs/mill/config/tuning/presets/{axis?.name}"
      onkeydown={(e) => { if (e.key === 'Enter' && importPath.trim()) importPresets(); }} />
  </label>
  {#if importError}<p class="note error">{importError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (importOpen = false)}>Back</button>
    <button class="btn primary" onclick={importPresets} disabled={importing || !importPath.trim()}>{importing ? 'Reading…' : 'Import'}</button>
  {/snippet}
</Dialog>

<style>
  .cfg { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(280px, 1fr); gap: 24px; align-items: start; }
  .sets { display: grid; gap: 5px; max-height: 330px; overflow: auto; }
  .set {
    display: grid; grid-template-columns: 22px minmax(0, 1fr) auto; align-items: center; gap: 10px; cursor: pointer;
    padding: 7px 12px; min-height: 50px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised);
  }
  .set.on { border-color: var(--ink); background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .ck { width: 20px; height: 20px; accent-color: var(--blue); display: block; }
  .lb { display: grid; min-width: 0; }
  .lb strong { font-size: 17px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lb span { font-size: 13.5px; color: var(--ink-3); }
  .save { display: flex; gap: 6px; align-items: center; }
  .save .input { width: 220px; height: 30px; }
  .dl { font-size: 14px; color: var(--blue); }
  .under { margin: 8px 0 4px; gap: 18px; }
  .link { border: 0; background: none; padding: 0; color: var(--blue); cursor: pointer; font: inherit; font-size: 15px; text-decoration: underline; text-underline-offset: 3px; }
  .ready {
    position: sticky; top: 12px; display: grid; gap: 10px; padding: 18px 20px 16px;
    background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--ink); border-radius: var(--r);
  }
  .ready h2 { font-size: 24px; line-height: 1.1; }
  .ready ul { margin: 0; padding: 0; list-style: none; display: grid; gap: 3px; }
  .ready li strong { display: inline-block; width: 22px; font-size: 18px; }
  .ready .btn.big { height: 52px; font-size: 20px; }
  .mode { margin: 0 0 14px; }
  .sets.tall { max-height: none; }
  .wrap { white-space: normal; }
  .rep { display: flex; align-items: center; gap: 10px; }
  .rep select { width: 70px; }
  .bar { height: 10px; background: var(--panel); border: 1px solid var(--edge); border-radius: 5px; overflow: hidden; }
  .bar i { display: block; height: 100%; background: var(--blue); transition: width 0.3s; }
  .result { margin-top: 18px; }
  .result h2 { font-size: 24px; }
  .cards { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 12px; margin-bottom: 8px; }
  .card { background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--ink-3); border-radius: var(--r); display: grid; gap: 8px; padding: 10px 12px 12px; align-content: start; min-width: 0; }
  .card.win { border-top-color: var(--green); }
  .card.bad { border-top-color: var(--stop); }
  .card header { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 12px; align-items: center; }
  .letter { font-size: 46px; font-weight: 700; line-height: 0.9; }
  .who { display: grid; gap: 3px; min-width: 0; }
  .who strong { font-size: 19px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .who > span { display: flex; gap: 5px; min-height: 22px; }
  .card td { padding-top: 4px; padding-bottom: 4px; }
  .card .v { font-size: 15px; }
  .card tr.top .v { font-weight: 700; color: var(--green); }
  .card tr.loud .v { font-weight: 700; color: var(--stop, #cc2a1e); }
  .card .d { width: 64px; color: var(--ink-3); font-size: 12.5px; }
  .card .pm { color: var(--ink-3); font-size: 12px; font-weight: 400; margin-left: 4px; }
  .card tr.gain td { color: var(--ink-2); }
  .trace { height: 190px; }
  .facts { margin: 0; padding-left: 18px; display: grid; gap: 4px; }
  .agree { font-weight: 600; padding: 8px 10px; background: var(--amber-wash); border-left: 4px solid var(--amber-fill); }
  @media (max-width: 1500px) {
    .cfg { gap: 18px; }
    .save .input { width: 180px; }
  }
</style>
