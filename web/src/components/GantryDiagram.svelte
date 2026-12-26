<script lang="ts">
  // Top view of a gantry on glass: two rails, the beam, a motor at each end.
  // The turn arrows show the count direction of each drive; the second one
  // flips when it is mounted mirrored. Live positions sit beside each motor.
  let { lead, second, direction, leadPos = null, secondPos = null, unit = 'mm', moving = false }: {
    lead: number; second: number; direction: number;
    leadPos?: number | null; secondPos?: number | null; unit?: string; moving?: boolean;
  } = $props();

  const fmt = (v: number | null) => (v == null || !Number.isFinite(v) ? '--' : (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(3));
  // A circular arrow around a motor at (cx, cy): clockwise for +1.
  function turn(cx: number, cy: number, cw: boolean): string {
    const r = 17, a0 = cw ? -150 : -30, a1 = cw ? 120 : 210;
    const p = (a: number) => [cx + r * Math.cos((a * Math.PI) / 180), cy + r * Math.sin((a * Math.PI) / 180)];
    const [x0, y0] = p(a0), [x1, y1] = p(a1);
    return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${r} ${r} 0 1 ${cw ? 1 : 0} ${x1.toFixed(1)} ${y1.toFixed(1)}`;
  }
  function head(cx: number, cy: number, cw: boolean): string {
    const r = 17, a = ((cw ? 120 : 210) * Math.PI) / 180;
    const x = cx + r * Math.cos(a), y = cy + r * Math.sin(a);
    const tx = cw ? -Math.sin(a) : Math.sin(a), ty = cw ? Math.cos(a) : -Math.cos(a); // tangent
    const nx = Math.cos(a), ny = Math.sin(a);
    const pt = (u: number, v: number) => `${(x + tx * u + nx * v).toFixed(1)},${(y + ty * u + ny * v).toFixed(1)}`;
    return `${pt(6, 0)} ${pt(-3, 5)} ${pt(-3, -5)}`;
  }
</script>

<svg class="gd screen" viewBox="0 0 420 168" role="img"
  aria-label="Gantry: drive {lead} and drive {second} on one beam, {direction < 0 ? 'mirrored' : 'same direction'}">
  <!-- rails -->
  <line class="rail" x1="62" y1="16" x2="62" y2="152" />
  <line class="rail" x1="358" y1="16" x2="358" y2="152" />
  <!-- beam -->
  <rect class="beam" class:moving x="62" y="72" width="296" height="24" rx="2" />
  <rect class="carriage" x="186" y="64" width="48" height="40" rx="3" />
  <path class="travel" d="M210 40 L210 22 M204 28 L210 20 L216 28" />
  <!-- motors -->
  <g>
    <rect class="motor" x="44" y="66" width="36" height="36" rx="4" />
    <path class="turn" d={turn(62, 84, true)} />
    <polygon class="turnhead" points={head(62, 84, true)} />
    <text class="lbl" x="62" y="128" text-anchor="middle">DRIVE {lead}</text>
    <text class="val" x="62" y="146" text-anchor="middle">{fmt(leadPos)}</text>
  </g>
  <g>
    <rect class="motor" class:mir={direction < 0} x="340" y="66" width="36" height="36" rx="4" />
    <path class="turn" class:mir={direction < 0} d={turn(358, 84, direction >= 0)} />
    <polygon class="turnhead" class:mir={direction < 0} points={head(358, 84, direction >= 0)} />
    <text class="lbl" x="358" y="128" text-anchor="middle">DRIVE {second}</text>
    <text class="val" x="358" y="146" text-anchor="middle">{fmt(secondPos)}</text>
  </g>
  <text class="unit" x="210" y="146" text-anchor="middle">{unit}</text>
</svg>

<style>
  .gd { display: block; width: 100%; height: auto; border-radius: var(--r); background: var(--screen); }
  .rail { stroke: var(--grid); stroke-width: 6; stroke-linecap: round; }
  .beam { fill: var(--screen-2); stroke: var(--screen-dim); stroke-width: 1.2; transition: fill 0.2s; }
  .beam.moving { fill: #1d4a3a; stroke: var(--v-stable); }
  .carriage { fill: var(--screen); stroke: var(--screen-dim); stroke-width: 1.2; }
  .travel { stroke: var(--screen-dim); stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
  .motor { fill: var(--screen-2); stroke: var(--ch2); stroke-width: 1.6; }
  .motor.mir { stroke: var(--ch3); }
  .turn { fill: none; stroke: var(--ch2); stroke-width: 2.2; stroke-linecap: round; }
  .turn.mir { stroke: var(--ch3); }
  .turnhead { fill: var(--ch2); }
  .turnhead.mir { fill: var(--ch3); }
  .lbl { fill: var(--screen-dim); font-family: var(--sans); font-weight: 600; font-size: 12px; letter-spacing: 0.08em; }
  .val { fill: var(--screen-ink); font-family: var(--num); font-size: 14px; }
  .unit { fill: var(--screen-dim); font-family: var(--sans); font-size: 12px; }
</style>
