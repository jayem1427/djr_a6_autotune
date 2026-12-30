<script lang="ts">
  // A circle run (two axes interpolating): the ballbar plot of the circles,
  // three readouts, and when the run matched the lags, what changed on which
  // drive and every step tried. The full per-move table (diagonals too) is
  // under Details. Used live on the Tune run screen and from History.
  import BallbarPlot from './BallbarPlot.svelte';
  import ContourView from './ContourView.svelte';
  import CircleScope from './CircleScope.svelte';
  import { live } from '../lib/live.svelte';
  import { num } from '../lib/fmt';
  import type { ContourReport, ContourResult, MatchResult } from '../lib/types';

  let { results, report = null, after = null, match = null, axes, unit = 'mm', running = false }: {
    results: ContourResult[]; report?: ContourReport | null; after?: ContourReport | null;
    match?: MatchResult | null; axes: string[]; unit?: string; running?: boolean;
  } = $props();

  const ROLE: Record<string, [string, string, number]> = {
    speed_ff_filter_hz: ['C01.15 speed FF filter', 'Hz', 0],
    speed_ff_pct: ['C01.14 speed FF', '%', 1],
    pos_gain_rad_s: ['C01.00 position gain', 'rad/s', 1],
  };
  const STEP: Record<string, string> = { filter: 'FF filter', ff: 'FF %', kp: 'Position gain' };

  const scored = $derived(results.filter((r) => r.scored));
  const phaseOf = (r: ContourResult) => r.phase ?? 'before';
  // Feeds the circles ran at, by feed factor, slowest first.
  const feeds = $derived.by(() => {
    const m = new Map<string, number>();
    for (const r of scored) if (r.kind === 'circle' && phaseOf(r) === 'before') {
      const key = String(r.feed_factor ?? r.feed.toFixed(3));
      m.set(key, Math.min(m.get(key) ?? Infinity, r.feed));
    }
    return [...m.entries()].sort((a, b) => a[1] - b[1]);
  });
  let feedKey = $state('');
  const key = $derived(feeds.some(([k]) => k === feedKey) ? feedKey : (feeds.find(([k]) => k === '1')?.[0] ?? feeds[feeds.length - 1]?.[0] ?? ''));
  const at = (r: ContourResult) => String(r.feed_factor ?? r.feed.toFixed(3)) === key;

  const lastPair = (list: ContourResult[]) => {
    const last = (v: ContourResult[]) => v[v.length - 1];
    const cw = last(list.filter((r) => r.clockwise)), ccw = last(list.filter((r) => !r.clockwise));
    return [ccw, cw].filter((r): r is ContourResult => !!r);
  };
  const circlesOf = (phase: string) => scored.filter((r) => r.kind === 'circle' && phaseOf(r) === phase);
  // What the plot shows: after the verify pass, the new circles over the old;
  // while matching, the latest trial over the measure pass; else the measure pass.
  const view = $derived.by(() => {
    const before = lastPair(circlesOf('before').filter(at));
    const verify = lastPair(circlesOf('after').filter(at));
    if (verify.length) return { now: verify, ghost: before, what: 'after matching' };
    const trial = lastPair(circlesOf('match'));
    if (trial.length && running) return { now: trial, ghost: lastPair(circlesOf('before').filter((r) => r.feed_factor === 1)), what: trial[0].label ?? 'matching' };
    return { now: before, ghost: [] as ContourResult[], what: '' };
  });
  const shownFeed = $derived(view.now[0]?.feed);
  // One scale for before and after so the two can be compared by eye.
  const sharedScale = $derived.by(() => {
    if (!view.ghost.length) return 0;
    let peak = 0;
    for (const r of [...view.now, ...view.ghost]) peak = Math.max(peak, r.contour_peak ?? 0);
    const um = (peak * 1000 * 1.05) / 2;
    const e = Math.pow(10, Math.floor(Math.log10(Math.max(um, 1e-3))));
    const m = um / e;
    return (m > 5 ? 10 : m > 2 ? 5 : m > 1 ? 2 : 1) * e;
  });

  // ---- readouts
  const um = (v?: number | null) => (v === undefined || v === null || !isFinite(v) ? '–' : num(v * 1000, 1));
  const ms = (v?: number | null) => (v === undefined || v === null || !isFinite(v) ? '–' : num(v * 1000, 2));
  const mismatch = (t?: [number, number]) => (t ? Math.abs(t[0] - t[1]) : undefined);
  const peakOf = (rs: ContourResult[]) => (rs.length ? Math.max(...rs.map((r) => r.contour_peak ?? 0)) : undefined);
  // Lags of the measure pass: the matcher's baselines, else the report, else the diagonals so far.
  const tauBefore = $derived.by((): [number, number] | undefined => {
    if (match?.before) return match.before.tau;
    if (report?.tau && (report.tau[0] || report.tau[1])) return report.tau;
    const d = scored.filter((r) => r.kind === 'diagonal' && phaseOf(r) === 'before' && r.tau);
    if (!d.length) return undefined;
    return [d.reduce((a, r) => a + r.tau![0], 0) / d.length, d.reduce((a, r) => a + r.tau![1], 0) / d.length];
  });
  const lagBefore = $derived(mismatch(tauBefore));
  const lagAfter = $derived(match?.after && match.status === 'matched' ? mismatch(match.after.tau) : undefined);
  const circBefore = $derived(peakOf(circlesOf('before').filter(at)));
  const circAfter = $derived(peakOf(circlesOf('after').filter(at)));
  const lead = $derived.by(() => {
    const t = (match?.status === 'matched' ? match?.after?.tau : null) ?? tauBefore;
    if (!t || Math.abs(t[0] - t[1]) < 1e-6) return '';
    return t[0] < t[1] ? axes[0] : axes[1];
  });
  const gain = (a?: number, b?: number) => (a && b !== undefined && a > 0 ? Math.round((1 - b / a) * 100) : undefined);
  const changes = $derived(Object.entries(match?.changes ?? {}).flatMap(([ax, roles]) => Object.entries(roles).map(([role, [a, b]]) => ({ ax, role, a, b }))));
  const MATCH_TEXT: Record<string, string> = {
    matched: 'Lags matched', already_matched: 'Already matched', no_change: 'No change kept',
    failed: 'Starting gains restored', cancelled: 'Starting gains restored',
  };
