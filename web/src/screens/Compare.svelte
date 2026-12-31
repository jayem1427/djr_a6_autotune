<script lang="ts">
  // A/B: the same test move on two or more saved gain sets, scored side by side.
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { compareState as cs } from '../lib/draft.svelte';
  import { METRIC_ROWS, PHASE_TEXT, VERDICT_TEXT, dateTime, errUnit, gainLabel, gainValue, progressText, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import TracePlot from '../components/TracePlot.svelte';
  import LiveScope from '../components/LiveScope.svelte';
  import { jog } from '../lib/jog.svelte';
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
  const labelOf = (id: string) => (id === 'current' ? 'On the drive' : backups.find((b) => b.id === id)?.label ?? id);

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
      const b = await api.saveBackup(axis.name, saveName.trim() || 'Manual copy');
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
    !live.connected ? 'Not connected.'
      : !axis ? 'No tunable drive.'
      : live.tuning ? 'Tune run in progress.'
      : live.stopLatched ? 'Stop latched. Clear only after checking the machine.'
      : !axis.armed ? `${axis.name} not armed.`
      : cs.picked.length < 2 ? 'Select at least 2 gain sets.'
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
  const blocker2 = $derived(blocker && !(engines && /^Select at least 2/.test(blocker)) ? blocker
    : engines && cs.engines.length < 1 ? 'Select at least 1 engine.' : '');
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
        if (out.error && !out.compare) runError = `Engine compare stopped: ${out.error}. Original gains restored.`;
      } else {
        cs.result = await api.compare(axis.name, [...cs.picked], cs.repeats, confirmed);
      }
      await load();
    } catch (e) { runError = msg(e); } finally { running = false; }
  }
  const tuneStep = $derived.by(() => {
    const p = axis && live.tune && !live.tune.finished ? live.tune.progress[axis.name] : undefined;
    return p ? `${PHASE_TEXT[p.phase] ?? p.phase}: ${progressText(p.message)}` : '';
  });
  const h2h = $derived(cs.h2h && cs.h2h.axis === axis?.name ? cs.h2h : null);
  const STATUS_TEXT: Record<string, string> = {
    improved: 'improved', margin_limited: 'margin limited', no_change: 'no change',
    reverted: 'gave up and went back to the start', failed: 'failed', cancelled: 'stopped', 'not run': 'not run',
  };
  const contenderOf = (c: CompareRow): Contender | undefined => h2h?.contenders.find((x) => x.backup_id === c.backup_id);

  const res = $derived(cs.result && cs.result.axis === axis?.name ? cs.result : null);
  // Following error cannot hear: torque noise at standstill sits next to it.
  const ROWS = [...METRIC_ROWS.slice(0, 3), { key: 'rest_noise_pct', label: 'Torque noise at rest', unit: '%', digits: 2 }, ...METRIC_ROWS.slice(3).filter((r) => r.key !== 'racking_peak')];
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
    <p>{engines ? 'Each engine tunes from the same original gains. Results scored on the same test move.' : 'Same test move and score for each gain set, back to back.'} Original gains restored at the end.</p>
  </div>
  <div class="seg mode" role="group" aria-label="Compare type">
    <button aria-pressed={!engines} onclick={() => (cs.mode = 'sets')} disabled={running}>Gain sets</button>
    <button aria-pressed={engines} onclick={() => (cs.mode = 'engines')} disabled={running}>Tuning engines</button>
  </div>

  {#if !live.connected}
    <div class="empty"><p>Not connected</p><a class="btn primary" href="#/setup">Scan for drives</a></div>
  {:else if !axis}
    <p class="empty">No tunable drive.</p>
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
            <!-- Disarm here too (issue #29): same key as on Tune. -->
            <button class="btn" onclick={() => jog.disarm(axis.name)} disabled={running || axis.busy || live.tuning}
              title={axis.vertical ? `${axis.name} is vertical: the brake holds it once off` : 'Drive off'}>Disarm {axis.name}</button>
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
        <p class="small muted">One full tune run of {axis.name} per engine, from the gains on the drive. Max {MAX_ENGINES} engines. Each result is saved as a backup.</p>
        {:else}
        <div class="sets">
          <label class="set" class:on={cs.picked.includes('current')}>
            <input type="checkbox" class="ck" checked={cs.picked.includes('current')} onchange={() => toggle('current')} disabled={running} />
            <span class="lb"><strong>On the drive</strong><span>Present gains of {axis.name}</span></span>
            <span class="save">
              <input class="input" bind:value={saveName} placeholder="Name" aria-label="Name for the gains on the drive"
                onkeydown={(e) => { if (e.key === 'Enter') saveCurrent(); }} />
              <button class="btn sm" onclick={saveCurrent} disabled={saving}>{saving ? 'Saving…' : 'Save copy'}</button>
            </span>
          </label>
          {#each shown as b (b.id)}
            <label class="set" class:on={cs.picked.includes(b.id)}>
              <input type="checkbox" class="ck" checked={cs.picked.includes(b.id)} onchange={() => toggle(b.id)}
                disabled={running || (!cs.picked.includes(b.id) && cs.picked.length >= MAX)} />
              <span class="lb"><strong>{b.label || b.id}</strong><span>{dateTime(b.created)}</span></span>
              <a class="dl" href={api.presetUrl(axis.name, b.id)} download="{axis.name}_{(b.label || b.id).replace(/[^A-Za-z0-9._-]+/g, '_')}.json"
                title="LinuxCNC servo tuning tab preset format">Export</a>
            </label>
          {/each}
        </div>
        <div class="row under">
          {#if hidden > 0}<button class="link" onclick={() => (showAll = true)}>Show {hidden} automatic {hidden === 1 ? 'backup' : 'backups'}</button>{/if}
          <button class="link" onclick={() => { importError = ''; importOpen = true; }}>Import LinuxCNC presets…</button>
        </div>
        <p class="small muted">Each tune run saves its previous and its result gains here. Max {MAX} sets.</p>
        {/if}
      </section>

      <section class="ready">
        {#if running && engines}
          <h2>Engine compare: {axis.name}</h2>
          <!-- Follow the run (issue #29): which engine is tuning, its phase, and the axis live. -->
          <ol class="engines" aria-label="Engines">
            {#each cs.engines as id, i}
              {@const st = !live.h2h ? 'wait' : live.h2h.step - 1 > i ? 'done' : live.h2h.step - 1 === i ? 'now' : 'wait'}
              <li class={st}><strong>{String.fromCharCode(66 + i)}</strong> {engineName(id)}
                <span class="st">{st === 'done' ? 'tuned, start gains back' : st === 'now' ? (tuneStep || 'tuning') : 'waiting'}</span></li>
            {/each}
            <li class={live.h2h && live.h2h.step >= live.h2h.of ? 'now' : 'wait'}><strong>✓</strong> Test moves of every result
              <span class="st">{live.h2h && live.h2h.step >= live.h2h.of ? (live.compare?.message || 'running') : 'waiting'}</span></li>
          </ol>
          <div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax={live.h2h?.of ?? 1} aria-valuenow={live.h2h?.step ?? 0}>
            <i style="width: {live.h2h?.of ? (100 * live.h2h.step) / live.h2h.of : 0}%"></i>
          </div>
          <div class="screen live"><LiveScope buf={live.scope[axis.name]} unit={unitLabel(unit)} errUnit={errUnit(unit)} label="{axis.name} live" /></div>
          <p class="small muted">On the drive now: {live.h2h && live.h2h.step - 1 < cs.engines.length && live.h2h.step > 0 ? `gains of ${engineName(cs.engines[live.h2h.step - 1])} as they are tuned` : 'each result in turn'}. STOP or Esc halts the move and ends the compare; the original gains go back in every case. Only Write to drive keeps a result.</p>
        {:else if running}
          <h2>Compare: {axis.name}</h2>
          <p>{live.compare?.message || 'Starting'}</p>
          <div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax={live.compare?.of ?? 1} aria-valuenow={live.compare?.step ?? 0}>
            <i style="width: {live.compare?.of ? (100 * live.compare.step) / live.compare.of : 0}%"></i>
          </div>
          <div class="screen live"><LiveScope buf={live.scope[axis.name]} unit={unitLabel(unit)} errUnit={errUnit(unit)} label="{axis.name} live" /></div>
          <p class="small muted">STOP or Esc halts the move. Original gains restored in every case.</p>
        {:else}
          <h2>Compare plan: {axis.name}{blocker2 ? '' : engines ? `, ${cs.engines.length} ${cs.engines.length === 1 ? 'engine' : 'engines'}` : `, ${cs.picked.length} sets`}</h2>
          {#if blocker2}<p>{blocker2}</p>
          {:else if engines}
            <ul>
              <li><strong>A</strong> Original gains</li>
              {#each cs.engines as id, i}<li><strong>{String.fromCharCode(66 + i)}</strong> {engineName(id)}</li>{/each}
            </ul>
          {:else}
            <ul>
              {#each cs.picked as id, i}<li><strong>{String.fromCharCode(65 + i)}</strong> {labelOf(id)}</li>{/each}
            </ul>
          {/if}
          <label class="field rep"><span>Scored moves per set and pass</span>
            <select class="input num" bind:value={cs.repeats}>{#each [1, 2, 3, 5, 8] as n}<option value={n}>{n}</option>{/each}</select>
          </label>
          <button class="btn primary big" onclick={() => { atMachine = false; confirmOpen = true; }} disabled={!!blocker2}>{engines ? 'Run engine compare' : 'Run compare'}</button>
          <p class="small muted">{engines ? `${cs.engines.length} full tune ${cs.engines.length === 1 ? 'run' : 'runs'}, then two` : 'Two'} passes in opposite order (cancels thermal drift). {blocker2 ? '' : `${moves} test moves.`}</p>
        {/if}
        {#if runError}<p class="note error">{runError}</p>{/if}
      </section>
    </div>

    {#if res}
      <section class="section result">
        <div class="section-head">
          <h2>
            {#if res.winner && res.clear}{res.candidates.find((c) => c.id === res.winner)?.label}: lowest score
            {:else if res.winner}No clear winner
            {:else}No winner{/if}
          </h2>
          <span class="muted">{res.reason}</span>
        </div>
        {#if h2h}
          <p class="note">Tune runs on {res.axis}, same original gains:
            {#each h2h.contenders as k, i}{i ? '; ' : ' '}<strong>{k.label}</strong> {STATUS_TEXT[k.status] ?? k.status}{#if k.status === 'failed' && k.message} ({k.message}){/if}{/each}.
            Run records in History.</p>
          {#if h2h.error}<p class="note warn">{h2h.error}</p>{/if}
        {/if}
        {#if res.error}<p class="note warn">Compare stopped: {res.error} Original gains on the drive.</p>{/if}
        <div class="cards" style="--n: {res.candidates.length}">
          {#each res.candidates as c, i (c.id)}
            <article class="card" class:win={res.clear && res.winner === c.id} class:bad={c.verdict !== 'stable' || !!c.too_loud}>
              <header>
                <span class="letter">{String.fromCharCode(65 + i)}</span>
                <div class="who">
                  <strong>{c.label}</strong>{#if contenderOf(c)}<span class="small muted">{STATUS_TEXT[contenderOf(c)?.status ?? ''] ?? contenderOf(c)?.status}</span>{/if}
                  <span>
                    {#if isOnDrive(c)}<span class="tag info">on the drive</span>{/if}
                    {#if res.clear && res.winner === c.id}<span class="tag ok">lowest score</span>{/if}
                    {#if c.verdict !== 'stable'}<span class="tag bad" title={c.why}>{VERDICT_TEXT[c.verdict] ?? c.verdict}</span>{/if}
                    {#if c.too_loud}<span class="tag bad" title={c.too_loud}>over noise limit</span>{/if}
                  </span>
                </div>
                {#if isOnDrive(c)}
                  <span></span>
                {:else}
                  <button class="btn" class:primary={res.clear && res.winner === c.id} onclick={() => { keep = c; keepError = ''; keepOpen = true; }} disabled={live.tuning}>Write to drive</button>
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
              <div class="screen trace"><TracePlot trace={c.trace ?? null} ghost={i ? first?.trace ?? null : null} {unit} ghostName="A" /></div>
            </article>
          {/each}
        </div>
        <p class="small muted">Mean of {res.candidates[0].n} scored moves. ± = move-to-move scatter of the score. Percentages relative to A.{#if res.noise_limit_pct != null} Torque noise limit at rest {trim(res.noise_limit_pct, 2)} %, reference {trim(res.reference_noise_pct ?? 0, 2)} %.{/if} Noise above 500 Hz is not measured: check by ear before keeping a set.{#if res.files} Captures: <code>{res.files}</code>.{/if}</p>
      </section>
    {/if}
  {/if}
</div>

<Dialog bind:open={confirmOpen} title="Run compare: {axis?.name} moves">
  {#if engines}
  <p>{cs.engines.length} full tune {cs.engines.length === 1 ? 'run' : 'runs'} on {axis?.name}, one per engine, each from the gains on the drive. Each run moves the axis and writes gains.</p>
  {/if}
  <p>{engines ? 'Then the' : 'The'} test move of {axis?.name}{#if stim?.stroke} (+{trim(stim.stroke, 3)} {unitLabel(unit)} and back){/if} runs {moves} times from the armed position, inside the travel window.</p>
  <ul class="facts">
    <li>Each gain set is written to the drive in turn and measured.</li>
    <li>The present gains are restored at the end, on STOP and on an error.</li>
    <li>Ringing or a following error trip ends the compare.</li>
  </ul>
  <label class="check agree"><input type="checkbox" bind:checked={atMachine} /> At the machine, path clear, E-stop within reach.</label>
  {#snippet footer()}
    <button class="btn" onclick={() => (confirmOpen = false)}>Back</button>
    <button class="btn primary big" onclick={run} disabled={!atMachine}>Start motion</button>
  {/snippet}
</Dialog>

<Dialog bind:open={keepOpen} title="Write “{keep?.label}” to {axis?.name}">
  <p>Stored in the drive's EEPROM. Backup of the present gains saved first and added to this list.</p>
  {#if keepError}<p class="note error">{keepError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (keepOpen = false)} disabled={keeping}>Back</button>
    <button class="btn primary" onclick={doKeep} disabled={keeping}>{keeping ? 'Writing…' : 'Write to drive'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={importOpen} title="Import LinuxCNC presets for {axis?.name}">
  <p>Preset file, or folder of this axis, from the LinuxCNC servo tuning tab. Read only.</p>
  <label class="field"><span>Path on this PC</span>
    <input class="input num" style="text-align:left" bind:value={importPath} spellcheck="false"
      placeholder="/home/user/linuxcnc/configs/mill/config/tuning/presets/{axis?.name}"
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
  .engines { margin: 0; padding: 0; list-style: none; display: grid; gap: 4px; font-size: 16px; }
  .engines li { display: grid; grid-template-columns: 22px auto 1fr; gap: 8px; align-items: baseline; }
  .engines .st { justify-self: end; font-size: 13.5px; color: var(--ink-3); text-align: right; }
  .engines li.now { font-weight: 700; }
  .engines li.now .st { color: var(--blue); font-weight: 600; }
  .engines li.done { color: var(--ink-3); }
  .live { height: 220px; }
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
  .card .d { width: 64px; white-space: nowrap; color: var(--ink-3); font-size: 12.5px; }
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
