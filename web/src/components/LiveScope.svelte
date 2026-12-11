<script lang="ts">
  // The live picture of a run: commanded and actual position on one lane,
  // building up as the axis moves, with the following error under it.
  //
  // On a 40 mm stroke the two position lines are micrometres apart, which is
  // less than a pixel. `magnify` draws the actual line with its distance from
  // the command multiplied by a round factor, and says so in the label. The
  // error lane below is always the true value.
  import Canvas from './Canvas.svelte';
  import { C, FONT, chLabel, graticule, line, perDiv, text } from '../lib/plot';
  import { trim } from '../lib/fmt';
  import type { ScopeBuf } from '../lib/live.svelte';

  let { buf, unit, errUnit, magnify = true, torque = false, label = 'Live position and following error' }: {
    buf: ScopeBuf | undefined; unit: string; errUnit: string; magnify?: boolean; torque?: boolean; label?: string;
  } = $props();

  const round125 = (v: number) => {
    if (!(v > 1)) return 1;
    const e = Math.pow(10, Math.floor(Math.log10(v)));
    const m = v / e;
    return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * e;
  };

  function draw(ctx: CanvasRenderingContext2D, w: number, h: number) {
    const NX = 12;
    const b = { x: 12, y: 28, w: w - 24, h: h - 28 - 22 };
    // lanes: position gets the most room
    const lower = torque ? 2 : 1;
    const posH = Math.round(b.h * (torque ? 0.46 : 0.58));
    const laneH = (b.h - posH) / lower;
    const posBox = { x: b.x, y: b.y, w: b.w, h: posH };
    const errBox = { x: b.x, y: b.y + posH, w: b.w, h: laneH };
    const trqBox = { x: b.x, y: b.y + posH + laneH, w: b.w, h: laneH };
    graticule(ctx, posBox, NX, 4);
    graticule(ctx, errBox, NX, 2);
    if (torque) graticule(ctx, trqBox, NX, 2);

    const cap = buf?.ferr.data.length ?? 1;
    const seconds = buf ? cap * buf.dt : 12;
    let lx = b.x;
    const n = buf ? Math.min(buf.cmd.n, buf.pos.n, buf.ferr.n) : 0;
    const used = (n / cap) * b.w; // right-aligned: newest sample at the right edge
    const at = (r: { n: number; at(i: number): number }, i: number) => r.at(r.n - n + i);

    if (buf && buf.hasCmd && n > 1) {
      let lo = Infinity, hi = -Infinity, gap = 0;
      for (let i = 0; i < n; i++) {
        const c = at(buf.cmd, i), p = at(buf.pos, i);
        if (c < lo) lo = c; if (c > hi) hi = c;
        if (Math.abs(c - p) > gap) gap = Math.abs(c - p);
      }
      const span = Math.max(hi - lo, 1e-6);
      const s = perDiv(span / 2, 1.6);
      const mid = Math.round((lo + hi) / 2 / s) * s;
      const y0 = posBox.y + posBox.h / 2;
      const div = posBox.h / 4;
      const Y = (v: number) => y0 - ((v - mid) / s) * div;
      // the gap, made visible: a bit over half a division at its largest
      const M = magnify && gap > 0 ? round125((0.6 * s) / gap) : 1;
      const box = { x: posBox.x + b.w - used, y: posBox.y, w: used, h: posBox.h };
      line(ctx, box, n, (i) => at(buf.cmd, i), Y, C.ch1, 1.4);
      line(ctx, box, n, (i) => { const c = at(buf.cmd, i); return c - (c - at(buf.pos, i)) * M; }, Y, C.ch4, 1.4);
      lx += chLabel(ctx, lx, 17, 'CMD', `${trim(s, 6)} ${unit}/div`, C.ch1);
      lx += chLabel(ctx, lx, 17, 'ACT', M > 1 ? `gap ×${trim(M, 0)}` : 'true scale', C.ch4);
    } else {
      text(ctx, buf && !buf.hasCmd ? 'This service does not send position' : 'Waiting for the axis', posBox.x + posBox.w / 2, posBox.y + posBox.h / 2, C.dim, FONT(13), 'center', 'middle');
    }

    const strip = (box: typeof errBox, ring: { n: number; at(i: number): number } | undefined, k: number, name: string, u: string, color: string) => {
      const m = ring?.n ?? 0;
      let maxAbs = 0;
      for (let i = 0; i < m; i++) maxAbs = Math.max(maxAbs, Math.abs(ring!.at(i) * k));
      const s = perDiv(maxAbs, 0.85);
      const y0 = box.y + box.h / 2;
      const div = box.h / 2;
      if (m > 1) {
        const wUsed = (m / cap) * b.w;
        line(ctx, { x: box.x + b.w - wUsed, y: box.y, w: wUsed, h: box.h }, m, (i) => ring!.at(i) * k, (v) => y0 - (v / s) * div, color, 1.3);
      }
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.moveTo(b.x - 10, y0 - 5); ctx.lineTo(b.x - 2, y0); ctx.lineTo(b.x - 10, y0 + 5); ctx.closePath(); ctx.fill();
      lx += chLabel(ctx, lx, 17, name, `${trim(s, 6)} ${u}/div`, color);
    };
    strip(errBox, buf?.ferr, 1000, 'ERR', errUnit, C.ch2);
    if (torque) strip(trqBox, buf?.torque, 1, 'TRQ', '%', C.ch3);

    text(ctx, `−${trim(seconds, 0)} s`, b.x, h - 6, C.dim, FONT(11));
    text(ctx, `${trim(seconds / NX, 2)} s/div`, b.x + b.w / 2, h - 6, C.dim, FONT(11), 'center');
    text(ctx, 'now', b.x + b.w, h - 6, C.dim, FONT(11), 'right');
  }
</script>

<Canvas {draw} live {label} />
