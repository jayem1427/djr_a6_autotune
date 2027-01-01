<script lang="ts">
  import { fitPage } from './lib/fit';
  import { live } from './lib/live.svelte';
  import { alarmGroups, jitterLevel, num, stopReason, trim } from './lib/fmt';
  import { progress } from './lib/draft.svelte';
  import Readouts from './components/Readouts.svelte';
  import ReplayBar from './components/ReplayBar.svelte';
  import Dialog from './components/Dialog.svelte';
  import { api, msg } from './lib/api';
  import { pairing } from './lib/pair.svelte';
  import { exitSim } from './lib/sim';
  import type { BusHandover } from './lib/types';
  import Setup from './screens/Setup.svelte';
  import Jog from './screens/Jog.svelte';
  import Tune from './screens/Tune.svelte';
  import Params from './screens/Params.svelte';
  import Limits from './screens/Limits.svelte';
  import Runs from './screens/Runs.svelte';
  import Compare from './screens/Compare.svelte';

  // The two steps are the first-time path, in order. The tools stand apart.
  // Machine finds the drives and asks for the scale. Tune is the working page:
  // arm, jog each axis to a safe spot, set zero there, start the run, and the
  // same page then shows the run live. The app does not assume the machine
  // starts somewhere safe (issue #13).
  const ROUTES = [
    { id: 'setup', label: 'Machine', view: Setup, step: 1 },
    { id: 'tune', label: 'Tune', view: Tune, step: 2 },
    { id: 'compare', label: 'Compare', view: Compare, step: 0 },
    { id: 'jog', label: 'Scope', view: Jog, step: 0 },
    { id: 'params', label: 'Drive parameters', view: Params, step: 0 },
    { id: 'limits', label: 'Limits', view: Limits, step: 0 },
    { id: 'runs', label: 'History', view: Runs, step: 0 },
  ];
  const STEPS = ROUTES.filter((r) => r.step);
  const TOOLS = ROUTES.filter((r) => !r.step);
  const done = (id: string) =>
    id === 'setup' ? live.connected && progress.setupSaved(live.status?.interface) : id === 'tune' ? !!live.tuneDone : false;

  const parse = () => {
    let [id, arg] = location.hash.replace(/^#\/?/, '').split('/');
    if (id === 'connect') id = 'setup'; // the old first step, now part of Machine
    return { id: ROUTES.some((r) => r.id === id) ? id : 'setup', arg: arg ? decodeURIComponent(arg) : '' };
  };
  let route = $state(parse());
  window.addEventListener('hashchange', () => (route = parse()));
  const current = $derived(ROUTES.find((r) => r.id === route.id)!);
  const View = $derived(current.view);

  // START Quit: leave the machine safe and end the app (there was no way to
  // close it but the terminal).
  let quitOpen = $state(false);
  let quitting = $state(false);
  let quitError = $state('');
  let quitDone = $state<{ released: boolean; bus_error: string; exiting: boolean } | null>(null);
  let handover = $state<BusHandover | null>(null);
  let releaseBus = $state(true);
  const canRelease = $derived(!!handover?.relevant && !!handover?.installed && !live.status?.sim
    && (handover.holder === 'app' || handover.holder === 'free'));
  const armedNames = $derived(live.axes.filter((a) => a.armed).map((a) => a.name));
  async function openQuit() {
    quitError = ''; quitOpen = true;
    try { handover = await api.busHandover(); } catch { handover = null; }
  }
  async function quit() {
    quitting = true; quitError = '';
    try {
      const r = await api.quit(canRelease && releaseBus);
      quitDone = r;
      quitOpen = false;
      if (r.exiting) setTimeout(() => window.close(), 600); // works for a window the app opened itself
    } catch (e) { quitError = `${msg(e)} If the app does not answer, close its terminal or use the machine's E-stop.`; }
    finally { quitting = false; }
  }
  // END Quit

  const bus = $derived(live.status?.bus);
  // Stop band keys (#26, #27)
  const heldVertical = $derived(live.axes.filter((a) => a.vertical && a.enabled && !a.busy).map((a) => a.name));
  const pendingApply = $derived(live.status?.apply ?? null);
  let bandWorking = $state(false);
  let bandError = $state('');
  async function switchOff(a: string) {
    bandWorking = true; bandError = '';
    try { await api.disarm(a); } catch (e) { bandError = `${a} not switched off: ${msg(e)}`; } finally { bandWorking = false; }
  }
  async function discardTune() {
    if (!pendingApply) return;
    bandWorking = true; bandError = '';
    try {
      const out = await api.applyRun(pendingApply.run_id, []);
      const failed = Object.entries(out.axes).filter(([, v]) => v.startsWith('write-back failed'));
      if (failed.length) bandError = failed.map(([a, v]) => `${a}: ${v}`).join('. ');
    } catch (e) { bandError = `Tune not discarded: ${msg(e)}`; } finally { bandWorking = false; }
  }
  const jit = $derived(bus ? jitterLevel(bus.jitter_us_max, bus.cycle_us) : 'ok');
  const fallback = $derived(live.status?.fallback ? live.status.fallback_reason || 'Real-time core not loaded.' : '');
  let fallbackSeen = $state('');
  const alarms = $derived(live.status?.alarms ?? []);
  // Drives in alarm, except the one the stop bar already names: none can be switched on until reset.
  const idleAlarms = $derived(alarms.filter((a) => a.active && !(live.stopLatched && a.slave === bus?.stop_slave)));
  // A "still in alarm" message is stale once no drive reports a fault (an arm reset it) or the bus
  // is gone. The drives' own fault bits, not the alarm list: a new alarm stays out of that list for
  // its first 0.5 s, which would wipe "went back into alarm right after the reset".
  // A gantry axis counts its second drive too.
  const driveCount = $derived(live.axes.reduce((n, a) => n + (a.gang ? 2 : 1), 0));
  const anyFault = $derived(live.axes.some((a) => a.fault || a.gang?.fault));
  let hadFault = false;
  $effect(() => {
    const f = anyFault;
    if ((hadFault && !f) || !live.connected) live.alarmError = '';
    hadFault = f;
  });
  // Timing that can make a drive drop out with a sync alarm (issue #12). Real drives only.
  const looseTiming = $derived(
    live.connected && !!bus && bus.in_op && !live.status?.sim && (jit === 'bad' || (jit === 'warn' && bus.realtime === false)),
  );
  // Dismiss hides the bar until timing gets clearly worse (half as late again) or the cycle changes.
  let timingSeen = $state<{ us: number; cycle: number } | null>(null);
  const timingHidden = $derived(
    !!timingSeen && !!bus && bus.cycle_us === timingSeen.cycle && bus.jitter_us_max <= timingSeen.us * 1.5,
  );
  const PERMISSIONS_URL = 'https://github.com/jayem1427/djr_a6_autotune/blob/main/docs/PERMISSIONS.md';

  // the connection details close when you click anywhere else
  let chip = $state<HTMLDetailsElement | null>(null);
  window.addEventListener('click', (e) => { if (chip?.open && !chip.contains(e.target as Node)) chip.open = false; });

  let leaving = $state(false);
  let simError = $state('');
  async function leaveSim() {
    leaving = true; simError = '';
    try { await exitSim(); location.hash = '#/setup'; } catch (e) { simError = msg(e); } finally { leaving = false; }
  }

  $effect(() => { document.title = `${current.label} | DJR A6 Autotune`; });

  let pairCode = $state('');
  function pairSubmit(e: Event) {
    e.preventDefault();
    pairing.submit(pairCode).then(() => { if (!pairing.asking) pairCode = ''; });
  }
</script>

<div class="shell">
  <header class="bar">
    <a class="mark" href="#/setup" aria-label="DJR A6 Autotune">
      <svg viewBox="0 0 54 24" width="54" height="24" aria-hidden="true">
        <path d="M1 12 C4 -9 7 -9 10 12 S15.500 29 18 12 S22.500 0 25 12 S29 20 31 12 S34.500 7.500 36.500 12 S39.500 14.800 41 12 S43.500 10.800 45 12 H53"
          fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
      </svg>
      <span>DJR A6 Autotune</span>
    </a>
    <nav aria-label="Steps" class="steps">
      {#each STEPS as r, i}
        {#if i}<i class="join" aria-hidden="true"></i>{/if}
        <a href="#/{r.id}" aria-current={r.id === route.id ? 'page' : undefined} class:done={done(r.id)}>
          <span class="n num" aria-hidden="true">{#if done(r.id)}<svg viewBox="0 0 12 12" width="12" height="12"><path d="M2 6.5 5 9.5 10 3" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" /></svg>{:else}{r.step}{/if}</span>
          {r.label}
          {#if r.id === 'tune' && live.tuning}<span class="dot" title="Run in progress"></span>{/if}
        </a>
      {/each}
    </nav>
    <nav aria-label="Tools" class="tools">
      {#each TOOLS as r}
        <a href="#/{r.id}" aria-current={r.id === route.id ? 'page' : undefined}>{r.label}</a>
      {/each}
    </nav>
    <div class="bus">
      {#if !live.wsUp}
        <span class="tag bad">No server</span>
      {:else if live.connected && bus}
        <details class="chip" bind:this={chip} class:trouble={!bus.in_op || !bus.wkc_ok || jit === 'bad'}>
          <summary title="Connection details">
            <span class="lamp green" class:on={bus.in_op && bus.wkc_ok}></span>
            <span>{driveCount} {driveCount === 1 ? 'drive' : 'drives'}</span>
            {#if live.status?.replay}<span class="tag" title="Runs recorded on a mill. No motion.">replay</span>
{/if}
            {#if !bus.in_op}<span class="tag bad">offline</span>{/if}
            {#if bus.realtime === false}<span class="tag warn" title="Cycle loop without real-time scheduling. Timing not guaranteed.">not real-time</span>{/if}
            {#if jit !== 'ok'}<span class="tag {jit}" title={jit === 'warn' ? 'Worst cycle late by more than 25 % of the cycle time' : 'Worst cycle late by more than 50 % of the cycle time: cycles missed'}>timing {trim(bus.jitter_us_max, 0)} &micro;s</span>{/if}
          </summary>
          <dl class="pop">
            <dt>Interface</dt><dd class="num">{live.status?.interface}</dd>
            <dt>State</dt><dd class:bad={!bus.in_op}>{bus.in_op ? 'OP' : 'not in OP'}</dd>
            <dt>Cycle</dt><dd class="num">{trim(bus.cycle_us, 0)} &micro;s</dd>
            <dt>Jitter, worst</dt><dd class="num {jit}">{num(bus.jitter_us_max, 1)} &micro;s</dd>
            <dt>Jitter, RMS</dt><dd class="num">{num(bus.jitter_us_rms, 1)} &micro;s</dd>
            <dt>Working counter</dt><dd class:bad={!bus.wkc_ok}>{bus.wkc_ok ? 'OK' : 'mismatch'}</dd>
            <dt>Mode</dt><dd>{live.status?.replay ? 'Replay' : live.status?.sim ? (live.status?.fallback ? 'Simulator, no real-time core' : 'Simulator') : 'Hardware'}</dd>
          </dl>
        </details>
      {:else}
        <span class="lamp"></span><span class="muted">Not connected</span>
      {/if}
    </div>
    <button class="quit" onclick={openQuit} title="Switch every drive off, close the bus and close the app">Quit</button>
    <button class="stop" class:idle={!live.connected && !live.capturing} onclick={() => live.stop('button')} aria-keyshortcuts="Escape"
      title="Halt every axis, switch the drives off, end any run (Esc). Not a replacement for the machine's E-stop.">
      <span class="stop-main">STOP</span>
      <span class="stop-sub">all axes off</span>
      <kbd>Esc</kbd>
    </button>
  </header>

  {#if live.connected || (!live.wsUp && live.everUp)}<Readouts />{/if}


  {#if live.connected && live.status?.sim && !live.status?.replay}
    <!-- START simulator ribbon (issue #22): there for as long as a simulator is open -->
    <div class="simband" role="status">
      <strong>SIMULATOR</strong>
      <span>Simulated drives. No machine moves.</span>
      {#if simError}<span class="err">{simError}</span>{/if}
      <span class="spacer"></span>
      <button class="btn sm" onclick={leaveSim} disabled={leaving || live.tuning}>{leaving ? 'Closing…' : 'Exit simulator'}</button>
    </div>
    <!-- END simulator ribbon -->
  {/if}
  {#if !live.wsUp && live.everUp}
    <div class="banner warn" role="status">
      <strong>Server connection lost.</strong>
      <span>Values on screen are stale. Reconnecting. If an axis is moving, use the machine's E-stop.</span>
    </div>
  {/if}
  {#if live.status?.replay}<ReplayBar />{/if}
  {#if fallback && fallbackSeen !== fallback}
    <div class="notice" role="status">
      <strong>Simulator only.</strong>
      <span>Real-time core not loaded. Real drives cannot be opened in this session.</span>
      <details><summary>Cause</summary><p>{fallback}</p></details>
      <span class="spacer"></span>
      <button class="btn sm quiet" onclick={() => (fallbackSeen = fallback)}>Dismiss</button>
    </div>
  {/if}
  {#if live.stopError}
    <div class="banner stopped" role="alert">
      <strong>{live.stopError}</strong>
      <span class="spacer"></span>
      <button class="btn sm" onclick={() => (live.stopError = '')}>Dismiss</button>
    </div>
  {/if}
  {#if live.stopLatched}
    <div class="banner stopped" role="alert">
      <span class="hazard" aria-hidden="true"></span>
      <strong>Stop latched: {stopReason(bus?.stop_reason, alarms)}.</strong>
      <span>No motion until cleared. Clear only after checking the machine. Clear stop also resets a drive in alarm.</span>
      <span class="spacer"></span>
      <!-- START stop-band keys (issues #26, #27): silence a vertical axis that
           STOP left holding, and throw away a tune whose question is open. -->
      {#each heldVertical as a (a)}
        <button class="btn band-key" onclick={() => switchOff(a)} disabled={bandWorking}
                title="{a} is vertical: STOP leaves it on and holding. The brake holds it once off.">Switch {a} off (brake holds)</button>
      {/each}
      {#if pendingApply}
        <button class="btn band-key" onclick={discardTune} disabled={bandWorking}
                title="Writes the gains from before run {pendingApply.run_id} back on {pendingApply.axes.join(', ')}. The drives stay off.">Discard tune: previous gains back</button>
      {/if}
      <!-- END stop-band keys -->
      <button class="btn" onclick={() => live.clearStop()}>Clear stop</button>
    </div>
    {#if bandError}
      <div class="banner stopped" role="alert">
        <strong>{bandError}</strong>
        <span class="spacer"></span>
        <button class="btn sm" onclick={() => (bandError = '')}>Dismiss</button>
      </div>
    {/if}
  {/if}
  {#if idleAlarms.length || live.alarmError}
    <div class="banner warn alarm" role="status">
      <div class="alarm-text">
        {#each alarmGroups(idleAlarms) as g (g.who)}
          <span><strong>{g.who} in alarm:</strong> {g.what}.</span>
          {#if g.hint}<details><summary>Details</summary><p>{g.hint}</p></details>{/if}
        {/each}
        {#if live.alarmError}<span class="err">{live.alarmError}</span>{/if}
        {#if idleAlarms.length}<span class="hint">Drive stays off until reset. Arming also resets.</span>{/if}
      </div>
      <span class="spacer"></span>
      {#if idleAlarms.length}
        <button class="btn" onclick={() => live.resetFaults()}>Reset alarm</button>
      {:else}
        <button class="btn sm quiet" onclick={() => (live.alarmError = '')}>Dismiss</button>
      {/if}
    </div>
  {/if}
  {#if looseTiming && !timingHidden && bus}
    <div class="notice timing" role="status">
      <strong>Cycle jitter too high.</strong>
      <span>Cycle {trim(bus.cycle_us, 0)} &micro;s, worst jitter {trim(bus.jitter_us_max, 0)} &micro;s{bus.realtime === false ? ', no real-time scheduling' : ''}. Drives can drop out with a sync alarm.</span>
      <details>
        <summary>Remedy</summary>
        <p>
          Grant real-time permissions (<a href={PERMISSIONS_URL} target="_blank" rel="noreferrer">docs/PERMISSIONS.md</a>),
          or set the bus cycle to 2000 &micro;s under Machine, Machine and bus.{bus.realtime_note ? ` Core: ${bus.realtime_note}.` : ''}
        </p>
      </details>
      <span class="spacer"></span>
      <button class="btn sm quiet" onclick={() => (timingSeen = bus ? { us: bus.jitter_us_max, cycle: bus.cycle_us } : null)}>Dismiss</button>
    </div>
  {/if}

  <main use:fitPage>
    {#key route.id}
      <View arg={route.arg} />
    {/key}
  </main>
</div>

<Dialog bind:open={quitOpen} title="Quit DJR A6 Autotune">
  <ul class="quit-list">
    {#if live.tuning}<li><strong>The run in progress is cancelled</strong> and the original gains are put back.</li>{/if}
    {#if live.connected}
      <li>Every axis is stopped and every drive is switched off{armedNames.length ? ` (${armedNames.join(', ')} armed now)` : ''}.</li>
      <li>The bus is closed.</li>
    {:else}
      <li>No drive is connected.</li>
    {/if}
    <li>The app closes. Start it again from the desktop shortcut or the menu.</li>
  </ul>
  {#if live.connected && live.axes.some((a) => a.armed && live.setup?.axes.find((s) => s.name === a.name)?.vertical)}
    <p class="note warn">A vertical axis is powered. It is switched off too: make sure it cannot drop.</p>
  {/if}
  {#if canRelease}
    <label class="check"><input type="checkbox" bind:checked={releaseBus} disabled={quitting} /> Hand drives back to LinuxCNC, so it can run again</label>
  {/if}
  {#if quitError}<p class="note error">{quitError}</p>{/if}
  {#snippet footer()}
    <button class="btn" onclick={() => (quitOpen = false)} disabled={quitting}>Back</button>
    <button class="btn primary" onclick={quit} disabled={quitting}>{quitting ? 'Quitting…' : 'Quit'}</button>
  {/snippet}
</Dialog>

<Dialog bind:open={pairing.asking} title="Pair this browser">
  <form id="pair-form" onsubmit={pairSubmit}>
    <p class="note">Pairing code: printed in the terminal where the app was started. The app's own window needs none. Until paired, this browser reads only.</p>
    <label class="check">Code <input type="text" bind:value={pairCode} autocomplete="off" spellcheck="false" maxlength="12" disabled={pairing.busy} /></label>
    {#if pairing.error}<p class="note error">{pairing.error}</p>{/if}
  </form>
  {#snippet footer()}
    <button class="btn" type="button" onclick={() => pairing.cancel()} disabled={pairing.busy}>Cancel</button>
    <button class="btn primary" type="submit" form="pair-form" disabled={pairing.busy || !pairCode.trim()}>{pairing.busy ? 'Pairing…' : 'Pair'}</button>
  {/snippet}
</Dialog>

{#if quitDone}
  <div class="gone" role="alertdialog" aria-label="The app has quit">
    <div>
      <h1>DJR A6 Autotune has quit</h1>
      <p>Every drive is off and the bus is closed.
        {#if quitDone.released}The bus is back with LinuxCNC: you can start LinuxCNC now.{/if}</p>
      {#if quitDone.bus_error}<p class="note error">The bus was not given back to LinuxCNC: {quitDone.bus_error}</p>{/if}
      {#if !quitDone.exiting}<p class="muted">This is a demo: the server keeps running.</p>{/if}
      <p class="muted">You can close this window. Start the app again from the desktop shortcut or the menu.</p>
    </div>
  </div>
{/if}

<style>
  .quit {
    flex: none; align-self: center; margin: 0 12px 0 4px; height: 34px; padding: 0 14px; cursor: pointer;
    border: 1px solid var(--edge); border-radius: var(--r); background: var(--panel-raised); color: var(--ink);
    font: 600 15px var(--sans);
  }
  .quit:hover { border-color: var(--ink); }
  .quit-list { margin: 0 0 10px; padding-left: 20px; display: grid; gap: 4px; }
  .gone {
    position: fixed; inset: 0; z-index: 1000; display: grid; place-items: center;
    background: var(--panel); color: var(--ink); text-align: center; padding: 24px;
  }
  .gone h1 { font-size: 34px; margin-bottom: 10px; }
  .gone p { font-size: 18px; margin: 6px 0; }
  .shell { height: 100%; display: flex; flex-direction: column; }
  main { flex: 1; min-height: 0; }

  .bar {
    height: var(--bar-h); flex: none; display: flex; align-items: stretch; gap: 0;
    padding-left: 18px; background: var(--panel-raised); border-bottom: 1px solid var(--edge);
  }
  .mark { display: flex; align-items: center; gap: 8px; color: var(--ink); text-decoration: none; margin-right: 22px; }
  .mark span { font-size: 21px; font-weight: 700; letter-spacing: 0.005em; }
  .mark svg { color: var(--blue); }

  nav { display: flex; align-items: stretch; min-width: 0; }
  nav a {
    position: relative; display: flex; align-items: center; gap: 7px; padding: 0 12px;
    color: var(--ink-2); text-decoration: none; font-size: 16px; font-weight: 500; white-space: nowrap;
  }
  nav a:hover { color: var(--ink); background: var(--panel); }
  nav a[aria-current='page'] { color: var(--ink); font-weight: 600; }
  nav a[aria-current='page']::after { content: ''; position: absolute; left: 8px; right: 8px; bottom: -1px; height: 4px; background: var(--ink); }
  nav a:focus-visible { box-shadow: inset 0 0 0 2px var(--blue); border-radius: 0; }
  .steps a { font-size: 17px; font-weight: 600; color: var(--ink); padding: 0 10px; }
  .steps .n {
    width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; flex: none;
    font-size: 12px; font-weight: 700; border: 1.5px solid var(--ink-2); color: var(--ink-2);
  }
  .steps a[aria-current='page'] .n { background: var(--ink); border-color: var(--ink); color: #fff; }
  .steps a.done .n { background: var(--green); border-color: var(--green); color: #fff; }
  .join { align-self: center; width: 14px; height: 2px; background: var(--edge); flex: none; }
  .tools { margin-left: 18px; padding-left: 8px; border-left: 1px solid var(--rule); }
  .tools a { font-size: 15px; padding: 0 9px; color: var(--ink-3); }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--amber-fill); border: 1px solid var(--amber); }

  .bus { margin-left: auto; display: flex; align-items: center; gap: 10px; padding: 0 14px; font-size: 15px; white-space: nowrap; min-width: 0; }
  .chip { position: relative; }
  .chip summary {
    list-style: none; cursor: pointer; display: flex; align-items: center; gap: 8px; height: 32px; padding: 0 10px;
    border: 1px solid var(--rule); border-radius: 16px; background: var(--well); font-weight: 500;
  }
  .chip summary::-webkit-details-marker { display: none; }
  .chip summary:hover { border-color: var(--ink-3); }
  .chip.trouble summary { border-color: var(--stop); background: var(--red-wash); }
  .pop {
    position: absolute; right: 0; top: 40px; z-index: 30; margin: 0; padding: 10px 14px; min-width: 250px;
    display: grid; grid-template-columns: auto 1fr; gap: 4px 18px; font-size: 14.5px;
    background: var(--well); border: 1px solid var(--ink-2); border-radius: var(--r); box-shadow: 0 10px 28px rgba(0, 0, 0, 0.22);
  }
  .pop dt { color: var(--ink-3); }
  .pop dd { margin: 0; text-align: right; font-size: 13.5px; }
  .pop dd:not(.num) { font-size: 14.5px; font-weight: 500; }
  .pop dd.bad { color: var(--stop-deep); font-weight: 700; }
  .pop dd.warn { color: var(--amber); font-weight: 700; }
  .notice {
    flex: none; display: flex; align-items: baseline; gap: 10px; padding: 5px 16px 5px 20px; font-size: 15px;
    background: var(--amber-wash); border-bottom: 1px solid #e2c988; box-shadow: inset 4px 0 0 var(--amber-fill);
  }
  .notice .spacer { flex: 1; }
  .notice details { min-width: 0; }
  .notice summary { cursor: pointer; color: var(--blue); width: max-content; }
  .notice details[open] { flex-basis: 100%; order: 9; }
  .notice details p { font-size: 14px; color: var(--ink-2); max-width: 110ch; padding: 2px 0 4px; }
  .notice:has(details[open]) { flex-wrap: wrap; }
  .stop {
    flex: none; width: 200px; border: 0; border-left: 6px solid var(--amber-fill);
    background: var(--stop); color: #fff; cursor: pointer;
    display: grid; grid-template-columns: auto auto; grid-template-rows: auto auto;
    align-content: center; justify-content: center; column-gap: 12px; row-gap: 3px;
    font-weight: 700; letter-spacing: 0.04em; overflow: hidden;
  }
  .stop .stop-main { font-size: 26px; line-height: 1; grid-row: 1; grid-column: 1; }
  .stop .stop-sub { font-size: 11px; line-height: 1; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.9; white-space: nowrap; grid-row: 2; grid-column: 1; }
  .stop kbd { grid-row: 1 / span 2; grid-column: 2; align-self: center; }
  .stop:hover { background: var(--stop-deep); }
  .stop:active { background: #7d150d; }
  .stop:focus-visible { box-shadow: inset 0 0 0 3px #fff; border-radius: 0; }
  .stop kbd { font: 400 12px var(--num); border: 1px solid rgba(255, 255, 255, 0.6); border-radius: 2px; padding: 2px 5px; }
  /* Always a filled red stop button, connected or not (Jon, 2026-12-24). */
  .stop.idle { background: var(--stop-deep); }
  .stop.idle:hover { background: #7d150d; }

  .simband {
    flex: none; display: flex; align-items: center; gap: 18px; min-height: 46px; padding: 4px 16px 4px 0;
    background: var(--blue); color: #fff; font-size: 16px;
  }
  .simband strong {
    align-self: stretch; display: flex; align-items: center; padding: 0 22px 0 52px; font-size: 26px; font-weight: 700; letter-spacing: 0.22em;
    background: repeating-linear-gradient(135deg, rgb(255 255 255 / 0.16) 0 9px, transparent 9px 18px) left / 36px 100% no-repeat, var(--blue-deep);
  }
  .simband .spacer { flex: 1; }
  .simband .err { font-weight: 600; color: #ffd9d4; }
  .banner { flex: none; display: flex; align-items: center; gap: 12px; padding: 8px 24px; font-size: 16px; }
  .banner .spacer { flex: 1; }
  .banner.stopped { background: var(--stop); color: #fff; position: relative; padding-left: 52px; min-height: 52px; }
  .banner.stopped strong { font-size: 18px; font-weight: 600; }
  .banner.stopped .band-key { background: #fff; color: var(--stop); border-color: #fff; font-weight: 700; }
  .banner.warn { background: var(--amber-fill); color: var(--ink); }
  .banner.alarm { border-bottom: 1px solid var(--amber); }
  .alarm-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .alarm-text .hint { font-size: 14px; color: var(--ink-2); }
  .alarm-text .err { font-weight: 600; }
  .alarm-text summary { cursor: pointer; color: var(--blue); width: max-content; font-size: 14px; }
  .alarm-text details p { font-size: 14px; color: var(--ink-2); max-width: 110ch; padding: 2px 0 4px; }
  .hazard { position: absolute; left: 0; top: 0; bottom: 0; width: 36px;
    background: repeating-linear-gradient(135deg, #111 0 9px, var(--amber-fill) 9px 18px); }

  @media (max-width: 1500px) {
    .bar { padding-left: 12px; }
    .mark { margin-right: 12px; }
    .mark span { font-size: 19px; }
    .steps a { padding: 0 8px; font-size: 16px; }
    .tools { margin-left: 10px; padding-left: 4px; }
    .tools a { padding: 0 7px; font-size: 14.5px; }
    .bus { padding: 0 10px; gap: 7px; }
    .stop { width: 132px; column-gap: 8px; }
    .stop .stop-main { font-size: 22px; }
    .stop .stop-sub { font-size: 9.5px; letter-spacing: 0.04em; }
  }
  /* Narrow windows: the name gives way first, then the key hint. */
  @media (max-width: 1240px) {
    .mark span { display: none; }
    .mark { margin-right: 6px; }
    .tools { margin-left: 4px; }
  }
  @media (max-width: 1100px) {
    .stop kbd { display: none; }
    .stop { width: 108px; }
    .steps a { padding: 0 6px; font-size: 15px; }
    .tools a { padding: 0 5px; font-size: 14px; }
    .join { width: 8px; }
    .bus { padding: 0 8px; }
  }
</style>
