<script lang="ts">
  import { live } from './lib/live.svelte';
  import { alarmGroups, jitterLevel, num, stopReason, trim } from './lib/fmt';
  import { progress } from './lib/draft.svelte';
  import Readouts from './components/Readouts.svelte';
  import Connect from './screens/Connect.svelte';
  import Setup from './screens/Setup.svelte';
  import Jog from './screens/Jog.svelte';
  import Tune from './screens/Tune.svelte';
  import Params from './screens/Params.svelte';
  import Limits from './screens/Limits.svelte';
  import Runs from './screens/Runs.svelte';
  import Compare from './screens/Compare.svelte';

  // The three steps are the whole first-time path, in order. The tools are
  // there when you want them and never in the way.
  const ROUTES = [
    { id: 'connect', label: 'Connect', view: Connect, step: 1 },
    { id: 'setup', label: 'Set up', view: Setup, step: 2 },
    { id: 'tune', label: 'Tune', view: Tune, step: 3 },
    { id: 'compare', label: 'Compare', view: Compare, step: 0 },
    { id: 'jog', label: 'Jog', view: Jog, step: 0 },
    { id: 'params', label: 'Drive parameters', view: Params, step: 0 },
    { id: 'limits', label: 'Limits', view: Limits, step: 0 },
    { id: 'runs', label: 'History', view: Runs, step: 0 },
  ];
  const STEPS = ROUTES.filter((r) => r.step);
  const TOOLS = ROUTES.filter((r) => !r.step);
  const done = (id: string) =>
    id === 'connect' ? live.connected : id === 'setup' ? live.connected && progress.setupSaved : id === 'tune' ? !!live.tuneDone : false;

  const parse = () => {
    const [id, arg] = location.hash.replace(/^#\/?/, '').split('/');
    return { id: ROUTES.some((r) => r.id === id) ? id : 'connect', arg: arg ? decodeURIComponent(arg) : '' };
  };
  let route = $state(parse());
  window.addEventListener('hashchange', () => (route = parse()));
  const current = $derived(ROUTES.find((r) => r.id === route.id)!);
  const View = $derived(current.view);

  const bus = $derived(live.status?.bus);
  const jit = $derived(bus ? jitterLevel(bus.jitter_us_max, bus.cycle_us) : 'ok');
  const fallback = $derived(live.status?.fallback ? live.status.fallback_reason || 'The real-time core is not loaded.' : '');
  let fallbackSeen = $state('');
  const alarms = $derived(live.status?.alarms ?? []);
  // Drives in alarm, except the one the stop bar already names: none can be switched on until reset.
  const idleAlarms = $derived(alarms.filter((a) => a.active && !(live.stopLatched && a.slave === bus?.stop_slave)));
  // A "still in alarm" message is stale once no drive reports a fault (an arm reset it) or the bus
  // is gone. The drives' own fault bits, not the alarm list: a new alarm stays out of that list for
  // its first 0.5 s, which would wipe "went back into alarm right after the reset".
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

  $effect(() => { document.title = `${current.label} | DJR A6 Autotune`; });
</script>

<div class="shell">
  <header class="bar">
    <a class="mark" href="#/connect" aria-label="DJR A6 Autotune">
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
          {#if r.id === 'tune' && live.tuning}<span class="dot" title="A run is in progress"></span>{/if}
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
        <span class="tag bad">Server not answering</span>
      {:else if live.connected && bus}
        <details class="chip" bind:this={chip} class:trouble={!bus.in_op || !bus.wkc_ok || jit === 'bad'}>
          <summary title="Connection details">
            <span class="lamp green" class:on={bus.in_op && bus.wkc_ok}></span>
            <span>{live.axes.length} {live.axes.length === 1 ? 'drive' : 'drives'}</span>
            {#if live.status?.replay}<span class="tag" title="Tuning runs recorded on a real mill. Nothing moves.">replay</span>
            {:else if live.status?.sim}<span class="tag" title="Simulated drives. Nothing moves.">simulator</span>{/if}
            {#if !bus.in_op}<span class="tag bad">offline</span>{/if}
            {#if bus.realtime === false}<span class="tag warn" title="The cycle loop is not running with real-time scheduling, so timing is not guaranteed.">not real-time</span>{/if}
            {#if jit !== 'ok'}<span class="tag {jit}" title={jit === 'warn' ? 'The worst cycle was late by over a quarter of the cycle time.' : 'The worst cycle was late by over half the cycle time: cycles are being missed.'}>timing {trim(bus.jitter_us_max, 0)} &micro;s</span>{/if}
          </summary>
          <dl class="pop">
            <dt>Network card</dt><dd class="num">{live.status?.interface}</dd>
            <dt>State</dt><dd class:bad={!bus.in_op}>{bus.in_op ? 'OP' : 'not in OP'}</dd>
            <dt>Cycle</dt><dd class="num">{trim(bus.cycle_us, 0)} &micro;s</dd>
            <dt>Jitter, worst</dt><dd class="num {jit}">{num(bus.jitter_us_max, 1)} &micro;s</dd>
            <dt>Jitter, RMS</dt><dd class="num">{num(bus.jitter_us_rms, 1)} &micro;s</dd>
            <dt>Working counter</dt><dd class:bad={!bus.wkc_ok}>{bus.wkc_ok ? 'OK' : 'wrong'}</dd>
            <dt>Mode</dt><dd>{live.status?.replay ? 'Replay of recorded runs' : live.status?.sim ? (live.status?.fallback ? 'Simulator, no real-time core' : 'Simulator') : 'Hardware'}</dd>
          </dl>
        </details>
      {:else}
        <span class="lamp"></span><span class="muted">Not connected</span>
      {/if}
    </div>
    <button class="stop" class:idle={!live.connected && !live.capturing} onclick={() => live.stop()} aria-keyshortcuts="Escape"
      title="Stop every axis, switch the drives off, end any run (Esc). The machine's E-stop is still the real stop.">
      <span class="stop-main">STOP</span>
      <span class="stop-sub">all axes off</span>
      <kbd>Esc</kbd>
    </button>
  </header>

  {#if live.connected || (!live.wsUp && live.everUp)}<Readouts />{/if}

  <!-- START test-branch banner (REVERT: delete this block when mill-test is merged into main) -->
  <div class="notice" role="status">
    <strong>Test branch.</strong>
    <span>Untested on real drives. jonathan tests it first. Keep a hand on the E-stop.</span>
  </div>
  <!-- END test-branch banner -->

  {#if !live.wsUp && live.everUp}
    <div class="banner warn" role="status">
      <strong>Lost contact with the DJR A6 Autotune server.</strong>
      <span>Values on screen are stale. Trying again every few seconds. If an axis is moving, use the machine's E-stop.</span>
    </div>
  {/if}
  {#if live.status?.replay}
    <div class="notice replay" role="status">
      <strong>Replay.</strong>
      <span>Runs recorded on a real mill. The live readouts and scope are simulated. Nothing moves.</span>
    </div>
  {/if}
  {#if fallback && fallbackSeen !== fallback}
    <div class="notice" role="status">
      <strong>Simulator only.</strong>
      <span>The real-time core is not loaded, so real drives cannot be opened from this session.</span>
      <details><summary>Why</summary><p>{fallback}</p></details>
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
      <span>Nothing moves until you clear it. Check the machine first. Clear stop also resets a drive in alarm.</span>
      <span class="spacer"></span>
      <button class="btn" onclick={() => live.clearStop()}>Clear stop</button>
    </div>
  {/if}
  {#if idleAlarms.length || live.alarmError}
    <div class="banner warn alarm" role="status">
      <div class="alarm-text">
        {#each alarmGroups(idleAlarms) as g (g.who)}
          <span><strong>{g.who} in alarm:</strong> {g.what}.</span>
          {#if g.hint}<details><summary>What it means</summary><p>{g.hint}</p></details>{/if}
        {/each}
        {#if live.alarmError}<span class="err">{live.alarmError}</span>{/if}
        {#if idleAlarms.length}<span class="hint">No switching on until reset. Arming resets too.</span>{/if}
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
      <strong>Timing too loose.</strong>
      <span>A {trim(bus.cycle_us, 0)} &micro;s cycle ran up to {trim(bus.jitter_us_max, 0)} &micro;s late{bus.realtime === false ? ', without real-time scheduling' : ''}. Drives can drop out with a sync alarm.</span>
      <details>
        <summary>How to fix</summary>
        <p>
          Give the app real-time permissions (<a href={PERMISSIONS_URL} target="_blank" rel="noreferrer">docs/PERMISSIONS.md</a>),
          or set a 2000 &micro;s bus cycle in Set up.{bus.realtime_note ? ` The core says: ${bus.realtime_note}.` : ''}
        </p>
      </details>
      <span class="spacer"></span>
      <button class="btn sm quiet" onclick={() => (timingSeen = bus ? { us: bus.jitter_us_max, cycle: bus.cycle_us } : null)}>Dismiss</button>
    </div>
  {/if}

  <main>
    {#key route.id}
      <View arg={route.arg} />
    {/key}
  </main>
</div>

<style>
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
    align-content: center; justify-content: center; column-gap: 12px; row-gap: 0;
    font-weight: 700; letter-spacing: 0.04em;
  }
  .stop .stop-main { font-size: 30px; line-height: 1; grid-row: 1; grid-column: 1; }
  .stop .stop-sub { font-size: 12px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.9; grid-row: 2; grid-column: 1; }
  .stop kbd { grid-row: 1 / span 2; grid-column: 2; align-self: center; }
  .stop:hover { background: var(--stop-deep); }
  .stop:active { background: #7d150d; }
  .stop:focus-visible { box-shadow: inset 0 0 0 3px #fff; border-radius: 0; }
  .stop kbd { font: 400 12px var(--num); border: 1px solid rgba(255, 255, 255, 0.6); border-radius: 2px; padding: 2px 5px; }
  .stop.idle { background: var(--panel-raised); color: var(--stop-deep); border-left: 1px solid var(--edge); box-shadow: inset 0 -4px 0 var(--stop); }
  .stop.idle kbd { border-color: var(--stop-deep); }
  .stop.idle:hover { background: var(--red-wash); }

  .banner { flex: none; display: flex; align-items: center; gap: 12px; padding: 8px 24px; font-size: 16px; }
  .banner .spacer { flex: 1; }
  .banner.stopped { background: var(--stop); color: #fff; position: relative; padding-left: 52px; min-height: 52px; }
  .banner.stopped strong { font-size: 18px; font-weight: 600; }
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
    .stop .stop-main { font-size: 24px; }
    .stop .stop-sub { font-size: 10px; letter-spacing: 0.04em; white-space: nowrap; }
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
