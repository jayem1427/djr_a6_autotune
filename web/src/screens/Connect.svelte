<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { api, ApiError, msg } from '../lib/api';
  import { live } from '../lib/live.svelte';
  import { AXIS_NAMES, blankAxis, progress, scanCache } from '../lib/draft.svelte';
  import { hex, num, revision, trim } from '../lib/fmt';
  import type { BusHandover, IoOutput, MachineSetup, NetInterface, Slave, SystemCheck } from '../lib/types';

  const _props: { arg?: string } = $props();

  let interfaces = $state<NetInterface[]>([]);
  let selected = $state('');
  let loadError = $state('');
  let scanning = $state(false);
  let scanError = $state('');
  let working = $state(false);
  let connectError = $state('');
  // Bus laid out differently from the last good connect: axes follow bus
  // positions, so connecting needs each axis checked first (rc2 review, #31).
  let layoutChanged = $state<string[]>([]);
  let layoutPower = $state(false); // refused before the drive power outputs came on
  let layoutToken = $state('');
  let layoutAtMachine = $state(false);
  function forgetLayout() { layoutChanged = []; layoutToken = ''; layoutAtMachine = false; }
  $effect(() => { if (live.connected || live.stopLatched) forgetLayout(); });

  const slaves = $derived(scanCache.iface === selected ? scanCache.slaves : null);
  const drives = $derived((slaves ?? []).filter((s) => s.profile_id));
  // START drive power (issue #31): drives behind a contactor switched by an
  // I/O module output (a Beckhoff EL2004) only answer once that output is on.
  const outModules = $derived((slaves ?? []).filter((s) => s.is_drive === false && (s.out_bits ?? 0) > 0));
  let power = $state<IoOutput[]>([]); // the outputs the last scan switched on
  let pick = $state({ position: -1, bit: 0 });
  let powerAtMachine = $state(false);
  // The tick is for this interface and this moment only.
  $effect(() => { if (live.stopLatched || live.connected) powerAtMachine = false; });
  let tickFor = '';
  $effect(() => { if (selected !== tickFor) { tickFor = selected; powerAtMachine = false; forgetLayout(); } });
  const isSimIface = $derived(!!interfaces.find((i) => i.name === selected)?.is_sim);
  const pickModule = $derived(outModules.find((m) => m.position === pick.position) ?? outModules[0]);
  $effect(() => { if (pickModule && pick.position !== pickModule.position) pick = { position: pickModule.position, bit: 0 }; });
  async function loadSavedPower() {
    try { power = (await api.getSetup(selected)).power_outputs ?? []; } catch { power = []; }
  }
  async function scanPowered() {
    if (!pickModule) return;
    const want: IoOutput[] = [{ position: pickModule.position, bit: pick.bit, label: 'drive power' }];
    scanning = true; scanError = ''; connectError = ''; looking = selected;
    try {
      const found = await api.scan(selected, want, powerAtMachine);
      scanCache.iface = selected;
      scanCache.slaves = found;
      power = want;
      if (!found.some((s) => s.profile_id)) scanError = `Output ${want[0].bit} of module ${want[0].position} on: no drive answered.`;
    } catch (e) { scanError = msg(e); } finally { scanning = false; looking = ''; }
  }
  const powerLabel = (o: IoOutput) => `module ${o.position}, output ${o.bit}`;
  // END drive power
  const bus = $derived(live.status?.bus);
  const connectedHere = $derived(live.connected && live.status?.interface === selected);
  // A machine that has been set up before goes straight on to Tune.
  const setUp = $derived(progress.setupSaved(live.status?.interface) || (!!live.setup?.source && live.setup.source !== 'manual'));

  // On a PC that also runs LinuxCNC: who has the EtherCAT port right now.
  let handover = $state<BusHandover | null>(null);
  let handing = $state('');
  let handoverError = $state('');
  let givenBack = $state(false);
  let poll: ReturnType<typeof setInterval> | undefined;
  const shared = $derived(!!handover?.supported && !!handover?.relevant);
  const blocked = $derived(shared && (handover?.holder === 'linuxcnc' || handover?.holder === 'master'));

  // What real drives need from this PC (capabilities, real-time limits, ...). Read once.
  let syscheck = $state<SystemCheck | null>(null);
  const sysTodo = $derived((syscheck?.items ?? []).filter((i) => i.status !== 'ok'));
  async function refreshSyscheck() {
    try { syscheck = await api.systemCheck(); } catch { /* an older server: no check */ }
  }

  async function refreshHandover() {
    try { handover = await api.busHandover(); } catch { /* an older server: no handover */ }
  }

  async function takeBus() {
    handing = 'take'; handoverError = ''; givenBack = false;
    try {
      const out = await api.busTake();
      handover = out.handover;
      interfaces = await api.interfaces();
      await live.loadSetup();
      if (out.interface && interfaces.some((i) => i.name === out.interface)) {
        selected = out.interface;
        await scan();
        await connectFound();
      } else {
        await find();
      }
    } catch (e) { handoverError = msg(e); await refreshHandover(); } finally { handing = ''; }
  }

  async function giveBus() {
    handing = 'give'; handoverError = '';
    try {
      const out = await api.busGive();
      handover = out.handover;
      scanCache.slaves = null; tried = []; scanError = '';
      givenBack = true;
    } catch (e) { handoverError = msg(e); await refreshHandover(); } finally { handing = ''; }
  }

  onDestroy(() => clearInterval(poll));

  onMount(async () => {
    refreshHandover();
    refreshSyscheck();
    poll = setInterval(() => { if (!handing && !live.connected) refreshHandover(); }, 3000);
    try {
      interfaces = await api.interfaces();
      selected = live.status?.interface || scanCache.iface || live.setup?.interface
        || interfaces.find((i) => i.is_sim)?.name || interfaces[0]?.name || '';
      if (!interfaces.some((i) => i.name === selected)) selected = interfaces[0]?.name ?? '';
    } catch (e) { loadError = msg(e); }
  });

  async function scan() {
    scanning = true; scanError = ''; connectError = ''; tried = []; looking = selected;
    try {
      const found = await api.scan(selected);
      scanCache.iface = selected;
      scanCache.slaves = found;
      await loadSavedPower();
    } catch (e) {
      scanError = msg(e);
      scanCache.slaves = null;
    } finally { scanning = false; looking = ''; }
  }

  // "Find drives": look on every real network card in turn and stop at the
  // first one with a servo drive on it, so nobody has to know which card it is.
  let looking = $state('');
  let tried = $state<{ name: string; description: string; result: string; error: boolean }[]>([]);
  let chooserOpen = $state(false);
  let showIds = $state(false);
  const real = $derived(interfaces.filter((i) => !i.is_sim));
  const sim = $derived(interfaces.find((i) => i.is_sim));

  async function find() {
    scanning = true; scanError = ''; connectError = ''; tried = [];
    scanCache.slaves = null;
    const log: typeof tried = [];
    let modulesOnly: { name: string; found: Slave[] } | null = null;
    try {
      for (const i of real.length ? real : interfaces) {
        looking = i.name;
        try {
          const found = await api.scan(i.name);
          const n = found.filter((s) => s.profile_id).length;
          if (n) {
            selected = i.name;
            scanCache.iface = i.name;
            scanCache.slaves = found;
            await loadSavedPower();
            scanning = false; looking = '';
            await connect();
            return;
          }
          if (!modulesOnly && found.some((s) => s.is_drive === false && (s.out_bits ?? 0) > 0)) modulesOnly = { name: i.name, found };
          log.push({ name: i.name, description: i.description, error: false,
            result: found.length ? `${found.length} EtherCAT ${found.length === 1 ? 'device' : 'devices'}, no servo drive` : 'no response' });
        } catch (e) {
          log.push({ name: i.name, description: i.description, error: true, result: msg(e) });
        }
      }
      if (modulesOnly) {
        // I/O modules with outputs and no drive: the drives may be behind a
        // contactor. Show that bus with the drive power choice.
        selected = modulesOnly.name;
        scanCache.iface = modulesOnly.name;
        scanCache.slaves = modulesOnly.found;
        power = [];
        return;
      }
      tried = log;
    } finally { scanning = false; looking = ''; }
  }

  // The plain simulator. The gantry one (two motors on one beam) is a choice
  // inside it, on the Machine page, not a second way in (issue #22).
  async function useSim() {
    const std = interfaces.find((i) => i.is_sim && !i.name.startsWith('sim://gantry')) ?? sim;
    if (!std) return;
    selected = std.name;
    await scan();
    await connectFound();
  }

  // Finding drives connects to them in the same step. Connecting makes this
  // app the EtherCAT master on that card; it does not enable a drive or
  // change a setting. Choosing a card by hand keeps the separate Connect key.
  async function connectFound() {
    if (drives.length && !live.connected) await connect();
  }

  function startOver() { scanCache.slaves = null; tried = []; scanError = ''; connectError = ''; power = []; forgetLayout(); }

  const axisFor = (pos: number) =>
    (live.connected ? live.axes.find((a) => a.slave === pos)?.name : live.setup?.axes.find((a) => a.slave === pos)?.name) ?? '';

  async function connect(acceptLayout = false) {
    working = true; connectError = '';
    const token = acceptLayout ? layoutToken : '';
    if (!acceptLayout) forgetLayout();
    try {
      // The setup saved for this interface. The simulators keep their own, so
      // nothing set up in one is carried to the real machine.
      const base: MachineSetup = await api.getSetup(selected);
      base.interface = selected;
      if (power.length) base.power_outputs = power;
      if (slaves) {
        const have = new Set(drives.map((d) => d.position));
        base.axes = base.axes.filter((a) => have.has(a.slave));
        if (!base.axes.length) base.axes = drives.map((d, i) => blankAxis(AXIS_NAMES[i] ?? `J${i}`, d.position));
      }
      // New drive power outputs on real hardware need the at-the-machine tick (server checks).
      // Accepting a layout: that tick is the at-the-machine answer.
      const atMachine = token ? layoutAtMachine : powerAtMachine;
      await api.connect({ ...base, at_machine: atMachine, ...(token ? { accept_bus_layout: token } : {}) } as MachineSetup);
      forgetLayout();
      await live.loadSetup();
      onward();
    } catch (e) {
      if (e instanceof ApiError && e.code === 'bus_layout_changed') {
        layoutChanged = e.data?.changes ?? [msg(e)];
        layoutToken = e.data?.layout_token ?? '';
        layoutPower = msg(e).includes('not switched on');
        layoutAtMachine = false;
      }
      else connectError = msg(e);
    } finally { working = false; }
  }

  // Connected: go on to the next step without another click. Stay here only
  // when the scan found something to look at first: a drive this app cannot
  // tune, or a device that is not a drive.
  function onward() {
    // Couplers and I/O terminals (issue #31) are expected on a bus: not a reason to stay.
    const odd = (slaves ?? []).some((s) => s.is_drive !== false && (!s.profile_id || s.profile_id === 'generic-cia402' || s.tunable === false));
    if (odd || !live.setup?.axes.length) return;
    // Always the Machine table next (scale and travel), never straight to
    // Tune: a saved setup is not a reason to skip looking at it (issue #13).
    location.hash = '#/setup';
  }

  async function disconnect() {
    working = true; connectError = '';
    try { await api.disconnect(); } catch (e) { connectError = msg(e); } finally { working = false; }
  }

  // What to draw on the rail: the scan if there is one, else what the live state knows.
  const modules = $derived.by((): (Partial<Slave> & { position: number })[] => {
    if (slaves) return slaves;
    if (live.connected) return live.axes.map((a) => ({ position: a.slave }));
    return [];
  });
