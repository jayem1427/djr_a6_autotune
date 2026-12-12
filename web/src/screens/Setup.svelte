<script lang="ts">
  import { onMount } from 'svelte';
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { AXIS_NAMES, blankAxis, progress, scanCache, setupDraft as sd } from '../lib/draft.svelte';
  import { diLabel, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import TravelBar from '../components/TravelBar.svelte';
  import type { AxisSetup, IniCandidate, LimitInput, MachineSetup } from '../lib/types';

  const _props: { arg?: string } = $props();

  let loading = $state(false);
  let saving = $state(false);
  let iniPath = $state('');
  let importing = $state(false);
  let importError = $state('');
  let importOpen = $state(false);
  let reconnectOpen = $state(false);
  let reconnecting = $state('');
  let reconnectError = $state('');
  // What the prompt promised when it opened; the live values change under it as the steps run.
  let plan = $state<{ reconnect: boolean; changed: string[]; armed: string[]; from: string; to: string }>({ reconnect: false, changed: [], armed: [], from: '', to: '' });

  // scale helper
  let encCounts = $state(131072);
  let lead = $state(10);
  let ratio = $state(1);

  const draft = $derived(sd.draft);
  const axis = $derived<AxisSetup | undefined>(draft?.axes[sd.selected]);
  const liveAxis = $derived(axis ? live.axes.find((a) => a.slave === axis.slave) : undefined);
  const u = $derived(unitLabel(axis?.unit));

  // The service writes "axis X: ..." (the demo writes "X: ..."); either way the warning belongs to that axis.
  const ownerOf = (w: string) => draft?.axes.find((a) => a.name && (w.startsWith(`axis ${a.name}:`) || w.startsWith(`${a.name}:`)))?.name;
  const strip = (w: string, name: string) => { const t = w.slice(w.indexOf(name + ':') + name.length + 1).trim(); return t.charAt(0).toUpperCase() + t.slice(1); };
  const warningsFor = (name: string) => sd.warnings.filter((w) => ownerOf(w) === name).map((w) => strip(w, name));
  const generalWarnings = $derived(sd.warnings.filter((w) => !ownerOf(w)));

  const computed = $derived.by(() => {
    if (!axis || !(encCounts > 0)) return NaN;
    if (axis.unit === 'mm') return lead > 0 ? (encCounts * (ratio > 0 ? ratio : 1)) / lead : NaN;
    return ratio > 0 ? (encCounts * ratio) / 360 : NaN;
  });

  const slaveChoices = $derived.by(() => {
    const set = new Set<number>();
    scanCache.slaves?.forEach((s) => s.profile_id && set.add(s.position));
    live.axes.forEach((a) => set.add(a.slave));
    draft?.axes.forEach((a) => set.add(a.slave));
    return [...set].sort((a, b) => a - b);
  });

  async function load(force = false) {
    if (sd.draft && !force) return;
    loading = true;
    try {
      sd.load(await api.getSetup());
      sd.error = '';
    } catch (e) { sd.error = msg(e); } finally { loading = false; }
  }
  let candidates = $state<IniCandidate[]>([]);
  onMount(() => {
    load();
    api.linuxcncConfigs().then((c) => (candidates = c)).catch(() => {});
  });
  // Offer the import up front until a setup has come from a file or been saved by hand.
  const fresh = $derived(!!draft && (!draft.source || draft.source === 'manual') && !progress.setupSaved);

  // Which drive is which: a motor turned by hand shows up as a moving position.
  const lastPos = new Map<number, number>();
  let moved = $state<Record<number, number>>({});
  $effect(() => {
    const t = Date.now();
    let next: Record<number, number> | null = null;
    for (const a of live.status?.axes ?? []) {
      const was = lastPos.get(a.slave);
      lastPos.set(a.slave, a.pos);
      if (was !== undefined && !a.armed && Math.abs(a.pos - was) > 0.004) (next ??= { ...moved })[a.slave] = t;
    }
    if (next) moved = next;
  });
  let tick = $state(Date.now());
  $effect(() => { const id = setInterval(() => (tick = Date.now()), 500); return () => clearInterval(id); });
  const turning = (slave: number) => tick - (moved[slave] ?? 0) < 1500;

  const sourceOf = (li: LimitInput) => (li.source_slave ?? axis?.slave ?? 0);
  const inputOn = (li: LimitInput) => live.axes.find((a) => a.slave === sourceOf(li))?.di[li.bit];
  const fmtv = (v: number | undefined, d = 3) => (typeof v === 'number' && Number.isFinite(v) ? trim(v, d) : 'auto');

  function localProblems(): string {
    for (const a of draft?.axes ?? []) {
      const nums: [string, unknown][] = [
        ['scale', a.counts_per_unit], ['negative travel', a.travel_neg], ['positive travel', a.travel_pos],
        ['max velocity', a.max_vel], ['max acceleration', a.max_accel], ['max jerk', a.max_jerk],
        ['following error trip', a.ferr_trip],
      ];
      for (const [what, v] of nums) if (typeof v !== 'number' || !Number.isFinite(v)) return `${a.name || 'Axis'}: ${what} needs a number.`;
    }
    return '';
  }

  function body(): MachineSetup {
    const out = JSON.parse(JSON.stringify(draft));
    for (const a of out.axes) {
      for (const l of a.limit_inputs) if (l.source_slave === undefined || l.source_slave === a.slave) l.source_slave = null;
      for (const f of a.followers ?? []) for (const l of f.limit_inputs) if (l.source_slave === undefined || l.source_slave === f.slave) l.source_slave = null;
      a.stimulus = Object.fromEntries(Object.entries(a.stimulus ?? {}).filter(([, v]) => typeof v === 'number' && Number.isFinite(v as number)));
    }
    return out;
  }

  // What the server will not change on a connected bus: these are fixed when
  // the bus is opened, so saving them means disconnecting and connecting again.
  const structural = $derived.by((): string[] => {
    if (!draft || !sd.saved) return [];
    const old: MachineSetup = JSON.parse(sd.saved);
    const out: string[] = [];
    if (old.interface !== draft.interface) out.push('the network interface');
    if (old.cycle_us !== draft.cycle_us) out.push(`the bus cycle (${old.cycle_us} to ${draft.cycle_us} µs)`);
    const sig = (a: AxisSetup) => `${a.name}\u0000${a.slave}`;
    if (old.axes.map(sig).join('|') !== draft.axes.map(sig).join('|')) out.push('which drive is which axis');
    const gang = (s: MachineSetup) => JSON.stringify(s.axes.map((a) => [(a.followers ?? []).map((f) => [f.slave, f.direction, f.limit_inputs.length]), a.followers?.length ? a.racking_limit : null]));
    if (gang(old) !== gang(draft)) out.push('the second drive of a gantry');
    const lim = (s: MachineSetup) => JSON.stringify(s.axes.map((a) => a.limit_inputs.map((l) => [l.bit, l.active_high, l.side, l.label, l.source_slave ?? a.slave])));
    if (lim(old) !== lim(draft)) out.push('the limit inputs');
    return out;
  });
  const armedNames = $derived.by(() => { live.status; return live.axes.filter((a) => a.armed).map((a) => a.name); });
  const needsReconnect = $derived(live.connected && structural.length > 0);
  const needsDisarm = $derived(live.connected && armedNames.length > 0);

  function finishSave(out: { setup: MachineSetup; warnings: string[] }, note: string) {
    sd.load(out.setup);
    sd.warnings = out.warnings;
    sd.error = '';
    progress.markSetupSaved();
    sd.savedNote = note + (out.warnings.length ? ` ${out.warnings.length} to check.` : '');
    live.loadSetup();
  }

  // "Save and continue": go on to Tune once the save is through, unless it
  // came back with something to check. Then stay, so the warnings are read.
  let thenTune = false;
  function onward() {
    const go = thenTune && live.connected && !sd.warnings.length;
    thenTune = false;
    if (go) location.hash = '#/tune';
  }

  async function save(e?: Event, next = false) {
    if (!draft) return;
    thenTune = next;
    sd.savedNote = '';
    const problem = localProblems();
    if (problem) { sd.error = problem; return; }
    if (live.tuning) { sd.error = 'A tune run is in progress. The setup can be saved when it has finished.'; return; }
    if (needsReconnect || needsDisarm) {
      plan = { reconnect: needsReconnect, changed: structural, armed: armedNames, from: live.status?.interface ?? '', to: draft.interface };
      reconnectError = ''; reconnecting = ''; reconnectOpen = true;
      return;
    }
    saving = true;
    try {
      finishSave(await api.putSetup(body()), live.connected ? 'Saved. Applies at the next arm.' : 'Saved.');
      onward();
    } catch (e) { sd.error = msg(e); } finally { saving = false; }
  }

  /** Disarm, disconnect if the change needs it, save, and connect again. */
  async function saveAround() {
    if (!draft) return;
    reconnectError = '';
    const again = plan.reconnect;
    let step = '';
    try {
      for (const name of live.axes.filter((a) => a.armed).map((a) => a.name)) { step = reconnecting = `Disarming ${name}`; await api.disarm(name); }
      if (again) { step = reconnecting = 'Disconnecting'; await api.disconnect(); }
      step = reconnecting = 'Saving';
      const out = await api.putSetup(body());
      if (again) {
        finishSave(out, 'Saved.');
        step = reconnecting = 'Connecting again';
        await api.connect();
        sd.savedNote = sd.savedNote.replace('Saved.', 'Saved, bus reconnected.');
      } else {
        finishSave(out, 'Saved.');
      }
      reconnectOpen = false;
      onward();
    } catch (e) {
      const where = step === 'Connecting again'
        ? 'The setup was saved, but the bus did not come back'
        : step === 'Saving' && again ? 'The bus is disconnected and the setup was not saved'
        : `${step} failed`;
      reconnectError = `${where}: ${msg(e)}`;
    } finally { reconnecting = ''; }
  }

  async function discard() {
    sd.warnings = []; sd.savedNote = ''; sd.importNotes = [];
    await load(true);
  }

  function importFrom(path: string) { iniPath = path; return importIni(); }
  async function importIni() {
    importing = true; importError = ''; sd.importNotes = [];
    const from = live.log.length ? live.log[live.log.length - 1] : null;
    try {
      const setup = await api.importLinuxcnc(iniPath);
      const keepIface = draft?.interface;
      sd.draft = JSON.parse(JSON.stringify(setup));
      if (sd.draft && !sd.draft.interface && keepIface) sd.draft.interface = keepIface;
      sd.selected = 0;
      sd.warnings = []; sd.savedNote = '';
      // The importer reports what it could not carry over as log lines.
      const i = from ? live.log.indexOf(from) : -1;
      sd.importNotes = live.log.slice(i + 1).filter((l) => l.level !== 'info').map((l) => l.message.replace(/^Import:\s*/, ''));
      importOpen = false;
    } catch (e) { importError = msg(e); } finally { importing = false; }
  }

  function addAxis() {
    if (!draft) return;
    const used = new Set(draft.axes.map((a) => a.name));
    const usedSlaves = new Set(draft.axes.map((a) => a.slave));
    const name = AXIS_NAMES.find((n) => !used.has(n)) ?? `J${draft.axes.length}`;
    const slave = slaveChoices.find((s) => !usedSlaves.has(s)) ?? (Math.max(-1, ...usedSlaves) + 1);
    draft.axes.push(blankAxis(name, slave));
    sd.selected = draft.axes.length - 1;
  }
  function removeAxis() {
    if (!draft || !axis) return;
    draft.axes.splice(sd.selected, 1);
    sd.selected = Math.max(0, sd.selected - 1);
  }
  function addLimit() {
    if (!axis) return;
    const used = new Set(axis.limit_inputs.map((l) => l.bit));
    const bit = [0, 1, 2, 3, 4].find((b) => !used.has(b)) ?? 0;
    axis.limit_inputs.push({ bit, active_high: true, side: 'both', label: '', source_slave: null } as LimitInput);
  }
  const diCount = $derived(Math.max(5, liveAxis?.di.length ?? 0));
  const mapped = (bit: number) => axis?.limit_inputs.find((l) => l.bit === bit);
  const diNames = $derived(liveAxis?.di_labels ?? scanCache.slaves?.find((s) => s.position === axis?.slave)?.di_labels);
  const driveName = (pos: number) => live.axes.find((a) => a.slave === pos)?.profile_name ?? scanCache.slaves?.find((s) => s.position === pos)?.profile_name ?? '';
  // A gantry: the axis' second drive. Any drive not already used by an axis or another gang.
  const follower = $derived(axis?.followers?.[0]);
  const followerChoices = $derived.by(() => {
    if (!draft || !axis) return [] as number[];
    const taken = new Set<number>();
    for (const a of draft.axes) {
      taken.add(a.slave);
      if (a !== axis) for (const f of a.followers ?? []) taken.add(f.slave);
    }
    return slaveChoices.filter((s) => !taken.has(s));
  });
  function setFollower(v: string) {
    if (!axis) return;
    if (v === '') { axis.followers = []; return; }
    const slave = Number(v);
    axis.followers = [{ slave, direction: follower?.direction ?? 1, limit_inputs: follower?.slave === slave ? follower.limit_inputs : [] }];
    if (!(axis.racking_limit && axis.racking_limit > 0)) axis.racking_limit = 0.2;
  }
  const fixedGains = $derived(liveAxis?.tunable === false || scanCache.slaves?.find((s) => s.position === axis?.slave)?.tunable === false);
</script>

<div class="page">
  <div class="page-head">
    <h1>Set up</h1>
    {#if draft}
      <label class="field inline"><span class="sr">Machine name</span><input class="input" bind:value={draft.name} style="width: 220px" aria-label="Machine name" /></label>
    {/if}
    <span class="spacer"></span>
    {#if sd.dirty}
      <span class="tag warn">{needsReconnect ? 'Unsaved changes, need a reconnect' : 'Unsaved changes'}</span>
    {:else if sd.savedNote}
      <span class="saved" class:warn={sd.warnings.length > 0} role="status" title={sd.savedNote.includes('next arm') ? 'Travel, limit inputs and the following-error trip are sent to a drive when its axis is armed.' : undefined}>{sd.savedNote}</span>
    {:else if draft?.source && draft.source !== 'manual'}
      <span class="saved src" title={draft.source}>Imported from {draft.source.split(/[\\/]/).pop()}</span>
    {/if}
    {#if !fresh}<button class="btn" onclick={() => { importError = ''; importOpen = true; }}>Import LinuxCNC config</button>{/if}
    {#if sd.dirty}<button class="btn" onclick={discard} disabled={saving}>Discard changes</button>{/if}
    {#if !sd.dirty && progress.setupSaved && live.connected}
      <a class="btn primary" href="#/tune">Continue to tune</a>
    {:else if live.connected}
      <button class="btn" onclick={save} disabled={!draft || saving}>Save</button>
      <button class="btn primary" onclick={(e) => save(e, true)} disabled={!draft || saving}>{saving ? 'Saving…' : 'Save and continue'}</button>
    {:else}
      <button class="btn primary" onclick={save} disabled={!draft || saving}>{saving ? 'Saving…' : 'Save'}</button>
    {/if}
  </div>

  {#if fresh}
    <div class="import">
      <div class="txt">
        <strong>Already run this machine with LinuxCNC?</strong>
        <span>Import its config to fill in axes, scale, speeds and limit switches.</span>
      </div>
      {#each candidates.slice(0, 2) as c}
        <button class="btn" onclick={() => importFrom(c.path)} disabled={importing} title={c.path}>Import {c.name}</button>
      {/each}
      <button class="btn" class:primary={!candidates.length} onclick={() => { importError = ''; importOpen = true; }}>{candidates.length ? 'Another file…' : 'Import a config…'}</button>
    </div>
    {#if importError && !importOpen}<p class="note error gap">{importError}</p>{/if}
  {/if}

  {#if sd.error}<p class="note error gap">{sd.error}</p>{/if}
  {#if generalWarnings.length}
    <div class="note warn gap"><ul>{#each generalWarnings as w}<li>{w}</li>{/each}</ul></div>
  {/if}
  {#if sd.importNotes.length}
    <div class="note warn gap"><div><strong>The import left these for you to check</strong><ul>{#each sd.importNotes as n}<li>{n}</li>{/each}</ul></div></div>
  {/if}

  {#if loading && !draft}
    <p class="empty">Reading the saved setup.</p>
  {:else if draft}
    <div class="body">
      <div class="axes">
        <div class="tabs" role="tablist" aria-label="Axes" aria-orientation="vertical">
          {#each draft.axes as a, i}
            {@const n = warningsFor(a.name).length}
            <button role="tab" aria-selected={i === sd.selected} onclick={() => (sd.selected = i)} class:turning={turning(a.slave)}>
              <span class="nm">{a.name || '?'}</span>
              <span class="sub">drive {a.slave}{#if a.followers?.length} + {a.followers[0].slave}{/if}{#if turning(a.slave)} <em>moving</em>{/if}</span>
              {#if n}<span class="tag warn" title="{n} warning(s)">{n}</span>{/if}
            </button>
          {/each}
        </div>
        <button class="btn sm" onclick={addAxis}>Add axis</button>
        {#if axis}<button class="btn sm quiet" onclick={removeAxis}>Remove {axis.name}</button>{/if}
        {#if live.connected && draft.axes.length > 1}
          <p class="small muted which"><strong>Which drive is which?</strong> Turn a motor by hand. Its row here says "moving".</p>
        {/if}
      </div>

      {#if !axis}
        <p class="empty">No axes yet. Add one, or connect first so the drives that are found become axes.</p>
      {:else}
        <div class="form" role="tabpanel">
          {#if warningsFor(axis.name).length}
            <div class="note warn span"><ul>{#each warningsFor(axis.name) as w}<li>{w}</li>{/each}</ul></div>
          {/if}

          <section class="section">
            <h2 class="with-side">The axis{#if driveName(axis.slave)}<span class="side">{driveName(axis.slave)}</span>{/if}</h2>
            <div class="g2">
              <label class="field"><span>Name</span><input class="input" bind:value={axis.name} maxlength="8" /></label>
              <label class="field"><span>Drive</span>
                <select class="input num" bind:value={axis.slave} aria-label="Drive (bus position)">
                  {#each slaveChoices as s}<option value={s}>{s}</option>{/each}
                </select>
              </label>
            </div>
            <div class="field"><span>Moves</span>
              <div class="seg">
                <button aria-pressed={axis.unit === 'mm'} onclick={() => (axis.unit = 'mm')}>In a line, mm</button>
                <button aria-pressed={axis.unit === 'deg'} onclick={() => (axis.unit = 'deg')}>Around, degrees</button>
              </div>
            </div>
            {#if fixedGains}<p class="small muted">This drive can be jogged and watched, not tuned.</p>{/if}
            <label class="check"><input type="checkbox" bind:checked={axis.vertical} /> Vertical axis, loaded by gravity</label>
            {#if axis.vertical}<p class="small muted">Test moves start upward, and holding torque is not counted as noise.</p>{/if}

            <h2 class="sub-h">Scale</h2>
            <label class="field"><span>Encoder counts per {axis.unit === 'mm' ? 'mm' : 'degree'}</span>
              <div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.counts_per_unit} /><span class="unit">counts/{u}</span></div>
            </label>
            <details class="calc">
              <summary>Work it out from the {axis.unit === 'mm' ? 'screw' : 'gearing'}</summary>
              <div class="g3">
                <label class="field"><span>Counts per motor rev</span><input class="input num" type="number" min="1" bind:value={encCounts} /></label>
                {#if axis.unit === 'mm'}
                  <label class="field"><span>Screw lead</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={lead} /><span class="unit">mm/rev</span></div></label>
                  <label class="field"><span>Motor revs / screw rev</span><input class="input num" type="number" step="any" min="0" bind:value={ratio} /></label>
                {:else}
                  <label class="field wide"><span>Motor revs per table rev</span><input class="input num" type="number" step="any" min="0" bind:value={ratio} /></label>
                {/if}
              </div>
              <div class="row">
                <span class="num res">{Number.isFinite(computed) ? trim(computed, 4) : '--'}<span class="unit">counts/{u}</span></span>
                <span class="grow"></span>
                <button class="btn sm" disabled={!Number.isFinite(computed)} onclick={() => (axis.counts_per_unit = Number(computed.toFixed(6)))}>Use this scale</button>
              </div>
            </details>
          </section>

          <section class="section">
            <h2>How far it may move</h2>
            <p class="small muted lead">No homing: where the axis sits at Start is zero. Moves stay inside this window.</p>
            <div class="g2">
              <label class="field"><span>Toward negative</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.travel_neg} /><span class="unit">{u}</span></div></label>
              <label class="field"><span>Toward positive</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.travel_pos} /><span class="unit">{u}</span></div></label>
            </div>
            <TravelBar travel={[-(axis.travel_neg || 0), axis.travel_pos || 0]} rel={0} unit={axis.unit} live={false} />

            <h2 class="sub-h">Limit switches</h2>
            <p class="small muted lead">
              {#if liveAxis}Press a switch by hand and watch which input lights.{:else}Connect to see the drive's inputs live.{/if}
            </p>
            <div class="di" class:dead={!liveAxis} aria-label="Drive digital inputs, live">
              {#each Array(diCount) as _, bit}
                {@const m = axis.limit_inputs.find((l) => l.bit === bit && sourceOf(l) === axis.slave)}
                <div class="dibit" class:mapped={!!m}>
                  <span class="lamp" class:on={liveAxis?.di[bit]} class:red={!!m}></span>
                  <span class="num">{diLabel(diNames, bit)}</span>
                  <span class="use">{m ? (m.side === 'both' ? 'both ends' : m.side === 'neg' ? 'negative' : 'positive') : ''}</span>
                </div>
              {/each}
            </div>
            {#each axis.limit_inputs as li, i}
              <div class="lim">
                <label class="field"><span>Input</span>
                  <select class="input num" bind:value={li.bit}>{#each Array(diCount) as _, b}<option value={b}>{diLabel(diNames, b)}</option>{/each}</select>
                </label>
                <label class="field"><span>Wired to</span>
                  <select class="input" value={li.source_slave ?? axis.slave} aria-label="Drive this switch is wired to"
                    onchange={(e) => { const v = Number((e.currentTarget as HTMLSelectElement).value); li.source_slave = v === axis.slave ? null : v; }}>
                    {#each slaveChoices as s}<option value={s}>{s === axis.slave ? 'This drive' : `Drive ${s}` + (draft.axes.find((a) => a.slave === s) ? ` (${draft.axes.find((a) => a.slave === s)?.name})` : '')}</option>{/each}
                  </select>
                </label>
                <label class="field"><span>Stops</span>
                  <select class="input" bind:value={li.side}>
                    <option value="neg">Negative end</option><option value="pos">Positive end</option><option value="both">Both ends</option>
                  </select>
                </label>
                <label class="field"><span>Tripped when</span>
                  <select class="input" bind:value={li.active_high}><option value={true}>Input on</option><option value={false}>Input off</option></select>
                </label>
                <label class="field lbl"><span>Label</span><input class="input" bind:value={li.label} placeholder="e.g. X end stops" /></label>
                <div class="limfoot">
                  {#if live.connected}
                    <span class="lamp red" class:on={inputOn(li) === li.active_high}></span>
                    <span class="small">{inputOn(li) === undefined ? 'not on the bus' : inputOn(li) === li.active_high ? 'tripped now' : 'clear'}</span>
                  {/if}
                  <button class="btn sm quiet" onclick={() => axis.limit_inputs.splice(i, 1)} aria-label="Remove this limit input">Remove</button>
                </div>
              </div>
            {/each}
            {#if !axis.limit_inputs.length}
              <p class="note warn">No limit switch. Only the travel window protects this axis.</p>
            {/if}
            <div><button class="btn sm" onclick={addLimit}>Add a limit switch</button></div>
          </section>

          <section class="section more">
            <h2>More settings</h2>
            <details class="set">
              <summary><span>Speed and acceleration</span><span class="val num">{fmtv(axis.max_vel)} {u}/s, {fmtv(axis.max_accel)} {u}/s&sup2;</span></summary>
              <div class="g3">
                <label class="field"><span>Velocity</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.max_vel} /><span class="unit">{u}/s</span></div></label>
                <label class="field"><span>Acceleration</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.max_accel} /><span class="unit">{u}/s&sup2;</span></div></label>
                <label class="field"><span>Jerk</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.max_jerk} /><span class="unit">{u}/s&sup3;</span></div></label>
              </div>
              {#if axis.unit === 'mm' && axis.max_vel > 0}
                <p class="small muted">Velocity is {trim(axis.max_vel * 0.06, 2)} m/min. Acceleration is {trim(axis.max_accel / 9806.65, 2)} g.</p>
              {/if}
            </details>
            <details class="set">
              <summary><span>Test move for tuning</span><span class="val num">{axis.stimulus.stroke ? `${fmtv(axis.stimulus.stroke)} ${u} at ${fmtv(axis.stimulus.feed, 0)} ${u}/min` : 'automatic'}</span></summary>
              <div class="g3">
                <label class="field"><span>Stroke</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.stimulus.stroke} placeholder="auto" /><span class="unit">{u}</span></div></label>
                <label class="field"><span>Feed</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.stimulus.feed} placeholder="auto" /><span class="unit">{u}/min</span></div></label>
                <label class="field"><span>Cycles</span><input class="input num" type="number" min="1" max="20" bind:value={axis.stimulus.cycles} placeholder="auto" /></label>
              </div>
              <p class="small muted">Leave a box empty and the app picks a value.</p>
            </details>
            <details class="set">
              <summary><span>Following error trip</span><span class="val num">{fmtv(axis.ferr_trip)} {u}</span></summary>
              <label class="field"><span>Stop when the error exceeds</span>
                <div class="with-unit" style="max-width: 190px"><input class="input num" type="number" step="any" min="0" bind:value={axis.ferr_trip} /><span class="unit">{u}</span></div>
              </label>
              <p class="small muted">Checked by this PC every cycle, on top of the drive's own (0x6065).</p>
            </details>
            <details class="set">
              <summary><span>Motor datasheet</span><span class="val num">{axis.motor_rated_torque_nm && axis.motor_rotor_inertia_kgm2 ? `${fmtv(axis.motor_rated_torque_nm)} N·m, ${axis.motor_rotor_inertia_kgm2} kg·m²` : 'not given'}</span></summary>
              <div class="g3">
                <label class="field"><span>Rated torque</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.motor_rated_torque_nm} placeholder="e.g. 2.39" /><span class="unit">N·m</span></div></label>
                <label class="field"><span>Rotor inertia</span><div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={axis.motor_rotor_inertia_kgm2} placeholder="e.g. 0.000157" /><span class="unit">kg·m²</span></div></label>
              </div>
              <div class="row" style="gap: 14px">
                <button class="link" onclick={() => { axis.motor_rated_torque_nm = 1.27; axis.motor_rotor_inertia_kgm2 = 0.000059; }}>StepperOnline A6 400 W (A6M60-400H2A1)</button>
                <button class="link" onclick={() => { axis.motor_rated_torque_nm = 1.27; axis.motor_rotor_inertia_kgm2 = 0.00006; }}>same, with brake (H2B1)</button>
              </div>
              <p class="small muted">From the motor's datasheet. Only the inertia engine uses them.</p>
            </details>
            <details class="set" open={!!follower}>
              <summary><span>Second drive (gantry)</span><span class="val">{follower ? `drive ${follower.slave}, ${follower.direction < 0 ? 'other way' : 'same way'}` : 'none'}</span></summary>
              <label class="field"><span>Second drive on this axis</span>
                <select class="input num" style="width: 190px" value={follower ? String(follower.slave) : ''} aria-label="Second drive"
                  onchange={(e) => setFollower((e.currentTarget as HTMLSelectElement).value)}>
                  <option value="">None</option>
                  {#each [...new Set([...(follower ? [follower.slave] : []), ...followerChoices])] as s}<option value={String(s)}>Drive {s}</option>{/each}
                </select>
              </label>
              {#if follower}
                <div class="field"><span>Drive {follower.slave} turns</span>
                  <div class="seg">
                    <button aria-pressed={follower.direction === 1} onclick={() => (follower.direction = 1)}>Same way as drive {axis.slave}</button>
                    <button aria-pressed={follower.direction === -1} onclick={() => (follower.direction = -1)}>The other way</button>
                  </div>
                </div>
                <label class="field"><span>Stop when the two sides are apart by</span>
                  <div class="with-unit" style="max-width: 190px"><input class="input num" type="number" step="any" min="0" bind:value={axis.racking_limit} /><span class="unit">{u}</span></div>
                </label>
                {#if follower.limit_inputs.length}
                  <p class="small muted">{follower.limit_inputs.length} limit switch{follower.limit_inputs.length > 1 ? 'es' : ''} on drive {follower.slave}, from the import. They stop the whole axis.</p>
                {/if}
                <p class="small muted">Both drives move as one. They are armed, jogged, tuned and stopped together, and always get the same gains. Squaring is left to LinuxCNC's homing.</p>
                <p class="note warn">Check the direction with a tiny jog before anything fast. The wrong one twists the beam.</p>
              {:else}
                <p class="small muted">For a gantry with a motor at each end of the beam.</p>
              {/if}
            </details>
            <details class="set">
              <summary><span>Direction</span><span class="val">{axis.direction === -1 ? 'Reversed' : 'Normal'}</span></summary>
              <div class="seg">
                <button aria-pressed={axis.direction === 1} onclick={() => (axis.direction = 1)}>Normal</button>
                <button aria-pressed={axis.direction === -1} onclick={() => (axis.direction = -1)}>Reversed</button>
              </div>
              <p class="small muted">Reverse it if positive jogs move the axis the wrong way.</p>
            </details>
            <details class="set">
              <summary><span>Bus cycle <em>all axes</em></span><span class="val num">{draft.cycle_us} &micro;s</span></summary>
              <label class="field"><span>Bus cycle</span>
                <select class="input num" bind:value={draft.cycle_us} style="width: 130px">
                  {#each [500, 1000, 2000, 4000] as c}<option value={c}>{c} &micro;s</option>{/each}
                </select>
              </label>
              <p class="small muted">1000 &micro;s suits most PCs. Changing it reconnects the bus.</p>
            </details>
          </section>
        </div>
      {/if}
    </div>
  {/if}
</div>

<Dialog bind:open={importOpen} title="Start from a LinuxCNC config">
  <p>Reads axes, scale, travel and limits from a LinuxCNC INI file. The file is not changed.</p>
  {#if candidates.length}
    <div class="cands" role="listbox" aria-label="Configs found on this PC">
      {#each candidates as c}
        <button role="option" aria-selected={iniPath === c.path} onclick={() => (iniPath = c.path)}>
          <strong>{c.name}</strong>{#if c.machine}<span>{c.machine}</span>{/if}<span class="num path">{c.path}</span>
        </button>
      {/each}
    </div>
  {/if}
  <label class="field"><span>{candidates.length ? 'Or the path to another INI file' : 'Path to the INI file'}</span>
    <input class="input num" style="text-align:left" bind:value={iniPath} placeholder="/home/you/linuxcnc/configs/mill/mill.ini" spellcheck="false"
      onkeydown={(e) => { if (e.key === 'Enter' && iniPath.trim()) importIni(); }} />
  </label>
  {#if sd.dirty}<p class="note warn">The unsaved changes on this screen will be replaced.</p>{/if}
  {#if importError}<p class="note error">{importError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (importOpen = false)}>Back</button>
    <button class="btn primary" onclick={importIni} disabled={importing || !iniPath.trim()}>{importing ? 'Reading…' : 'Import'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={reconnectOpen} title={plan.reconnect ? 'Saving this needs a reconnect' : 'Saving this disarms the axes'}>
  {#if plan.reconnect}
    <p>You changed {plan.changed.length === 1 ? plan.changed[0] : plan.changed.slice(0, -1).join(', ') + ' and ' + plan.changed[plan.changed.length - 1]}.
      {plan.changed.length === 1 ? 'That is' : 'Those are'} fixed when the bus is opened, so the bus has to be closed and opened again.</p>
  {:else}
    <p>The setup cannot change under an armed axis.</p>
  {/if}
  <ol class="plan">
    {#if plan.armed.length}<li><strong>{plan.armed.join(', ')}</strong> {plan.armed.length === 1 ? 'is' : 'are'} disarmed. {plan.armed.length === 1 ? 'Its origin is' : 'Their origins are'} lost: where each axis sits when you arm it again becomes its new zero.</li>{/if}
    {#if plan.reconnect}<li>The bus on <span class="num">{plan.from}</span> is disconnected. The drives drop out of OP for a moment.</li>{/if}
    <li>The setup is saved.</li>
    {#if plan.reconnect}<li>The bus is connected again{#if plan.to && plan.to !== plan.from}, on <span class="num">{plan.to}</span>{/if}. Nothing is armed and nothing moves.</li>{/if}
  </ol>
  {#if reconnectError}
    <p class="note error">{reconnectError}{#if !live.connected} You can connect by hand on the <a href="#/connect">Connect</a> screen.{/if}</p>
  {/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (reconnectOpen = false)} disabled={!!reconnecting}>Back</button>
    <button class="btn primary" onclick={saveAround} disabled={!!reconnecting}>
      {reconnecting ? reconnecting + '…' : plan.reconnect ? (plan.armed.length ? 'Disarm, save and reconnect' : 'Save and reconnect') : 'Disarm and save'}
    </button>
  {/snippet}
</Dialog>

<style>
  .field.inline { display: flex; align-items: center; gap: 8px; }
  .gap { margin-bottom: 10px; }
  .saved { font-size: 15px; color: var(--green); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .saved.warn { color: var(--amber); }
  .saved.src { color: var(--ink-3); font-weight: 400; }
  .plan { margin: 0; padding-left: 22px; display: grid; gap: 5px; }
  .plan li::marker { font-family: var(--num); font-size: 13px; color: var(--ink-3); }

  .body { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 22px; align-items: start; }
  .axes { display: grid; gap: 8px; }
  .tabs { display: grid; border-top: 2px solid var(--ink); }
  .tabs button {
    display: grid; grid-template-columns: 30px 1fr auto; align-items: center; gap: 6px; text-align: left;
    padding: 7px 8px; border: 0; border-bottom: 1px solid var(--rule); background: transparent; cursor: pointer;
  }
  .tabs button:hover { background: var(--panel-raised); }
  .tabs button[aria-selected='true'] { background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .tabs .nm { font-size: 24px; font-weight: 600; line-height: 1; }
  .tabs .sub { font-size: 13.5px; color: var(--ink-2); }
  .with-side { display: flex; align-items: baseline; gap: 10px; }
  .with-side .side { margin-left: auto; font-size: 14px; font-weight: 400; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .page-head h1, .field.inline > span { white-space: nowrap; }
  .page-head { align-items: center; }
  .tabs .tag { height: 20px; padding: 0 6px; }

  .form { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 24px; align-items: start; }
  .form .span { grid-column: 1 / -1; margin-bottom: 12px; }
  .form .section { display: grid; gap: 9px; align-content: start; }
  .form .section > h2 { margin: 0; }
  .sub-h { margin-top: 8px !important; padding-top: 9px; border-top: 1px solid var(--rule); }
  .lead { margin-top: -4px; }
  .g2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .g3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; align-items: end; }
  .g3 .wide { grid-column: span 2; }
  .seg { width: 100%; }
  .seg button { flex: 1; padding: 0 6px; }
  .calc { background: var(--panel-raised); border: 1px solid var(--rule); border-radius: var(--r); padding: 6px 10px; }
  .calc[open] { padding-bottom: 10px; }
  .calc > summary { cursor: pointer; color: var(--blue); font-size: 15px; }
  .calc[open] > summary { margin-bottom: 8px; }
  .calc .row { margin-top: 8px; }
  .page-head a.btn { text-decoration: none; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .import {
    display: flex; align-items: center; gap: 10px; padding: 12px 16px; margin-bottom: 14px;
    background: var(--well); border: 1px solid var(--ink-2); border-left: 6px solid var(--blue); border-radius: var(--r);
  }
  .import .txt { flex: 1; min-width: 0; display: grid; gap: 1px; }
  .import .txt strong { font-size: 18px; font-weight: 600; }
  .import .txt span { color: var(--ink-2); font-size: 15.5px; }
  .which { margin-top: 6px; line-height: 1.3; }
  .tabs button.turning { box-shadow: inset 4px 0 0 var(--green); background: var(--green-wash); }
  .tabs .sub em { font-style: normal; font-weight: 700; color: var(--green); }
  .more { gap: 0 !important; }
  .more > h2 { margin-bottom: 6px !important; }
  .set { border-top: 1px solid var(--rule); }
  .set:last-child { border-bottom: 1px solid var(--rule); }
  .set > summary {
    list-style: none; cursor: pointer; display: flex; align-items: baseline; gap: 10px; padding: 9px 22px 9px 2px; position: relative;
    font-weight: 500;
  }
  .set > summary::-webkit-details-marker { display: none; }
  .set > summary::after {
    content: ''; position: absolute; right: 5px; top: 50%; width: 7px; height: 7px; margin-top: -6px;
    border-right: 2px solid var(--ink-3); border-bottom: 2px solid var(--ink-3); transform: rotate(45deg);
  }
  .set[open] > summary::after { transform: rotate(-135deg); margin-top: -2px; }
  .set > summary:hover { background: var(--panel-raised); }
  .set > summary em { font-style: normal; font-weight: 400; color: var(--ink-3); font-size: 14px; }
  .set .val { margin-left: auto; color: var(--ink-2); font-size: 13.5px; font-weight: 400; text-align: right; }
  .set .val:not(.num) { font-size: 15px; }
  .set[open] { padding-bottom: 12px; display: grid; gap: 8px; background: var(--panel-raised); padding-left: 8px; padding-right: 8px; }
  .set[open] > summary { padding-left: 0; }
  .limfoot { grid-column: 1 / -1; display: flex; align-items: center; gap: 7px; }
  .limfoot .btn { margin-left: auto; }
  .cands { display: grid; gap: 4px; max-height: 190px; overflow: auto; }
  .cands button {
    display: grid; grid-template-columns: auto 1fr; gap: 0 10px; text-align: left; padding: 7px 10px; cursor: pointer;
    border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised); font: inherit;
  }
  .cands button[aria-selected='true'] { border-color: var(--ink); background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .cands button span { color: var(--ink-2); }
  .cands .path { grid-column: 1 / -1; font-size: 12px; color: var(--ink-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .calc .field > span { font-size: 13px; }
  .calc .res { font-size: 16px; }

  .di { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; }
  .dibit { display: grid; justify-items: center; gap: 3px; padding: 7px 2px 5px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised); font-size: 12.5px; min-height: 62px; align-content: start; }
  .dibit.mapped { border-color: var(--ink-2); background: var(--well); }
  .dibit .lamp { width: 16px; height: 16px; }
  .dibit .use { font-family: var(--sans); font-size: 12.5px; color: var(--ink-2); line-height: 1; }
  .di.dead .lamp { opacity: 0.45; }
  .lim { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 8px; align-items: end; padding: 8px 0 2px; border-top: 1px solid var(--rule); }
  .lim .lbl { grid-column: 1 / -1; }

  @media (max-width: 1500px) {
    .body { grid-template-columns: 128px minmax(0, 1fr); gap: 16px; }
    .page-head { gap: 10px; }
    .page-head .field.inline .input:not(select) { width: 170px !important; }
    .form { gap: 0 16px; }
    .g3 { gap: 6px; }
    .with-unit { gap: 4px; }
    .with-unit .unit { min-width: 0; font-size: 12.5px; }
  }
  .link { border: 0; background: none; padding: 0; color: var(--blue); cursor: pointer; font: inherit; font-size: 15px; text-decoration: underline; text-underline-offset: 3px; }
</style>
