<script lang="ts">
  import { onMount } from 'svelte';
  import { api, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { AXIS_NAMES, blankAxis, progress, scanCache, setupDraft as sd } from '../lib/draft.svelte';
  import { diLabel, hex, revision, trim, unitLabel } from '../lib/fmt';
  import Dialog from '../components/Dialog.svelte';
  import GantryDiagram from '../components/GantryDiagram.svelte';
  import Connect from './Connect.svelte';
  import { openSim } from '../lib/sim';
  import type { AxisSetup, BusHandover, IniCandidate, LimitInput, MachineSetup } from '../lib/types';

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
  let handover = $state<BusHandover | null>(null);
  onMount(() => {
    load();
    api.linuxcncConfigs().then((c) => (candidates = c)).catch(() => {});
    api.busHandover().then((h) => (handover = h)).catch(() => { /* an older server: no handover */ });
  });
  // Connecting writes the axes it found into the setup: read it again, unless there are edits.
  let wasConnected = live.connected;
  $effect(() => {
    const c = live.connected;
    if (c && !wasConnected && !sd.dirty) load(true);
    wasConnected = c;
  });

  // One axis open at a time for its full settings. Everything else is a row.
  let expanded = $state(-1);
  function toggle(i: number) { sd.selected = i; expanded = expanded === i ? -1 : i; }

  // Disconnect, and hand the port back to LinuxCNC's master on a shared PC.
  let busWorking = $state('');
  let busError = $state('');
  const canGive = $derived(!!handover?.supported && !!handover?.relevant && !!handover?.installed && !live.status?.sim);
  async function disconnect() {
    busWorking = 'off'; busError = '';
    try { await api.disconnect(); } catch (e) { busError = msg(e); } finally { busWorking = ''; }
  }
  async function giveBus() {
    busWorking = 'give'; busError = '';
    try { handover = (await api.busGive()).handover; scanCache.slaves = null; } catch (e) { busError = msg(e); } finally { busWorking = ''; }
  }

  // Devices on the bus that no axis uses: an unknown drive, a coupler, a spare drive.
  const extras = $derived.by(() => {
    const used = new Set<number>();
    for (const a of draft?.axes ?? []) { used.add(a.slave); for (const f of a.followers ?? []) used.add(f.slave); }
    return (scanCache.slaves ?? []).filter((s) => !used.has(s.position));
  });
  const ids = $derived((scanCache.slaves ?? []).filter((s) => s.vendor_id !== undefined));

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
      for (const [what, v] of nums) if (typeof v !== 'number' || !Number.isFinite(v)) return `${a.name || 'Axis'}: ${what} number missing.`;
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
    if (old.interface !== draft.interface) out.push('interface');
    if (old.cycle_us !== draft.cycle_us) out.push(`bus cycle ${old.cycle_us} → ${draft.cycle_us} µs`);
    const sig = (a: AxisSetup) => `${a.name}\u0000${a.slave}`;
    if (old.axes.map(sig).join('|') !== draft.axes.map(sig).join('|')) out.push('drive assignment');
    const gang = (s: MachineSetup) => JSON.stringify(s.axes.map((a) => [(a.followers ?? []).map((f) => [f.slave, f.direction, f.limit_inputs.length]), a.followers?.length ? a.racking_limit : null]));
    if (gang(old) !== gang(draft)) out.push('second drive');
    const lim = (s: MachineSetup) => JSON.stringify(s.axes.map((a) => a.limit_inputs.map((l) => [l.bit, l.active_high, l.side, l.label, l.source_slave ?? a.slave])));
    if (lim(old) !== lim(draft)) out.push('limit inputs');
    return out;
  });
  const armedNames = $derived.by(() => { live.status; return live.axes.filter((a) => a.armed).map((a) => a.name); });
  const needsReconnect = $derived(live.connected && structural.length > 0);
  const needsDisarm = $derived(live.connected && armedNames.length > 0);

  function finishSave(out: { setup: MachineSetup; warnings: string[] }, note: string) {
    sd.load(out.setup);
    sd.warnings = out.warnings;
    sd.error = '';
    progress.markSetupSaved(live.status?.interface);
    sd.savedNote = note + (out.warnings.length ? ` ${out.warnings.length} ${out.warnings.length === 1 ? 'warning' : 'warnings'}.` : '');
    live.loadSetup();
  }

  // "Save and open Tune": go on to Tune once the save is through. Warnings do
  // not hold the user here (issue #21); they stay under their row for later.
  let thenTune = false;
  function onward() {
    const go = thenTune && live.connected;
    thenTune = false;
    if (go) location.hash = '#/tune';
  }

  async function save(e?: Event, next = false) {
    if (!draft) return;
    thenTune = next;
    sd.savedNote = '';
    const problem = localProblems();
    if (problem) { sd.error = problem; return; }
    if (live.tuning) { sd.error = 'Tune run in progress. The setup is locked until it ends.'; return; }
    if (needsReconnect || needsDisarm) {
      plan = { reconnect: needsReconnect, changed: structural, armed: armedNames, from: live.status?.interface ?? '', to: draft.interface };
      reconnectError = ''; reconnecting = ''; reconnectOpen = true;
      return;
    }
    saving = true;
    try {
      finishSave(await api.putSetup(body()), live.connected ? 'Saved. Active from the next arm.' : 'Saved.');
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
        step = reconnecting = 'Reconnecting';
        await api.connect();
        sd.savedNote = sd.savedNote.replace('Saved.', 'Saved, bus reconnected.');
      } else {
        finishSave(out, 'Saved.');
      }
      reconnectOpen = false;
      onward();
    } catch (e) {
      const where = step === 'Reconnecting'
        ? 'Setup saved, bus NOT reconnected'
        : step === 'Saving' && again ? 'Bus disconnected, setup NOT saved'
        : `${step} failed`;
      reconnectError = `${where}: ${msg(e)}`;
    } finally { reconnecting = ''; }
  }

  async function discard() {
    sd.warnings = []; sd.savedNote = ''; sd.importNotes = [];
    await load(true);
  }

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
      sd.importNotes = live.log.slice(i + 1).filter((l) => l.level !== 'info').map((l) => l.message.replace(/^import\s*:?\s*/i, ''));
      importOpen = false;
    } catch (e) { importError = msg(e); } finally { importing = false; }
  }

  function addAxis() {
    if (!draft) return;
    expanded = draft.axes.length;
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
    expanded = -1;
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
  // START gantry join: two drives on one beam become one axis. Offered when a
  // push on the beam turns both motors (status moved_together), or by hand.
  const inGang = (slave: number) => !!draft?.axes.some((a) => a.slave === slave ? !!a.followers?.length : (a.followers ?? []).some((f) => f.slave === slave));
  const axisOn = (slave: number) => draft?.axes.find((a) => a.slave === slave);
  const posOf = (slave: number) => live.axes.find((a) => a.slave === slave)?.pos ?? null;
  let dismissed = $state<string[]>([]);
  const offer = $derived.by(() => {
    if (!draft) return undefined;
    return (live.status?.moved_together ?? []).find((p) => {
      const [x, y] = p.slaves;
      return !dismissed.includes(`${x}-${y}`) && !inGang(x) && !inGang(y) && (axisOn(x) || axisOn(y));
    });
  });
  // Drives free to pair: any drive on the bus that is not already in a gang.
  const pairable = $derived(slaveChoices.filter((s) => !inGang(s)));
  let joinOpen = $state(false);
  let join = $state({ lead: 0, second: 1, direction: 1, racking: 0.2, measured: false });
  function openJoin(p?: { slaves: [number, number]; direction: number }) {
    const [x, y] = p ? p.slaves : [pairable[0] ?? 0, pairable[1] ?? 1];
    // The first drive is the one that already carries an axis, else the lower.
    const lead = !axisOn(x) && axisOn(y) ? y : x;
    join = { lead, second: lead === x ? y : x, direction: p ? p.direction : 1, racking: 0.2, measured: !!p };
    joinOpen = true;
  }
  const joinTurning = $derived(turning(join.lead) || turning(join.second));
  const joinProblem = $derived(
    join.lead === join.second ? 'Two different drives.'
    : !(join.racking > 0) ? 'Racking limit above 0.'
    : '');
  function joinGang() {
    if (!draft || joinProblem) return;
    const { lead, second, direction, racking } = join;
    let i = draft.axes.findIndex((a) => a.slave === lead);
    if (i < 0) {
      const used = new Set(draft.axes.map((a) => a.name));
      draft.axes.push(blankAxis(AXIS_NAMES.find((n) => !used.has(n)) ?? `J${draft.axes.length}`, lead));
      i = draft.axes.length - 1;
    }
    const j = draft.axes.findIndex((a) => a.slave === second);
    // The second drive's own limit switches stay with it, in its own count direction.
    const own = j >= 0 ? draft.axes[j].limit_inputs.filter((l) => l.source_slave == null || l.source_slave === second).map((l) => ({ ...l, source_slave: null })) : [];
    const ax = draft.axes[i];
    ax.followers = [{ slave: second, direction, limit_inputs: own }];
    ax.racking_limit = racking;
    if (j >= 0) draft.axes.splice(j, 1);
    sd.selected = draft.axes.indexOf(ax);
    expanded = -1;
    dismissed = [...dismissed, `${Math.min(lead, second)}-${Math.max(lead, second)}`];
    joinOpen = false;
  }
  function splitGang(i: number) {
    const ax = draft?.axes[i];
    const f = ax?.followers?.[0];
    if (!draft || !ax || !f) return;
    const used = new Set(draft.axes.map((a) => a.name));
    const nb: AxisSetup = blankAxis(AXIS_NAMES.find((n) => !used.has(n)) ?? `J${draft.axes.length}`, f.slave);
    nb.unit = ax.unit; nb.counts_per_unit = ax.counts_per_unit; nb.vertical = ax.vertical; nb.brake = ax.brake;
    nb.limit_inputs = f.limit_inputs.map((l) => ({ ...l }));
    ax.followers = [];
    draft.axes.splice(i + 1, 0, nb);
    sd.selected = i;
    expanded = -1;
  }
  // Simulator only: turn a motor by hand.
  let pushSlave = $state(0);
  let pushError = $state('');
  async function push(d: number) {
    pushError = '';
    try { await api.simPush(pushSlave, d); } catch (e) { pushError = msg(e); }
  }
  // END gantry join
  // START simulator choice (issue #22): one way into the simulator; the
  // gantry machine (two motors on one beam) is picked here, inside it.
  const isSim = $derived(!!live.status?.sim && !live.status?.replay);
  const onGantry = $derived(!!live.status?.interface?.startsWith('sim://gantry'));
  let simIfaces = $state<{ std: string; gantry: string }>({ std: '', gantry: '' });
  $effect(() => {
    if (!isSim) return;
    api.interfaces().then((l) => {
      simIfaces = {
        std: l.find((i) => i.is_sim && !i.name.startsWith('sim://gantry'))?.name ?? '',
        gantry: l.find((i) => i.is_sim && i.name.startsWith('sim://gantry'))?.name ?? '',
      };
    }).catch(() => {});
  });
  let simSwitching = $state('');
  async function switchSim(gantry: boolean) {
    const to = gantry ? simIfaces.gantry : simIfaces.std;
    if (!to || gantry === onGantry) return;
    busError = '';
    try {
      simSwitching = 'Closing simulator';
      await api.disconnect();
      simSwitching = gantry ? 'Opening gantry simulator' : 'Opening standard simulator';
      await openSim(to);
      sd.warnings = []; sd.savedNote = ''; sd.importNotes = [];
      await load(true); // that simulator's own saved setup, not this one's edits
    } catch (e) { busError = msg(e); } finally { simSwitching = ''; }
  }
  // END simulator choice
  const fixedGains = $derived(liveAxis?.tunable === false || scanCache.slaves?.find((s) => s.position === axis?.slave)?.tunable === false);
</script>

{#if !live.connected}
  <!-- Not connected: the scan is the only thing to do. -->
  <Connect />
{:else}
<div class="page machine">
  <div class="page-head">
    <h1>Machine</h1>
    {#if isSim && simIfaces.gantry}
      <span class="seg simpick" role="group" aria-label="Simulated machine">
        <button aria-pressed={!onGantry} onclick={() => switchSim(false)} disabled={!!simSwitching || live.tuning} title={sd.dirty ? 'Unsaved changes are dropped' : 'One motor per axis'}>Standard</button>
        <button aria-pressed={onGantry} onclick={() => switchSim(true)} disabled={!!simSwitching || live.tuning} title="Drives 0 and 1 drive the two ends of one beam">Gantry</button>
      </span>
      {#if simSwitching}<span class="small muted">{simSwitching}</span>{/if}
    {:else}
      <span class="bus-line" class:num={!live.status?.sim}>{#if isSim}Simulator{:else}{live.status?.interface}{#if live.status?.replay}, replay{/if}{/if}</span>
    {/if}
    <span class="spacer"></span>
    {#if sd.dirty}
      <span class="tag warn">{needsReconnect ? 'Unsaved, reconnect required' : 'Unsaved'}</span>
    {:else if sd.savedNote}
      <span class="saved" class:warn={sd.warnings.length > 0} role="status" title={sd.savedNote.includes('next arm') ? 'Travel, limit inputs and following error trip are sent to the drive on arming' : undefined}>{sd.savedNote}</span>
    {:else if draft?.source && draft.source !== 'manual'}
      <span class="saved src" title={draft.source}>Imported from {draft.source.split(/[\\/]/).pop()}</span>
    {/if}
    <button class="btn quiet" onclick={() => { importError = ''; importOpen = true; }}>Import LinuxCNC INI</button>
    {#if sd.dirty}<button class="btn" onclick={discard} disabled={saving}>Discard</button>{/if}
    {#if !sd.dirty && progress.setupSaved(live.status?.interface)}
      <a class="btn primary big" href="#/tune">Next: Tune</a>
    {:else}
      <button class="btn primary big" onclick={(e) => save(e, true)} disabled={!draft || saving}>{saving ? 'Saving…' : 'Save and open Tune'}</button>
    {/if}
  </div>

  {#if sd.error}<p class="note error gap">{sd.error}</p>{/if}
  {#if busError}<p class="note error gap">{busError}</p>{/if}
  {#if generalWarnings.length}
    <div class="note warn gap"><ul>{#each generalWarnings as w}<li>{w}</li>{/each}</ul></div>
  {/if}
  {#if sd.importNotes.length}
    <div class="note warn gap"><div><strong>Import: not verified</strong><ul>{#each sd.importNotes as n}<li>{n}</li>{/each}</ul></div></div>
  {/if}

  {#if loading && !draft}
    <p class="empty">Reading setup</p>
  {:else if draft}
    {#if offer}
      <div class="gang-offer" role="status">
        <span class="gl" aria-hidden="true"><i></i><b></b><i></i></span>
        <div class="gt">
          <strong>Drives {offer.slaves[0]} and {offer.slaves[1]} turned together</strong>
          <span>{offer.direction < 0 ? 'Mirrored' : 'Same direction'}. One beam, two motors: a gantry axis.</span>
        </div>
        <button class="btn quiet" onclick={() => (dismissed = [...dismissed, `${offer.slaves[0]}-${offer.slaves[1]}`])}>Dismiss</button>
        <button class="btn primary" onclick={() => openJoin(offer)}>Join as one axis</button>
      </div>
    {/if}
    <div class="table" role="table" aria-label="Axes">
      <div class="tr th" role="row">
        <span role="columnheader">Drive</span>
        <span role="columnheader">Axis</span>
        <span role="columnheader">Type</span>
        <span role="columnheader">Scale</span>
        <span role="columnheader" title="Gravity-loaded: test moves start upward, holding torque excluded from the noise value">Vertical</span>
        <span role="columnheader"><span class="sr">Settings</span></span>
      </div>
      {#each draft.axes as a, i}
        {@const ua = unitLabel(a.unit)}
        {@const w = warningsFor(a.name)}
        <div class="tr" role="row" class:turning={turning(a.slave)} class:open={expanded === i}>
          <span class="drv" role="cell">
            <select class="input num" bind:value={a.slave} aria-label="Drive of axis {a.name} (bus position)">
              {#each slaveChoices as s}<option value={s}>{s}</option>{/each}
            </select>
            {#if a.followers?.length}<span class="pairchip num" title="Gantry: drive {a.followers[0].slave} {a.followers[0].direction < 0 ? 'mirrored' : 'same direction'}, moves with drive {a.slave}"><span class="lk" aria-hidden="true"></span>{a.followers[0].slave}</span>{/if}
            {#if turning(a.slave)}<em>moving</em>{/if}
          </span>
          <span role="cell"><input class="input nm" bind:value={a.name} maxlength="8" aria-label="Axis name" /></span>
          <span role="cell">
            <span class="seg">
              <button aria-pressed={a.unit === 'mm'} onclick={() => (a.unit = 'mm')}>Linear</button>
              <button aria-pressed={a.unit === 'deg'} onclick={() => (a.unit = 'deg')}>Rotary</button>
            </span>
          </span>
          <span role="cell" class="with-unit scale"><input class="input num" type="number" step="any" min="0" bind:value={a.counts_per_unit} aria-label="Encoder counts per {a.unit === 'mm' ? 'mm' : 'degree'}" /><span class="unit">counts/{ua}</span></span>
          <span role="cell" class="vert">
            <input type="checkbox" bind:checked={a.vertical} aria-label="Vertical axis {a.name}" />
            <!-- issue #26: a vertical axis with a brake is switched off by STOP -->
            {#if a.vertical}<label class="brake" title="Holding brake: STOP switches {a.name} off and the brake holds it. Unticked: STOP leaves {a.name} powered and holding."><input type="checkbox" bind:checked={a.brake} aria-label="Axis {a.name} has a brake: STOP switches it off" /> brake, off on STOP</label>{/if}
          </span>
          <span role="cell" class="end">
            {#if a.followers?.length}<button class="btn sm" onclick={() => splitGang(i)} title="Drive {a.slave} and drive {a.followers[0].slave} become two separate axes">Split</button>{/if}
            <button class="btn sm more-btn" aria-expanded={expanded === i} onclick={() => toggle(i)}>
              More{#if w.length}<span class="tag warn">{w.length}</span>{/if}
            </button>
          </span>
        </div>
        {#if w.length}
          <div class="row-note note warn"><ul>{#each w as m}<li>{m}</li>{/each}</ul></div>
        {/if}
        {#if expanded === i && axis}
          <div class="detail" role="region" aria-label="Axis {axis.name} settings">
            <section class="section">
              <h2 class="with-side">Scale{#if driveName(axis.slave)}<span class="side">{driveName(axis.slave)}</span>{/if}</h2>
              <div class="g3">
                <label class="field"><span>Counts/rev</span><input class="input num" type="number" min="1" bind:value={encCounts} /></label>
                {#if axis.unit === 'mm'}
                  <label class="field"><span>Lead <span class="unit">mm/rev</span></span><input class="input num" type="number" step="any" min="0" bind:value={lead} /></label>
                  <label class="field"><span>Gear ratio</span><input class="input num" type="number" step="any" min="0" bind:value={ratio} /></label>
                {:else}
                  <label class="field wide"><span>Motor revs per table rev</span><input class="input num" type="number" step="any" min="0" bind:value={ratio} /></label>
                {/if}
              </div>
              <div class="row">
                <span class="num res">{Number.isFinite(computed) ? trim(computed, 4) : '--'}<span class="unit">counts/{u}</span></span>
                <span class="grow"></span>
                <button class="btn sm" disabled={!Number.isFinite(computed)} onclick={() => (axis.counts_per_unit = Number(computed.toFixed(6)))}>Apply scale</button>
              </div>
              <h2 class="sub-h">Tuning window</h2>
              <p class="small muted lead">Room for the run each way from the zero set on Tune. Jogging is not limited by it.</p>
              <div class="g3">
                <label class="field"><span>Minus side <span class="unit">{u}</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.travel_neg} /></label>
                <label class="field"><span>Plus side <span class="unit">{u}</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.travel_pos} /></label>
              </div>
              {#if fixedGains}<p class="small muted">No gain map: jog and monitor only.</p>{/if}
            </section>

            <section class="section">
              <h2>Limit switches</h2>
              <p class="small muted lead">Drive inputs, live. Press a switch by hand to identify its input.</p>
              <div class="di" aria-label="Drive digital inputs, live">
                {#each Array(diCount) as _, bit}
                  {@const m = axis.limit_inputs.find((l) => l.bit === bit && sourceOf(l) === axis.slave)}
                  <div class="dibit" class:mapped={!!m}>
                    <span class="lamp" class:on={liveAxis?.di[bit]} class:red={!!m}></span>
                    <span class="num">{diLabel(diNames, bit)}</span>
                    <span class="use">{m ? (m.side === 'both' ? 'both ends' : m.side === 'neg' ? 'negative' : 'positive') : ''}</span>
                  </div>
                {/each}
              </div>
              {#each axis.limit_inputs as li, j}
                <div class="lim">
                  <label class="field"><span>Input</span>
                    <select class="input num" bind:value={li.bit}>{#each Array(diCount) as _, b}<option value={b}>{diLabel(diNames, b)}</option>{/each}</select>
                  </label>
                  <label class="field"><span>Wired to</span>
                    <select class="input" value={li.source_slave ?? axis.slave} aria-label="Drive this switch is wired to"
                      onchange={(e) => { const v = Number((e.currentTarget as HTMLSelectElement).value); li.source_slave = v === axis.slave ? null : v; }}>
                      {#each slaveChoices as s}<option value={s}>{s === axis.slave ? 'This drive' : `Drive ${s}` + (draft.axes.find((x) => x.slave === s) ? ` (${draft.axes.find((x) => x.slave === s)?.name})` : '')}</option>{/each}
                    </select>
                  </label>
                  <label class="field"><span>Stops</span>
                    <select class="input" bind:value={li.side}>
                      <option value="neg">Negative end</option><option value="pos">Positive end</option><option value="both">Both ends</option>
                    </select>
                  </label>
                  <label class="field"><span>Active when</span>
                    <select class="input" bind:value={li.active_high}><option value={true}>Input on</option><option value={false}>Input off</option></select>
                  </label>
                  <label class="field lbl"><span>Label</span><input class="input" bind:value={li.label} placeholder="e.g. X end stops" /></label>
                  <div class="limfoot">
                    <span class="lamp red" class:on={inputOn(li) === li.active_high}></span>
                    <span class="small">{inputOn(li) === undefined ? 'not on the bus' : inputOn(li) === li.active_high ? 'active' : 'clear'}</span>
                    <button class="btn sm quiet" onclick={() => axis.limit_inputs.splice(j, 1)} aria-label="Remove this limit input">Remove</button>
                  </div>
                </div>
              {/each}
              {#if !axis.limit_inputs.length}
                <p class="small muted">None. Travel window only.</p>
              {/if}
              <div><button class="btn sm" onclick={addLimit}>Add limit switch</button></div>
            </section>

            <section class="section more">
              <h2>Motion and safety</h2>
              <details class="set">
                <summary><span>Speed and acceleration</span><span class="val num">{fmtv(axis.max_vel)} {u}/s, {fmtv(axis.max_accel)} {u}/s&sup2;</span></summary>
                <div class="g3">
                  <label class="field"><span>Velocity <span class="unit">{u}/s</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.max_vel} /></label>
                  <label class="field"><span>Acceleration <span class="unit">{u}/s&sup2;</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.max_accel} /></label>
                  <label class="field"><span>Jerk <span class="unit">{u}/s&sup3;</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.max_jerk} /></label>
                </div>
                {#if axis.unit === 'mm' && axis.max_vel > 0}
                  <p class="small muted">{trim(axis.max_vel * 0.06, 2)} m/min, {trim(axis.max_accel / 9806.65, 2)} g</p>
                {/if}
              </details>
              <details class="set">
                <summary><span>Test move</span><span class="val num">{axis.stimulus.stroke ? `${fmtv(axis.stimulus.stroke)} ${u} at ${fmtv(axis.stimulus.feed, 0)} ${u}/min` : 'automatic'}</span></summary>
                <div class="g3">
                  <label class="field"><span>Stroke <span class="unit">{u}</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.stimulus.stroke} placeholder="auto" /></label>
                  <label class="field"><span>Feed <span class="unit">{u}/min</span></span><input class="input num" type="number" step="any" min="0" bind:value={axis.stimulus.feed} placeholder="auto" /></label>
                  <label class="field"><span>Cycles</span><input class="input num" type="number" min="1" max="20" bind:value={axis.stimulus.cycles} placeholder="auto" /></label>
                </div>
                <p class="small muted">Empty = automatic.</p>
              </details>
              <details class="set">
                <summary><span>Following error trip</span><span class="val num">{fmtv(axis.ferr_trip)} {u}</span></summary>
                <label class="field"><span>Stop above</span>
                  <div class="with-unit" style="max-width: 190px"><input class="input num" type="number" step="any" min="0" bind:value={axis.ferr_trip} /><span class="unit">{u}</span></div>
                </label>
                <p class="small muted">Checked by the PC every bus cycle, in addition to the drive's own window (0x6065).</p>
              </details>
              <details class="set">
                <summary><span>Direction</span><span class="val">{axis.direction === -1 ? 'Reversed' : 'Normal'}</span></summary>
                <div class="seg">
                  <button aria-pressed={axis.direction === 1} onclick={() => (axis.direction = 1)}>Normal</button>
                  <button aria-pressed={axis.direction === -1} onclick={() => (axis.direction = -1)}>Reversed</button>
                </div>
                <p class="small muted">Reversed: positive jog turns the motor the other way.</p>
              </details>
              <details class="set" open={!!follower}>
                <summary><span>Second drive (gantry)</span><span class="val">{follower ? `drive ${follower.slave}, ${follower.direction < 0 ? 'reversed' : 'same direction'}` : 'none'}</span></summary>
                <label class="field"><span>Second drive</span>
                  <select class="input num" style="width: 190px" value={follower ? String(follower.slave) : ''} aria-label="Second drive"
                    onchange={(e) => setFollower((e.currentTarget as HTMLSelectElement).value)}>
                    <option value="">None</option>
                    {#each [...new Set([...(follower ? [follower.slave] : []), ...followerChoices])] as s}<option value={String(s)}>Drive {s}</option>{/each}
                  </select>
                </label>
                {#if follower}
                  <div class="field"><span>Direction of drive {follower.slave}</span>
                    <div class="seg">
                      <button aria-pressed={follower.direction === 1} onclick={() => (follower.direction = 1)}>Same as drive {axis.slave}</button>
                      <button aria-pressed={follower.direction === -1} onclick={() => (follower.direction = -1)}>Reversed</button>
                    </div>
                  </div>
                  <label class="field"><span>Racking limit</span>
                    <div class="with-unit" style="max-width: 190px"><input class="input num" type="number" step="any" min="0" bind:value={axis.racking_limit} /><span class="unit">{u}</span></div>
                  </label>
                  {#if follower.limit_inputs.length}
                    <p class="small muted">{follower.limit_inputs.length} limit switch{follower.limit_inputs.length > 1 ? 'es' : ''} on drive {follower.slave}, imported. Each stops the whole axis.</p>
                  {/if}
                  <p class="small muted">Both drives are armed, jogged, tuned and stopped together, with the same gains. Squaring is done by LinuxCNC's homing.</p>
                  <div><button class="btn sm quiet" onclick={() => splitGang(sd.selected)}>Split into two axes</button></div>
                  <p class="note warn">Verify the direction with a 0.1 mm jog before faster moves. A wrong direction twists the beam.</p>
                {:else}
                  <p class="small muted">Gantry with one motor at each end of the beam.</p>
                {/if}
              </details>
              <div class="rm"><button class="btn sm quiet" onclick={removeAxis}>Remove axis {axis.name}</button></div>
            </section>
          </div>
        {/if}
      {/each}
      {#each extras as s (s.position)}
        <div class="tr extra" role="row">
          <span class="drv num" role="cell">{s.position}</span>
          <span class="ex" role="cell">{s.name}: {s.profile_id === 'generic-cia402' ? 'unknown servo drive, jog and monitor only' : s.profile_id ? 'no axis' : 'not a servo drive, not used'}</span>
        </div>
      {/each}
    </div>

    <div class="foot">
      <button class="btn sm" onclick={addAxis}>Add axis</button>
      {#if pairable.length >= 2}<button class="btn sm" onclick={() => openJoin()} title="Gantry: one axis, a motor at each end of the beam">Join two drives</button>{/if}
      {#if draft.axes.length > 1}<span class="small muted">Turning a motor by hand lights its row. Pushing a gantry beam lights both and offers to join them.</span>{/if}
      <span class="spacer"></span>
      {#if canGive}
        <button class="btn sm" onclick={giveBus} disabled={!!busWorking || live.tuning || live.axes.some((x) => x.armed)}
          title={live.axes.some((x) => x.armed) ? 'Disarm all axes first' : "Disconnects and starts LinuxCNC's EtherCAT master"}>
          {busWorking === 'give' ? 'Handing back…' : 'Hand drives back to LinuxCNC'}
        </button>
      {/if}
      <button class="btn sm" onclick={disconnect} disabled={!!busWorking || live.tuning} title="Switches every drive off and closes the interface">{isSim ? 'Exit simulator' : 'Disconnect'}</button>
    </div>
    {#if live.status?.sim && !live.status?.replay && !live.status?.demo}
      <div class="simpush">
        <span class="small muted">Simulator, hand push</span>
        <select class="input num" bind:value={pushSlave} aria-label="Drive to push by hand">
          {#each slaveChoices as s}<option value={s}>Drive {s}</option>{/each}
        </select>
        <button class="btn sm quiet" onclick={() => push(-1)}>−1 {u}</button>
        <button class="btn sm quiet" onclick={() => push(1)}>+1 {u}</button>
        {#if live.status?.interface?.startsWith('sim://gantry')}<span class="small muted">Drives 0 and 1 share a beam.</span>{/if}
        {#if pushError}<span class="small err">{pushError}</span>{/if}
      </div>
    {/if}

    <details class="set bus">
      <summary><span>Machine and bus</span><span class="val"><span class="num">{draft.name}, {draft.cycle_us} &micro;s</span></span></summary>
      <div class="g3">
        <label class="field"><span>Machine name</span><input class="input" bind:value={draft.name} /></label>
        <label class="field"><span>Bus cycle <span class="unit">all axes, a change reconnects</span></span>
          <select class="input num" bind:value={draft.cycle_us}>
            {#each [500, 1000, 2000, 4000] as c}<option value={c}>{c} &micro;s</option>{/each}
          </select>
        </label>
      </div>
      {#if ids.length}
        <table class="ids num">
          <thead><tr><th>Drive</th><th>Name</th><th>Vendor</th><th>Product</th><th>Revision</th><th>Serial</th><th>Clock</th></tr></thead>
          <tbody>
            {#each ids as s (s.position)}
              <tr><td>{s.position}</td><td class="sans">{s.name}</td><td>{hex(s.vendor_id)}</td><td>{hex(s.product_code)}</td><td>{revision(s.revision)}</td><td>{s.serial ? hex(s.serial) : 'none'}</td><td>{s.has_dc ? 'DC' : 'no DC'}</td></tr>
            {/each}
          </tbody>
        </table>
      {/if}
    </details>
  {/if}
</div>
{/if}

<Dialog bind:open={importOpen} title="Import LinuxCNC config">
  <p>Reads axes, scale, travel and limits from the INI file. Read only.</p>
  {#if candidates.length}
    <div class="cands" role="listbox" aria-label="Configs found on this PC">
      {#each candidates as c}
        <button role="option" aria-selected={iniPath === c.path} onclick={() => (iniPath = c.path)}>
          <strong>{c.name}</strong>{#if c.machine}<span>{c.machine}</span>{/if}<span class="num path">{c.path}</span>
        </button>
      {/each}
    </div>
  {/if}
  <label class="field"><span>{candidates.length ? 'Other INI file' : 'INI file'}</span>
    <input class="input num" style="text-align:left" bind:value={iniPath} placeholder="/home/user/linuxcnc/configs/mill/mill.ini" spellcheck="false"
      onkeydown={(e) => { if (e.key === 'Enter' && iniPath.trim()) importIni(); }} />
  </label>
  {#if sd.dirty}<p class="note warn">Unsaved changes on this screen are replaced.</p>{/if}
  {#if importError}<p class="note error">{importError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (importOpen = false)}>Back</button>
    <button class="btn primary" onclick={importIni} disabled={importing || !iniPath.trim()}>{importing ? 'Reading…' : 'Import'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={reconnectOpen} title={plan.reconnect ? 'Save and reconnect' : 'Disarm and save'}>
  {#if plan.reconnect}
    <p>Changed: {plan.changed.join(', ')}. Takes effect only when the bus is reopened.</p>
  {:else}
    <p>The setup is locked while an axis is armed.</p>
  {/if}
  <ol class="plan">
    {#if plan.armed.length}<li><strong>{plan.armed.join(', ')}</strong> {plan.armed.length === 1 ? 'is' : 'are'} disarmed. {plan.armed.length === 1 ? 'Its origin is' : 'Their origins are'} lost: the position at the next arm is the new zero.</li>{/if}
    {#if plan.reconnect}<li>The bus on <span class="num">{plan.from}</span> is disconnected. The drives leave OP.</li>{/if}
    <li>The setup is saved.</li>
    {#if plan.reconnect}<li>The bus is reconnected{#if plan.to && plan.to !== plan.from}, on <span class="num">{plan.to}</span>{/if}. No axis armed, no motion.</li>{/if}
  </ol>
  {#if reconnectError}
    <p class="note error">{reconnectError}{#if !live.connected} Reconnect with Scan for drives.{/if}</p>
  {/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (reconnectOpen = false)} disabled={!!reconnecting}>Back</button>
    <button class="btn primary" onclick={saveAround} disabled={!!reconnecting}>
      {reconnecting ? reconnecting + '…' : plan.reconnect ? (plan.armed.length ? 'Disarm, save and reconnect' : 'Save and reconnect') : 'Disarm and save'}
    </button>
  {/snippet}
</Dialog>

<Dialog bind:open={joinOpen} title="Gantry axis">
  <GantryDiagram lead={join.lead} second={join.second} direction={join.direction}
    leadPos={posOf(join.lead)} secondPos={posOf(join.second)} unit={unitLabel(axisOn(join.lead)?.unit)} moving={joinTurning} />
  <div class="jg">
    <label class="field"><span>First drive{#if axisOn(join.lead)}<span class="unit">axis {axisOn(join.lead)?.name}</span>{/if}</span>
      <select class="input num" bind:value={join.lead}>{#each pairable as s}<option value={s}>Drive {s}</option>{/each}</select>
    </label>
    <label class="field"><span>Second drive</span>
      <select class="input num" bind:value={join.second}>{#each pairable.filter((s) => s !== join.lead) as s}<option value={s}>Drive {s}</option>{/each}</select>
    </label>
    <div class="field"><span>Direction of drive {join.second}{#if join.measured}<span class="tag ok sm-tag">measured</span>{/if}</span>
      <div class="seg">
        <button aria-pressed={join.direction === 1} onclick={() => { join.direction = 1; join.measured = false; }}>Same</button>
        <button aria-pressed={join.direction === -1} onclick={() => { join.direction = -1; join.measured = false; }}>Mirrored</button>
      </div>
    </div>
    <label class="field"><span>Racking limit</span>
      <div class="with-unit"><input class="input num" type="number" step="any" min="0" bind:value={join.racking} /><span class="unit">{unitLabel(axisOn(join.lead)?.unit)}</span></div>
    </label>
  </div>
  <p class="small muted">
    {#if join.measured}Direction from the push on the beam.{:else}Push the beam by hand: both readouts move, the same sign for Same, opposite signs for Mirrored.{/if}
    One axis, two drives: armed, jogged, tuned and stopped together with the same gains. The bus stops when the two ends drift apart by more than the racking limit.
  </p>
  {#if axisOn(join.second)}<p class="small muted">Axis {axisOn(join.second)?.name} (drive {join.second}) is removed; its limit switches stay with drive {join.second}.</p>{/if}
  {#if joinProblem}<p class="note warn">{joinProblem}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (joinOpen = false)}>Back</button>
    <button class="btn primary" onclick={joinGang} disabled={!!joinProblem}>Join drives {join.lead} and {join.second}</button>
  {/snippet}
</Dialog>

<style>
  .gap { margin-bottom: 10px; }

  /* Gantry: the offer, the pair chip in a row, the join dialog. */
  .gang-offer {
    display: flex; align-items: center; gap: 14px; margin: 0 0 12px; padding: 10px 12px 10px 14px;
    background: var(--well); border: 1px solid var(--edge); border-left: 4px solid var(--green); border-radius: var(--r);
    animation: offer-in 0.25s ease-out;
  }
  @keyframes offer-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
  .gang-offer .gt { display: grid; gap: 1px; flex: 1; min-width: 0; }
  .gang-offer .gt strong { font-size: 17px; font-weight: 600; }
  .gang-offer .gt span { font-size: 14.5px; color: var(--ink-2); }
  .gl { display: inline-flex; align-items: center; flex: none; }
  .gl i { width: 12px; height: 18px; border: 2px solid var(--green); border-radius: 2px; background: var(--green-wash); }
  .gl b { width: 26px; height: 6px; background: var(--green); }
  .pairchip {
    display: inline-flex; align-items: center; gap: 4px; height: 22px; padding: 0 6px 0 4px; font-size: 13px;
    border: 1px solid var(--edge); border-radius: 11px; background: var(--panel-raised); color: var(--ink-2); white-space: nowrap;
  }
  .pairchip .lk { width: 12px; height: 6px; border: 2px solid var(--blue); border-radius: 4px; position: relative; }
  .jg { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; margin-top: 12px; }
  .jg .with-unit { grid-template-columns: minmax(0, 1fr) 30px; }
  .sm-tag { height: 18px; padding: 0 6px; font-size: 12px; margin-left: 8px; }
  .simpush { display: flex; align-items: center; gap: 8px; margin: -4px 0 14px; padding: 6px 8px; border: 1px dashed var(--rule); border-radius: var(--r); }
  .simpush select { width: 100px; }
  .simpush .err { color: var(--stop-deep); }
  .machine { max-width: 1110px; margin: 0 auto; }
  .tr .with-unit { grid-template-columns: minmax(0, 1fr) 26px; }
  .tr .with-unit.scale { grid-template-columns: minmax(0, 1fr) 72px; }
  .tr .with-unit .unit { min-width: 0; }
  .page-head { align-items: center; }
  .page-head h1 { white-space: nowrap; }
  .page-head a.btn { text-decoration: none; }
  .simpick button { min-height: 28px; font-size: 14px; }
  .bus-line { font-size: 13.5px; color: var(--ink-3); white-space: nowrap; }
  .saved { font-size: 15px; color: var(--green); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .saved.warn { color: var(--amber); }
  .saved.src { color: var(--ink-3); font-weight: 400; }
  .plan { margin: 0; padding-left: 22px; display: grid; gap: 5px; }
  .plan li::marker { font-family: var(--num); font-size: 13px; color: var(--ink-3); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }

  /* The axes: one row each, only what cannot be guessed. */
  .table { display: grid; border-top: 2px solid var(--ink);  }
  .tr {
    display: grid; grid-template-columns: 124px 76px 170px 220px 72px 1fr;
    gap: 12px; align-items: center; padding: 8px 6px; border-bottom: 1px solid var(--rule);
  }
  .tr.th { padding: 6px; font-size: 14px; font-weight: 500; color: var(--ink-2); }
  .tr.th > span:nth-child(7) { text-align: center; }
  .tr.open { background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .tr.turning { background: var(--green-wash); box-shadow: inset 4px 0 0 var(--green); }
  .drv { display: flex; align-items: center; gap: 6px; }
  .drv select { width: 58px; }
  .drv em { font-style: normal; font-weight: 700; font-size: 13px; color: var(--green); }
  .input.nm { font-size: 20px; font-weight: 600; text-align: center; padding: 0 4px; }
  .seg { width: 100%; }
  .seg button { flex: 1; padding: 0 6px; }
  .vert { justify-self: center; position: relative; display: flex; align-items: center; }
  .vert .brake { position: absolute; left: 32px; top: 50%; transform: translateY(-50%); display: flex; align-items: center; gap: 5px; font-size: 13.5px; color: var(--ink-2); white-space: nowrap; cursor: pointer; }
  .vert .brake input { width: 16px; height: 16px; }
  .vert input { width: 20px; height: 20px; margin: 0; accent-color: var(--blue); cursor: pointer; }
  .end { display: flex; justify-content: flex-end; gap: 6px; }
  .more-btn { width: 92px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
  .more-btn .tag { height: 18px; padding: 0 5px; }
  .row-note { margin: 6px 0 6px 6px; }
  .tr.extra { grid-template-columns: 92px 1fr; color: var(--ink-3); }
  .tr.extra .drv { font-size: 15px; padding-left: 10px; }
  .ex { font-size: 15px; }

  .detail {
    display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 24px; align-items: start;
    padding: 12px 14px 16px; background: var(--well); border-bottom: 1px solid var(--rule); box-shadow: inset 4px 0 0 var(--blue);
  }
  .detail .section { display: grid; gap: 9px; align-content: start; }
  .detail .section > h2 { margin: 0; }
  .with-side { display: flex; align-items: baseline; gap: 10px; }
  .with-side .side { margin-left: auto; font-size: 14px; font-weight: 400; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .sub-h { margin-top: 8px !important; padding-top: 9px; border-top: 1px solid var(--rule); }
  .lead { margin-top: -4px; }
  .g3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; align-items: end; }
  .g3 .wide { grid-column: span 2; }
  .detail .field > span { font-size: 13px; }
  .res { font-size: 16px; }
  .rm { padding-top: 10px; }

  .foot { display: flex; align-items: center; gap: 12px; margin: 10px 0 14px; }
  .foot .spacer { flex: 1; }

  .more { gap: 0 !important; }
  .more > h2 { margin-bottom: 6px !important; }
  .set { border-top: 1px solid var(--rule); }
  .set:last-of-type { border-bottom: 1px solid var(--rule); }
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
  .set .val { margin-left: auto; color: var(--ink-2); font-size: 13.5px; font-weight: 400; text-align: right; }
  .set .val:not(.num) { font-size: 15px; }
  .set[open] { padding-bottom: 12px; display: grid; gap: 8px; background: var(--panel-raised); padding-left: 8px; padding-right: 8px; }
  .set[open] > summary { padding-left: 0; }
  .ids { border-collapse: collapse; font-size: 12.5px; }
  .ids th { font-family: var(--sans); font-weight: 500; font-size: 13px; color: var(--ink-3); text-align: left; padding: 2px 14px 2px 0; }
  .ids td { padding: 2px 14px 2px 0; }
  .ids .sans { font-family: var(--sans); font-size: 14px; }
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

  .di { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; }
  .dibit { display: grid; justify-items: center; gap: 3px; padding: 7px 2px 5px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised); font-size: 12.5px; min-height: 62px; align-content: start; }
  .dibit.mapped { border-color: var(--ink-2); background: var(--well); }
  .dibit .lamp { width: 16px; height: 16px; }
  .dibit .use { font-family: var(--sans); font-size: 12.5px; color: var(--ink-2); line-height: 1; }
  .lim { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 8px; align-items: end; padding: 8px 0 2px; border-top: 1px solid var(--rule); }
  .lim .lbl { grid-column: 1 / -1; }

  @media (max-width: 1500px) {
    .page-head { gap: 10px; }
    .tr { grid-template-columns: 118px 70px 150px 200px 64px 1fr; gap: 10px; }
    .detail { gap: 0 16px; }
    .g3 { gap: 6px; }
    .with-unit { gap: 4px; }
    .with-unit .unit { min-width: 0; font-size: 12.5px; }
  }
</style>