</script>

<div class="page">
  {#if loadError}<p class="note error">{loadError}</p>{/if}

  {#if !modules.length}
    <!-- Nothing found yet: one thing to do. -->
    <div class="hero">
      <svg class="art" viewBox="0 0 220 64" aria-hidden="true">
        <rect x="1" y="18" width="46" height="30" rx="2" /><path d="M47 33 H74" /><rect x="74" y="8" width="26" height="48" rx="2" />
        <path d="M100 33 H116" /><rect x="116" y="8" width="26" height="48" rx="2" /><path d="M142 33 H158" /><rect x="158" y="8" width="26" height="48" rx="2" />
        <path d="M184 33 H200" stroke-dasharray="3 4" /><text x="24" y="38" text-anchor="middle">PC</text>
      </svg>
      <h1>Drives</h1>
      {#if blocked && handover?.holder === 'linuxcnc'}
        <p class="lede">Bus in use by LinuxCNC.</p>
        <p class="note warn left"><strong>Close LinuxCNC to continue.</strong> Detected automatically.</p>
      {:else if blocked}
        <p class="lede">Network port held by LinuxCNC's EtherCAT master.</p>
        {#if handover?.installed}
          <div class="row center">
            <button class="btn primary big" onclick={takeBus} disabled={!!handing || scanning}>
              {handing === 'take' ? 'Connecting to drives…' : 'Connect to drives'}
            </button>
          </div>
          <p class="small muted">Stops LinuxCNC's connection to the drives. No motion. Hand the drives back here before starting LinuxCNC.</p>
        {:else}
          <p class="note warn left">{handover?.setup_hint} To stop the master in a terminal: <span class="num">sudo systemctl stop ethercat</span></p>
        {/if}
      {:else}
        <p class="lede">Connect this PC to the first drive's IN port and switch the drives on.{#if !shared}{' '}Close LinuxCNC first.{/if}</p>
        <div class="row center">
          <button class="btn primary big" onclick={find} disabled={scanning || working || !interfaces.length || !!handing}>
            {scanning ? `Scanning ${looking}…` : working ? 'Connecting…' : tried.length || scanError ? 'Rescan' : 'Scan for drives'}
          </button>
        </div>
      {/if}
      {#if handoverError}<p class="note error left">{handoverError}</p>{/if}
      {#if givenBack && handover?.holder !== 'free'}
        <p class="note ok left">Bus released to LinuxCNC's EtherCAT master. Home all axes in LinuxCNC: positions are not valid until homed.</p>
      {/if}
      {#if sim && !blocked}
        <p class="trysim">
          <button class="link" onclick={() => useSim()} disabled={scanning || working}>Try the simulator</button>
          <span class="muted small">No drives needed. Nothing moves.</span>
        </p>
      {/if}
      {#if shared && handover?.holder === 'free' && handover?.installed}
        <button class="link" onclick={giveBus} disabled={!!handing || scanning}>
          {handing === 'give' ? 'Handing back…' : 'Hand drives back to LinuxCNC'}
        </button>
      {/if}

      {#if slaves && !slaves.length && !tried.length}
        <p class="note warn left">No response on {selected}. Check drive power, the cable to the first drive's IN port, and the interface.</p>
      {/if}
      {#if scanError}<p class="note error left">{scanError}</p>{/if}
      {#if tried.length}
        <div class="note warn left">
          <div>
            <strong>No drives found</strong>
            <ul class="tried">
              {#each tried as t}<li><span class="num">{t.name}</span> <span class="muted">{t.description}</span>: <span class:err={t.error}>{t.result}</span></li>{/each}
            </ul>
            <p>Check drive power, the cable to the first drive's IN port, and that no other EtherCAT master is using the interface.</p>
          </div>
        </div>
      {/if}

      <details class="chooser" bind:open={chooserOpen}>
        <summary>Select interface</summary>
        <div class="ifs" role="radiogroup" aria-label="Network interface">
          {#each interfaces as i (i.name)}
            <label class="if" class:on={selected === i.name}>
              <input type="radio" name="iface" value={i.name} bind:group={selected} />
              <span class="nm num">{i.name}</span>
              <span class="ds">{i.description}</span>
              <span class="mac num">{i.is_sim ? 'no hardware, no motion' : i.mac}</span>
            </label>
          {/each}
        </div>
        <button class="btn" onclick={scan} disabled={!selected || scanning}>{scanning ? 'Scanning…' : 'Scan interface'}</button>
      </details>

      {#if sysTodo.length}
        <details class="chooser syscheck" open={syscheck?.worst === 'fail'}>
          <summary class:bad={syscheck?.worst === 'fail'}>
            {syscheck?.worst === 'fail' ? 'System check: not ready for real drives' : `System check: ${sysTodo.length} ${sysTodo.length === 1 ? 'note' : 'notes'}`}
          </summary>
          <ul class="checks">
            {#each sysTodo as c (c.id)}
              <li>
                <span class="tag" class:fail={c.status === 'fail'}>{c.status === 'fail' ? 'Missing' : 'Note'}</span>
                <div>
                  <strong>{c.label}.</strong> {c.detail}
                  {#if c.fix}<code class="num fix">{c.fix}</code>{/if}
                </div>
              </li>
            {/each}
          </ul>
          <button class="link" onclick={refreshSyscheck}>Repeat check</button>
        </details>
      {/if}
    </div>
  {:else}
    <div class="page-head found">
      <div>
        <h1>
          {#if live.connected}{live.axes.length} {live.axes.length === 1 ? 'drive' : 'drives'} connected
          {:else}{drives.length} {drives.length === 1 ? 'drive' : 'drives'} found{/if}
        </h1>
        <p>
          {#if live.connected}
            {#if live.status?.replay}Recorded runs. No motion.{:else if live.status?.sim}Simulated drives. No motion.{:else}Online, drives off.{/if}
          {:else}
            Interface <span class="num">{selected}</span>{#if interfaces.find((i) => i.name === selected)?.description}, {interfaces.find((i) => i.name === selected)?.description}{/if}. Bus order.
          {/if}
        </p>
      </div>
      <span class="spacer"></span>
      {#if live.connected}
        {#if shared && handover?.installed && !live.status?.sim}
          <button class="btn" onclick={giveBus} disabled={working || live.tuning || !!handing || live.axes.some((a) => a.armed)}
            title={live.axes.some((a) => a.armed) ? 'Disarm all axes first' : "Disconnects and starts LinuxCNC's EtherCAT master"}>
            {handing === 'give' ? 'Handing back…' : 'Hand drives back to LinuxCNC'}
          </button>
        {/if}
        <button class="btn" onclick={disconnect} disabled={working || live.tuning} title="Switches every drive off and closes the interface">{live.status?.sim && !live.status?.replay ? 'Exit simulator' : 'Disconnect'}</button>
        {#if setUp}
          <a class="btn" href="#/setup">Set up</a>
          <a class="btn primary big" href="#/tune">Open Tune</a>
        {:else}
          <a class="btn primary big" href="#/setup">Open Set up</a>
        {/if}
      {:else}
        {#if shared && handover?.installed && handover?.holder === 'free' && !interfaces.find((i) => i.name === selected)?.is_sim}
          <button class="btn" onclick={giveBus} disabled={working || !!handing}>{handing === 'give' ? 'Handing back…' : 'Hand drives back to LinuxCNC'}</button>
        {/if}
        <button class="btn" onclick={startOver} disabled={working}>New scan</button>
        <button class="btn primary big" onclick={() => connect()} disabled={working || !selected || (slaves !== null && !drives.length)}>
          {working ? 'Connecting…' : 'Connect'}
        </button>
      {/if}
    </div>
    {#if connectError}<p class="note error gap">{connectError}</p>{/if}
    {#if layoutChanged.length && !live.connected}
      <div class="power gap" role="group" aria-label="Bus layout changed">
        <strong>Bus layout changed</strong>
        <ul class="small">{#each layoutChanged as c}<li>{c}</li>{/each}</ul>
        <span class="small muted">Axes follow bus positions.{layoutPower ? ' Drive power outputs off: the drives are compared after the modules.' : ''}</span>
        {#if !isSimIface}<label class="check small"><input type="checkbox" bind:checked={layoutAtMachine} /> At the machine: each axis checked</label>{/if}
        <button class="btn primary" onclick={() => connect(true)} disabled={working || !layoutToken || (!isSimIface && !layoutAtMachine)}>Connect with this layout</button>
      </div>
    {/if}
    {#if handoverError}<p class="note error gap">{handoverError}</p>{/if}
    {#if !live.connected && outModules.length && (!drives.length || power.length)}
      <div class="power gap" role="group" aria-label="Drive power">
        <strong>Drive power</strong>
        {#if drives.length}
          <span class="small">{power.map(powerLabel).join(', ')}: on for the scan, on again while connected, off at disconnect.</span>
        {:else}
          <label class="field"><span>Module</span>
            <select class="input num" value={pickModule?.position} onchange={(e) => (pick = { position: Number((e.currentTarget as HTMLSelectElement).value), bit: 0 })}>
              {#each outModules as m}<option value={m.position}>{m.position} {m.name}</option>{/each}
            </select>
          </label>
          <label class="field"><span>Output</span>
            <select class="input num" bind:value={pick.bit}>
              {#each Array(pickModule?.out_bits ?? 0) as _, b}<option value={b}>{b}</option>{/each}
            </select>
          </label>
          {#if !isSimIface}<label class="check small"><input type="checkbox" bind:checked={powerAtMachine} /> At the machine</label>{/if}
          <button class="btn primary" onclick={scanPowered} disabled={scanning || working || (!isSimIface && !powerAtMachine)}>{scanning ? 'Scanning…' : 'Switch on and scan'}</button>
          <span class="small muted">The output that closes the drive contactor. Held on while connected, off at disconnect. The drives stay switched off.</span>
        {/if}
      </div>
    {/if}
    {#if scanError}<p class="note error gap">{scanError}</p>{/if}
    {#if !live.connected}
      <p class="small muted gap">Connecting does not enable a drive or change a parameter.</p>
    {/if}

    <div class="rail">
      <div class="master">
        <span class="k">This PC</span>
        <span class="num v">{selected}</span>
      </div>
      {#each modules as s (s.position)}
        {@const ax = axisFor(s.position)}
        <i class="wire" aria-hidden="true"></i>
        <article class="mod" class:generic={s.profile_id === 'generic-cia402'} class:none={slaves && !s.profile_id}>
          <header>
            <span class="pos num" title="Position on the bus">{s.position}</span>
            {#if connectedHere}
              <span class="tag ok">online</span>
            {:else if s.state && showIds}
              <span class="tag">{s.state}</span>
            {/if}
          </header>
          <div class="nm">{s.name ?? 'Drive'}</div>
          {#if s.profile_id === 'a6ec' || (s.profile_id && s.profile_id !== 'generic-cia402')}
            <div class="prof">{s.profile_name ?? s.profile_id}</div>
            {#if s.tunable === false}<div class="prof warn">Jog and monitor only.</div>{/if}
          {:else if s.profile_id === 'generic-cia402'}
            <div class="prof warn">Unknown servo drive. Jog and monitor only.</div>
          {:else if slaves && s.is_drive === false}
            <div class="prof">I/O module{#if s.out_bits}, {s.out_bits} out{/if}{#if s.in_bits}, {s.in_bits} in{/if}</div>
            {#each power.filter((o) => o.position === s.position) as o}<div class="prof pw">Drive power: output {o.bit}</div>{/each}
          {:else if slaves}
            <div class="prof warn">Not a servo drive, not used.</div>
          {/if}
          {#if showIds && s.vendor_id !== undefined}
            <dl class="num">
              <dt>vendor</dt><dd>{hex(s.vendor_id!)}</dd>
              <dt>product</dt><dd>{hex(s.product_code!)}</dd>
              <dt>revision</dt><dd>{revision(s.revision!)}</dd>
              <dt>serial</dt><dd>{s.serial ? hex(s.serial) : 'none'}</dd>
              <dt>clock</dt><dd>{s.has_dc ? 'DC' : 'no DC'}</dd>
            </dl>
          {/if}
          <footer>
            {#if s.is_drive === false}<span class="muted">I/O</span>{:else if ax}Axis <strong>{ax}</strong>{:else if s.profile_id}<span class="muted">No axis</span>{:else}<span class="muted">Not used</span>{/if}
          </footer>
        </article>
      {/each}
    </div>
    <p class="small muted under">
      {#if !live.connected && drives.length}Axis letters provisional until saved.{/if}
      {#if slaves?.some((s) => s.vendor_id !== undefined)}
        <button class="link inline" onclick={() => (showIds = !showIds)}>{showIds ? 'Hide hardware IDs' : 'Show hardware IDs'}</button>
      {/if}
    </p>

    {#if live.connected && bus && showIds}
      <div class="screen health" aria-label="Bus health">
        <div><span class="k">State</span><span class="v" class:bad={!bus.in_op}>{bus.in_op ? 'OP' : 'not in OP'}</span></div>
        <div><span class="k">Cycle</span><span class="v num">{trim(bus.cycle_us, 0)}<span class="unit">&micro;s</span></span></div>
        <div><span class="k">Jitter, worst</span><span class="v num">{num(bus.jitter_us_max, 1)}<span class="unit">&micro;s</span></span></div>
        <div><span class="k">Jitter, RMS</span><span class="v num">{num(bus.jitter_us_rms, 1)}<span class="unit">&micro;s</span></span></div>
        <div><span class="k">Working counter</span><span class="v" class:bad={!bus.wkc_ok}>{bus.wkc_ok ? 'OK' : 'mismatch'}</span></div>
        <div><span class="k">Mode</span><span class="v">{live.status?.replay ? 'Replay' : live.status?.sim ? (live.status?.fallback ? 'Simulator, no real-time core' : 'Simulator') : 'Hardware'}</span></div>
      </div>
    {/if}
  {/if}
  {#if syscheck?.version}<p class="small muted num ver">v{syscheck.version.match(/^\d+\.\d+\.\d+/)?.[0]}</p>{/if}
</div>

<style>
  .ver { position: fixed; right: 24px; bottom: 12px; margin: 0; }
  .hero { max-width: 620px; margin: 0 auto; padding: clamp(24px, 9vh, 96px) 0 24px; display: grid; gap: 14px; justify-items: center; text-align: center; }
  .hero h1 { font-size: 40px; font-weight: 700; letter-spacing: -0.005em; line-height: 1.05; }
  .hero .lede { font-size: 18.5px; color: var(--ink-2); line-height: 1.35; max-width: 52ch; }
  .hero .btn.big { min-width: 220px; height: 54px; font-size: 21px; margin-top: 6px; }
  .art { width: 220px; height: 64px; fill: none; stroke: var(--ink); stroke-width: 2; margin-bottom: 4px; }
  .art rect:first-child { fill: var(--ink); }
  .art text { fill: #fff; stroke: none; font: 600 15px var(--sans); }
  .center { justify-content: center; }
  .trysim { display: flex; align-items: baseline; gap: 8px; margin-top: 2px; }
  .left { text-align: left; width: 100%; }
  .link { border: 0; background: none; padding: 2px 4px; color: var(--blue); cursor: pointer; font: inherit; font-size: 16px; text-decoration: underline; text-underline-offset: 3px; }
  .link:disabled { opacity: 0.5; cursor: default; }
  .link.inline { font-size: inherit; padding: 0; }
  .tried { margin: 4px 0 6px; padding-left: 18px; }
  .tried .err { color: var(--stop-deep); }
  .chooser { width: 100%; text-align: left; margin-top: 10px; border-top: 1px solid var(--rule); padding-top: 10px; }
  .chooser summary { cursor: pointer; color: var(--ink-2); width: max-content; margin: 0 auto; font-size: 15.5px; }
  .chooser[open] summary { margin-bottom: 10px; }
  .chooser .btn { margin-top: 10px; }
  .chooser summary.bad { color: var(--stop-deep); font-weight: 600; }
  .checks { list-style: none; margin: 0 0 8px; padding: 0; display: grid; gap: 8px; font-size: 15px; line-height: 1.35; }
  .checks li { display: grid; grid-template-columns: 62px 1fr; gap: 10px; align-items: start; }
  .checks .tag { font-size: 12.5px; font-weight: 600; text-align: center; padding: 2px 0; border-radius: var(--r); border: 1px solid var(--amber); color: var(--amber); }
  .checks .tag.fail { border-color: var(--stop-deep); color: var(--stop-deep); }
  .checks .fix { display: block; margin-top: 3px; padding: 4px 8px; background: var(--well); border: 1px solid var(--rule); border-radius: var(--r); font-size: 12.5px; overflow-x: auto; white-space: pre; user-select: all; }
  .found { align-items: center; }
  .found h1 { font-size: 30px; }
  .found a.btn { text-decoration: none; }
  .gap { margin-bottom: 10px; }
  .under { display: flex; gap: 14px; flex-wrap: wrap; }
  .ifs { display: grid; gap: 6px; }
  .if {
    display: grid; grid-template-columns: 22px 1fr; column-gap: 8px; row-gap: 1px; align-items: center;
    padding: 8px 10px; border: 1px solid var(--rule); border-radius: var(--r); background: var(--panel-raised); cursor: pointer;
  }
  .if:hover { border-color: var(--ink-3); }
  .if.on { border-color: var(--ink); background: var(--well); box-shadow: inset 4px 0 0 var(--blue); }
  .if input { grid-row: 1 / 4; width: 16px; height: 16px; margin: 0; accent-color: var(--blue); }
  .if .nm { font-size: 15px; font-weight: 700; }
  .if .ds { grid-column: 2; font-size: 15px; }
  .if .mac { grid-column: 2; font-size: 12.5px; color: var(--ink-3); }
  .note { margin-top: 8px; }

  .rail { display: flex; align-items: stretch; overflow-x: auto; padding: 4px 2px 12px; }
  .master {
    flex: none; align-self: center; display: grid; gap: 2px; padding: 10px 12px;
    background: var(--ink); color: #fff; border-radius: var(--r); min-width: 96px;
  }
  .master .k { font-size: 13px; color: #b9c2c5; }
  .master .v { font-size: 13.5px; }
  .wire { flex: 1 1 14px; min-width: 14px; max-width: 40px; align-self: center; height: 4px; background: var(--ink);
    position: relative; }
  .wire::after { content: ''; position: absolute; right: -1px; top: -4px; border-left: 8px solid var(--ink);
    border-top: 6px solid transparent; border-bottom: 6px solid transparent; }
  .mod {
    flex: 0 1 196px; min-width: 150px; display: flex; flex-direction: column;
    background: var(--well); border: 1px solid var(--ink-2); border-top: 6px solid var(--ink); border-radius: var(--r);
  }
  .mod.generic { border-top-color: var(--amber-fill); }
  .mod.none { border-top-color: var(--edge); background: var(--panel-raised); }
  .mod header { display: flex; align-items: center; justify-content: space-between; padding: 6px 10px 0; }
  .mod .pos { font-size: 30px; font-weight: 700; line-height: 1; }
  .mod .nm { padding: 4px 10px 0; font-weight: 600; font-size: 15.5px; line-height: 1.2; }
  .mod .prof { padding: 1px 10px 0; font-size: 14px; color: var(--ink-2); line-height: 1.25; }
  .mod .prof.warn { color: var(--amber); }
  .mod .prof.pw { color: var(--green); font-weight: 600; }
  .power { display: flex; align-items: end; flex-wrap: wrap; gap: 8px 14px; padding: 10px 12px; background: var(--well); border: 1px solid var(--edge); border-left: 4px solid var(--amber); border-radius: var(--r); }
  .power > strong { align-self: center; font-size: 17px; }
  .power .field select { width: 190px; }
  .power .small { align-self: center; max-width: 60ch; }
  .power .check { align-self: center; display: flex; align-items: center; gap: 6px; }
  .mod dl { margin: 8px 10px; display: grid; grid-template-columns: auto 1fr; gap: 1px 10px; font-size: 12px; }
  .mod dt { color: var(--ink-3); font-family: var(--sans); font-size: 13px; }
  .mod dd { margin: 0; text-align: right; }
  .mod footer { margin-top: auto; padding: 6px 10px; border-top: 1px solid var(--rule); font-size: 15px; }
  .mod footer strong { font-size: 17px; }

  .health { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); margin-top: 6px; }
  .health > div { padding: 9px 14px 10px; display: grid; gap: 3px; border-right: 1px solid #000; }
  .health > div:last-child { border-right: 0; }
  .health .k { font-size: 13.5px; color: var(--screen-dim); }
  .health .v { font-size: 20px; font-weight: 600; line-height: 1.1; white-space: nowrap; }
  .health .v.num { font-weight: 400; font-size: 19px; }
  .health .v.bad { color: var(--v-fault); }

  @media (max-width: 1500px) {
    .mod dl { margin: 6px 8px; gap: 1px 6px; }
    .health .v { font-size: 17px; } .health .v.num { font-size: 16px; }
    .health > div { padding: 8px 10px; }
  }
</style>
