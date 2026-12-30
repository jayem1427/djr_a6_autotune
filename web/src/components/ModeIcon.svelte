<script lang="ts">
  // Line drawing for a Tune mode button (issue #19), in the style of the
  // scan-screen art: an X/Y frame and what moves in it.
  //   sequential:   two arrows, one lit, one faded (one axis moves at a time)
  //   simultaneous: both arrows lit and the diagonal they make together
  //   interpolation (Circle): a circle in the X/Y frame
  let { mode }: { mode: 'sequential' | 'simultaneous' | 'interpolation' } = $props();
</script>

<svg class="mi" viewBox="0 0 44 30" width="44" height="30" aria-hidden="true">
  {#if mode === 'interpolation'}
    <rect x="2" y="2" width="40" height="26" class="frame" />
    <circle cx="22" cy="15" r="9" class="lit" />
    <path d="M31 15 l-2.4 -3.2 M31 15 l2.6 -3" class="lit" />
  {:else}
    <path d="M6 25 H34" class="lit" />
    <path d="M30 21 L35 25 L30 29" class="lit" />
    <path d="M6 25 V4" class={mode === 'sequential' ? 'dim' : 'lit'} />
    <path d="M2 8 L6 3 L10 8" class={mode === 'sequential' ? 'dim' : 'lit'} />
    {#if mode === 'simultaneous'}
      <path d="M6 25 L32 6" class="lit diag" />
      <path d="M26 6.2 L32.5 5.5 L30.2 11.6" class="lit diag" />
    {/if}
  {/if}
</svg>

<style>
  .mi { flex: none; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
  .frame { stroke: currentColor; opacity: 0.35; stroke-width: 1.4; }
  .lit { stroke: currentColor; }
  .dim { stroke: currentColor; opacity: 0.28; }
  .diag { stroke-dasharray: none; stroke-width: 2.2; }
</style>
