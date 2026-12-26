<script lang="ts">
  // Circle test drawn the way a ballbar prints it: the commanded circle is
  // the dashed ring, and the measured radius error goes out (too big) or in
  // (too small) from it, magnified so a few microns show on a path of
  // millimetres. Counter-clockwise on CH1, clockwise on CH2. A lag mismatch
  // between the two axes draws an ellipse on the 45 degree lines that turns
  // when the direction turns; a scale error draws one on the axes that does
  // not. `ghost` (e.g. the same circles before matching) is drawn faint under.
  import Canvas from './Canvas.svelte';
  import { C, FONT, chLabel, text } from '../lib/plot';
  import { trim } from '../lib/fmt';
  import type { ContourResult } from '../lib/types';

  let { circles, ghost = [], axes = ['X', 'Y'], caption = '', scaleUm = 0 }: {
    circles: ContourResult[];
    ghost?: ContourResult[];
    axes?: string[];
    caption?: string;
    /** Fixed µm per ring (0 = fit the data), so before and after can share one scale. */
    scaleUm?: number;
  } = $props();

  type Polar = { phi: Float64Array; err: Float64Array; cw: boolean };

  /** Angle and radius error (mm) of every moving sample, from the trace. */
  function polar(r: ContourResult): Polar | null {
    const tr = r.trace;
    if (!tr || tr.pos_x.length < 8) return null;
    const n = Math.min(tr.cmd_x.length, tr.cmd_y.length, tr.pos_x.length, tr.pos_y.length);
    let cx: number, cy: number, R: number;
    if (r.centre && r.radius) { [cx, cy] = r.centre; R = r.radius; }
    else { // older records: centre and radius from the commanded trace
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (let i = 0; i < n; i++) { x0 = Math.min(x0, tr.cmd_x[i]); x1 = Math.max(x1, tr.cmd_x[i]); y0 = Math.min(y0, tr.cmd_y[i]); y1 = Math.max(y1, tr.cmd_y[i]); }
      cx = (x0 + x1) / 2; cy = (y0 + y1) / 2; R = (x1 - x0 + y1 - y0) / 4;
    }
    const phi: number[] = [], err: number[] = [];
    for (let i = 1; i < n; i++) {
      // standing still on the start point says nothing: skip it
      if (Math.hypot(tr.cmd_x[i] - tr.cmd_x[i - 1], tr.cmd_y[i] - tr.cmd_y[i - 1]) < 1e-7) continue;
      const dx = tr.pos_x[i] - cx, dy = tr.pos_y[i] - cy;
      phi.push(Math.atan2(dy, dx));
      err.push(Math.hypot(dx, dy) - R);
    }
    return phi.length > 4 ? { phi: Float64Array.from(phi), err: Float64Array.from(err), cw: !!r.clockwise } : null;
  }

  const round125 = (v: number) => {
    if (!(v > 0)) return 1;
    const e = Math.pow(10, Math.floor(Math.log10(v)));
    const m = v / e;
    return (m > 5 ? 10 : m > 2 ? 5 : m > 1 ? 2 : 1) * e;
  };

  const RINGS = 2; // rings each side of the nominal circle

  function draw(ctx: CanvasRenderingContext2D, w: number, h: number) {
    const top = 30, bottom = 22;
    const side = Math.max(60, Math.min(w - 16, h - top - bottom));
    const cxp = w / 2, cyp = top + side / 2;
    const Rout = side / 2 - 14;
    const R0 = Rout * 0.62; // nominal circle
    const band = Rout - R0; // RINGS rings fit in here, and the same inside
    const now = circles.map(polar).filter((p): p is Polar => !!p);
    const old = ghost.map(polar).filter((p): p is Polar => !!p);
    let peak = 0;
    for (const p of [...now, ...old]) for (const e of p.err) peak = Math.max(peak, Math.abs(e));
    const perRing = scaleUm > 0 ? scaleUm / 1000 : round125((peak * 1.05) / RINGS || 0.001);
    const k = band / (RINGS * perRing); // px per mm of radius error

    // glass
    ctx.save();
    ctx.fillStyle = C.screen;
    ctx.fillRect(0, 0, w, h);
    // rings
    for (let j = -RINGS; j <= RINGS; j++) {
      const r = R0 + j * perRing * k;
      if (r <= 2) continue;
      ctx.beginPath(); ctx.arc(cxp, cyp, r, 0, Math.PI * 2);
      ctx.strokeStyle = j === 0 ? C.gridHi : C.grid;
      ctx.lineWidth = 1;
      ctx.setLineDash(j === 0 ? [5, 4] : [1, 3]);
      ctx.stroke();
    }
    ctx.setLineDash([1, 3]);
    ctx.strokeStyle = C.grid;
    ctx.beginPath();
    for (let a = 0; a < 8; a++) {
      const t = (a * Math.PI) / 4;
      ctx.moveTo(cxp + Math.cos(t) * (R0 - RINGS * perRing * k), cyp - Math.sin(t) * (R0 - RINGS * perRing * k));
      ctx.lineTo(cxp + Math.cos(t) * Rout, cyp - Math.sin(t) * Rout);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    const trace = (p: Polar, color: string, width: number, alpha: number) => {
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = 'round';
      ctx.beginPath();
      let last = NaN;
      for (let i = 0; i < p.phi.length; i++) {
        const r = Math.max(1, R0 + p.err[i] * k);
        const x = cxp + Math.cos(p.phi[i]) * r, y = cyp - Math.sin(p.phi[i]) * r;
        // a jump of the angle by more than a few degrees means a new turn segment
        if (i && Math.abs(p.phi[i] - last) < 0.2) ctx.lineTo(x, y); else ctx.moveTo(x, y);
        last = p.phi[i];
      }
      ctx.stroke();
      ctx.restore();
    };
    for (const p of old) trace(p, p.cw ? C.ch2 : C.ch1, 1.2, 0.28);
    for (const p of now) trace(p, p.cw ? C.ch2 : C.ch1, 1.7, 1);
    if (!now.length && !old.length) text(ctx, 'No circle yet', cxp, cyp, C.dim, FONT(13), 'center', 'middle');

    // axis names at the rim
    text(ctx, `+${axes[0]}`, cxp + Rout + 2, cyp - 4, C.dim, FONT(10), 'right');
    text(ctx, `+${axes[1]}`, cxp + 4, top + 12, C.dim, FONT(10));
    ctx.restore();

    let lx = 8;
    lx += chLabel(ctx, lx, 19, 'CCW', '', C.ch1) - 18;
    lx += chLabel(ctx, lx, 19, 'CW', '', C.ch2) - 10;
    text(ctx, `${trim(perRing * 1000, 3)} µm/ring`, lx, 19, C.ink, FONT(11));
    if (old.length) text(ctx, 'faint: before', lx, h - 7, C.dim, FONT(10));
    if (caption) text(ctx, caption, w - 8, 19, C.dim, FONT(11), 'right');
    text(ctx, 'radius error, magnified', w - 8, h - 7, C.dim, FONT(10), 'right');
  }
</script>

<Canvas {draw} label={`Circle test: radius error around the commanded circle, counter-clockwise and clockwise, ${axes[0]} across, ${axes[1]} up`} />
