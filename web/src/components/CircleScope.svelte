<script lang="ts">
  // Following error of the two axes of a circle run, each on its own lane
  // (issue #17), in the scope style of the Live scope: dotted graticule, scale
  // per division next to the channel name, zero marker on the left edge.
  //
  // Live (`liveBufs` given): the last seconds of the 100 Hz scope stream, newest at
  // the right. Finished (`moves` given): the recorded moves shown on the
  // polar plot, one after the other, cmd − actual per sample.
  import Canvas from './Canvas.svelte';
  import { C, FONT, chLabel, graticule, line, perDiv, text } from '../lib/plot';
  import { trim } from '../lib/fmt';
  import type { ScopeBuf } from '../lib/live.svelte';
  import type { ContourResult } from '../lib/types';

  let { axes, errUnit = 'µm', liveBufs = null, moves = [] }: {
    axes: string[]; errUnit?: string;
    /** Live: the scope rings of the two axes, read again on every frame. */
    liveBufs?: (() => (ScopeBuf | undefined)[]) | null;
    moves?: ContourResult[];
  } = $props();

  type Series = { n: number; at: (i: number) => number; dt: number; seconds: number };
  const COLORS = [C.ch1, C.ch2];

  const recorded = $derived.by((): Series[] => {
    if (liveBufs) return [];
    const xs: number[] = [], ys: number[] = [];
    let dt = 0.001;
    for (const m of moves) {
      const t = m.trace;
      if (!t?.cmd_x?.length) continue;
      dt = t.step || dt;
      for (let i = 0; i < t.cmd_x.length; i++) { xs.push(t.cmd_x[i] - t.pos_x[i]); ys.push(t.cmd_y[i] - t.pos_y[i]); }
    }
    return [xs, ys].map((v) => ({ n: v.length, at: (i: number) => v[i], dt, seconds: v.length * dt }));
  });
  const moveEnds = $derived.by(() => {
    const out: number[] = [];
    let n = 0;
    for (const m of moves) { if (m.trace?.cmd_x?.length) { n += m.trace.cmd_x.length; out.push(n); } }
    return out;
  });

  function draw(ctx: CanvasRenderingContext2D, w: number, h: number) {
    const NX = 12;
    const b = { x: 12, y: 28, w: w - 24, h: h - 28 - 22 };
    const laneH = b.h / 2;
    const boxes = [0, 1].map((k) => ({ x: b.x, y: b.y + k * laneH, w: b.w, h: laneH }));
    for (const bx of boxes) graticule(ctx, bx, NX, 2);
    let lx = b.x;
    const live = !!liveBufs;
    const bufs = liveBufs?.() ?? null;
    const series: (Series | null)[] = live
      ? [0, 1].map((k) => {
        const r = bufs?.[k];
        return r ? { n: r.ferr.n, at: (i: number) => r.ferr.at(i), dt: r.dt, seconds: r.ferr.data.length * r.dt } : null;
      })
      : recorded;
    const cap = live ? Math.max(1, ...[0, 1].map((k) => bufs?.[k]?.ferr.data.length ?? 1)) : Math.max(1, series[0]?.n ?? 1);
    const seconds = live ? (series.find((s) => s)?.seconds ?? 12) : (series[0]?.seconds ?? 0);
    // one scale for both lanes, so X and Y can be compared by eye
    let maxAbs = 0;
    for (const s of series) if (s) for (let i = 0; i < s.n; i++) maxAbs = Math.max(maxAbs, Math.abs(s.at(i) * 1000));
    const sc = perDiv(maxAbs, 0.85);
    // move boundaries of a recorded run: thin ticks at the top of each lane
    if (!live && moveEnds.length > 1) {
      ctx.strokeStyle = C.dim; ctx.lineWidth = 1;
      for (const e of moveEnds.slice(0, -1)) {
        const x = b.x + (e / cap) * b.w;
        ctx.beginPath(); ctx.moveTo(x, b.y); ctx.lineTo(x, b.y + b.h); ctx.setLineDash([2, 4]); ctx.stroke(); ctx.setLineDash([]);
      }
    }
    for (let k = 0; k < 2; k++) {
      const s = series[k], box = boxes[k], color = COLORS[k];
      const y0 = box.y + box.h / 2, div = box.h / 2;
      if (s && s.n > 1) {
        const used = live ? (s.n / cap) * b.w : b.w;
        line(ctx, { x: box.x + b.w - used, y: box.y, w: used, h: box.h }, s.n, (i) => s.at(i) * 1000, (v) => y0 - (v / sc) * div, color, 1.3);
      } else {
        text(ctx, 'No data', box.x + box.w / 2, y0, C.dim, FONT(13), 'center', 'middle');
      }
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.moveTo(b.x - 10, y0 - 5); ctx.lineTo(b.x - 2, y0); ctx.lineTo(b.x - 10, y0 + 5); ctx.closePath(); ctx.fill();
      lx += chLabel(ctx, lx, 17, `${axes[k] ?? (k ? 'Y' : 'X')} ERR`, `${trim(sc, 6)} ${errUnit}/div`, color);
    }
    if (live) {
      text(ctx, `−${trim(seconds, 0)} s`, b.x, h - 6, C.dim, FONT(11));
      text(ctx, `${trim(seconds / NX, 2)} s/div`, b.x + b.w / 2, h - 6, C.dim, FONT(11), 'center');
      text(ctx, 'now', b.x + b.w, h - 6, C.dim, FONT(11), 'right');
    } else {
      text(ctx, `${moveEnds.length} ${moveEnds.length === 1 ? 'move' : 'moves'}`, b.x, h - 6, C.dim, FONT(11));
      text(ctx, `${trim(seconds / NX, 2)} s/div`, b.x + b.w / 2, h - 6, C.dim, FONT(11), 'center');
      text(ctx, `${trim(seconds, 1)} s`, b.x + b.w, h - 6, C.dim, FONT(11), 'right');
    }
  }
</script>

<Canvas {draw} live={!!liveBufs} label="Following error of {axes.join(' and ')}" />