</script>

<div class="cv">
  <div class="plotcol">
    <div class="screen glass">
      <BallbarPlot circles={view.now} ghost={view.ghost} {axes} scaleUm={sharedScale}
        caption={shownFeed ? `${num(shownFeed, 1)} ${unit}/s${view.what ? `, ${view.what}` : ''}` : ''} />
    </div>
    {#if feeds.length > 1}
      <div class="seg feeds" role="group" aria-label="Circle feed">
        {#each feeds as [k, f]}
          <button aria-pressed={k === key} onclick={() => (feedKey = k)}><span class="num">{num(f, 0)}</span><span class="unit">{unit}/s</span></button>
        {/each}
      </div>
    {/if}
  </div>

  <div class="side">
    <div class="tiles">
      <div class="tile">
        <span class="lbl">Circle error, peak</span>
        <span class="val num">{um(circBefore)}<span class="u">µm</span></span>
        {#if circAfter !== undefined}
          <span class="to num"><span class="arrow">→</span>{um(circAfter)}<span class="u">µm</span>
            {#if gain(circBefore, circAfter) !== undefined}<span class="pct" class:good={(gain(circBefore, circAfter) ?? 0) > 0}>{(gain(circBefore, circAfter) ?? 0) > 0 ? '−' : '+'}{Math.abs(gain(circBefore, circAfter) ?? 0)} %</span>{/if}
          </span>
        {/if}
      </div>
      <div class="tile">
        <span class="lbl">Lag difference</span>
        <span class="val num">{ms(lagBefore)}<span class="u">ms</span></span>
        {#if lagAfter !== undefined}
          <span class="to num"><span class="arrow">→</span>{ms(lagAfter)}<span class="u">ms</span></span>
        {/if}
      </div>
      <div class="tile">
        <span class="lbl">Leading axis</span>
        <span class="val">{lead || (lagBefore !== undefined ? 'even' : '–')}</span>
        {#if match}<span class="tag {match.status === 'matched' ? 'ok' : match.status === 'failed' || match.status === 'cancelled' ? 'bad' : 'info'}">{MATCH_TEXT[match.status] ?? match.status}</span>{/if}
      </div>
    </div>

    <section class="errs" aria-label="Following error per axis">
      <div class="eh"><strong>Following error, {axes.join(' and ')}</strong><span class="small muted">{running ? 'live' : view.now.length ? `the ${view.now.length === 2 ? 'two circles' : 'circle'} on the plot` : ''}</span></div>
      <div class="screen glass scope">
        {#if running}
          <CircleScope {axes} errUnit="µm" liveBufs={() => axes.map((a) => live.scope[a])} />
        {:else}
          <CircleScope {axes} errUnit="µm" moves={view.now} />
        {/if}
      </div>
    </section>

    {#if changes.length}
      {#if match && (match.status === 'failed' || match.status === 'cancelled')}
        <p class="small muted">Written during the run, then put back: {match.restored ?? 'starting gains written back'}.</p>
      {/if}
      <table class="data" aria-label="Parameters written">
        <thead><tr><th>Drive</th><th>Parameter</th><th class="r">Before</th><th class="r">After</th></tr></thead>
        <tbody>
          {#each changes as c}
            {@const r = ROLE[c.role] ?? [c.role, '', 2]}
            <tr>
              <td class="nm">{c.ax}</td><td>{r[0]}</td>
              <td class="r num">{num(c.a, r[2])}<span class="unit">{r[1]}</span></td>
              <td class="r num strong">{num(c.b, r[2])}<span class="unit">{r[1]}</span></td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}

    {#if match?.trials?.length}
      <ol class="trials" aria-label="Matching steps">
        {#each match.trials as t}
          <li class:kept={t.kept}>
            <span class="mark" aria-hidden="true">{t.kept ? '✓' : '↺'}</span>
            <span class="what"><strong>{t.axis}</strong> {STEP[t.step] ?? t.step} <span class="num">{num(t.before, ROLE[t.role]?.[2] ?? 1)} → {num(t.after, ROLE[t.role]?.[2] ?? 1)}</span></span>
            <span class="num res">Δτ {ms(Math.abs(t.mismatch))} ms</span>
            <span class="why">{t.kept ? 'kept' : `written back, ${t.why}`}</span>
          </li>
        {/each}
      </ol>
    {:else if running && match === null && results.some((r) => r.phase === 'match')}
      <p class="small muted">Matching: baselines first, then one parameter at a time.</p>
    {/if}

    {#if (after ?? report)?.summary?.length}
      <div class="said">
        {#each (after ?? report)!.summary as s}<p>{s}</p>{/each}
      </div>
    {/if}


    <details class="more">
      <summary>All moves: diagonals and circles per feed</summary>
      <ContourView results={results.filter((r) => phaseOf(r) !== 'match')} report={after ?? report} {axes} {unit} />
    </details>
  </div>
</div>

<style>
  .cv { display: grid; grid-template-columns: minmax(300px, 480px) minmax(0, 1fr); gap: 20px; align-items: start; }
  .plotcol { display: grid; gap: 8px; }
  .glass { aspect-ratio: 1 / 1; height: auto; min-height: 280px; padding: 0; overflow: hidden; }
  .feeds { justify-self: center; }
  .feeds button { min-width: 84px; }
  .side { display: grid; gap: 14px; min-width: 0; align-content: start; }
  .tiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
  .tile {
    display: grid; gap: 2px; align-content: start; padding: 10px 12px 12px;
    background: var(--panel-raised); border: 1px solid var(--rule); border-top: 3px solid var(--ink);
    border-radius: var(--r); min-width: 0;
  }
  .lbl { font-size: 13px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--ink-3); }
  .val { font-size: 30px; line-height: 1.1; color: var(--ink); white-space: nowrap; }
  .u { font-size: 14px; color: var(--ink-3); margin-left: 4px; }
  .to { font-size: 20px; color: var(--green); white-space: nowrap; }
  .arrow { color: var(--ink-3); margin-right: 6px; }
  .pct { font-size: 13px; margin-left: 8px; padding: 1px 6px; border-radius: 10px; background: var(--red-wash); color: var(--stop-deep); }
  .pct.good { background: var(--green-wash); color: var(--green); }
  .tile .tag { justify-self: start; margin-top: 4px; }
  .strong { font-weight: 700; }
  .trials { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
  .trials li {
    display: grid; grid-template-columns: 22px minmax(0, 1fr) auto auto; gap: 10px; align-items: baseline;
    padding: 5px 8px; border-left: 3px solid var(--rule); background: var(--well); font-size: 14.5px;
  }
  .trials li.kept { border-left-color: var(--green); }
  .mark { color: var(--ink-3); font-weight: 700; }
  .kept .mark { color: var(--green); }
  .res { color: var(--ink-2); }
  .why { color: var(--ink-3); font-size: 13.5px; }
  .errs { display: grid; gap: 4px; }
  .eh { display: flex; align-items: baseline; gap: 10px; }
  .eh strong { font-size: 15px; font-weight: 600; }
  .glass.scope { aspect-ratio: auto; height: clamp(170px, 26vh, 260px); min-height: 0; padding: 0; }
  .said { display: grid; gap: 6px; }
  .said p { font-size: 15px; }
  .more summary { cursor: pointer; font-weight: 600; color: var(--blue); padding: 4px 0; }
  .more[open] summary { margin-bottom: 10px; }
  @media (max-width: 1100px) { .cv { grid-template-columns: minmax(260px, 380px) minmax(0, 1fr); } .val { font-size: 24px; } }
  @media (max-width: 860px) { .cv { grid-template-columns: 1fr; } }
</style>
