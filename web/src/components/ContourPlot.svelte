<script lang="ts">
  // One two-axes-together move drawn as the tool path seen from above:
  // CH1 the commanded path, CH2 the measured one. The real gap is a few
  // microns on a path of millimetres, so CH2 is drawn with its distance from
  // the command multiplied by a round factor, and the label says by how much
  // (the same idea as the "gap" factor on the live scope). Only the part of
  // the gap square to the path is drawn: the lag along the path does not
  // move the cut and would hide the part that does.
  import Canvas from './Canvas.svelte';
  import { C, FONT, chLabel, fmtScale, graticule, perDiv, text } from '../lib/plot';
  import { trim } from '../lib/fmt';
  import type { ContourResult } from '../lib/types';

  let { result, axes = ['X', 'Y'], unit = 'mm', caption = '' }: {
    result: ContourResult | null; axes?: string[]; unit?: string; caption?: string;
  } = $props();

  const N = 8; // divisions each way: the plot is square so a circle looks round

  const round125 = (v: number) => {
    if (!(v > 1)) return 1;
    const e = Math.pow(10, Math.floor(Math.log10(v)));
    const m = v / e;
    return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * e;
  };

  function draw(ctx: CanvasRenderingContext2D, w: number, h: number) {
    const side = Math.max(40, Math.min(w - 20, h - 28 - 24));
    const b = { x: (w - side) / 2, y: 28, w: side, h: side };
    graticule(ctx, b, N, N);
    const tr = result?.trace;
    if (!tr || tr.cmd_x.length < 2) {
      text(ctx, 'No move yet', b.x + b.w / 2, b.y + b.h / 2, C.dim, FONT(13), 'center', 'middle');
      return;
    }
    const n = Math.min(tr.cmd_x.length, tr.cmd_y.length, tr.pos_x.length, tr.pos_y.length);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, gap = 0;
    // signed distance from the path along its left normal, per sample
    const off = new Float64Array(n), nx = new Float64Array(n), ny = new Float64Array(n);
    let tx = 1, ty = 0;
    for (let i = 0; i < n; i++) {
      const cx = tr.cmd_x[i], cy = tr.cmd_y[i];
      if (cx < x0) x0 = cx; if (cx > x1) x1 = cx; if (cy < y0) y0 = cy; if (cy > y1) y1 = cy;
      const a = Math.max(0, i - 1), z = Math.min(n - 1, i + 1);
      const dx = tr.cmd_x[z] - tr.cmd_x[a], dy = tr.cmd_y[z] - tr.cmd_y[a], d = Math.hypot(dx, dy);
      if (d > 1e-9) { tx = dx / d; ty = dy / d; } // standing still: keep the last direction
      nx[i] = -ty; ny[i] = tx;
      off[i] = (tr.pos_x[i] - cx) * nx[i] + (tr.pos_y[i] - cy) * ny[i];
      if (Math.abs(off[i]) > gap) gap = Math.abs(off[i]);
    }
    const s = perDiv(Math.max(x1 - x0, y1 - y0) * 1.1, N);
    const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
    const X = (v: number) => b.x + b.w / 2 + ((v - mx) / s) * (b.w / N);
    const Y = (v: number) => b.y + b.h / 2 - ((v - my) / s) * (b.h / N);
    // the largest gap, magnified, is about half a division
    const M = gap > 0 ? round125((0.5 * s) / gap) : 1;

    ctx.save();
    ctx.beginPath(); ctx.rect(b.x, b.y, b.w, b.h); ctx.clip();
    ctx.lineJoin = 'round';
    ctx.strokeStyle = C.ch1; ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (let i = 0; i < n; i++) { const px = X(tr.cmd_x[i]), py = Y(tr.cmd_y[i]); if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py); }
    ctx.stroke();
    ctx.strokeStyle = C.ch2; ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const cx = tr.cmd_x[i], cy = tr.cmd_y[i];
      const px = X(cx + M * off[i] * nx[i]), py = Y(cy + M * off[i] * ny[i]);
      if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
    }
    ctx.stroke();
    ctx.restore();

    let lx = b.x;
    lx += chLabel(ctx, lx, 17, 'CMD', fmtScale(s, unit), C.ch1);
    chLabel(ctx, lx, 17, 'ACT', M > 1 ? `off path ×${trim(M, 0)}` : 'true scale', C.ch2);
    if (caption) text(ctx, caption, b.x + b.w, 17, C.dim, FONT(11), 'right');
    text(ctx, `${axes[0]} →`, b.x + b.w, h - 7, C.dim, FONT(11), 'right');
    text(ctx, `${axes[1]} ↑`, b.x, h - 7, C.dim, FONT(11));
  }
</script>

<Canvas {draw} label={`Top view of the last move: commanded path and measured path, ${axes[0]} across, ${axes[1]} up`} />
