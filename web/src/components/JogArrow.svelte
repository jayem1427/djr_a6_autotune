<script lang="ts">
  // Direction glyph for a jog button. Linear axes point left (−) and right (+),
  // a vertical axis points down (−) and up (+), a rotary axis turns clockwise (−)
  // and counter-clockwise (+), the right-hand rule for a positive turn.
  let { dir, kind = 'linear', size = 26 }: { dir: number; kind?: 'linear' | 'vertical' | 'rotary'; size?: number } = $props();
  const rot = $derived(kind === 'vertical' ? (dir < 0 ? 90 : -90) : dir < 0 ? 180 : 0);
</script>

{#if kind === 'rotary'}
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style:transform={dir > 0 ? 'scaleX(-1)' : undefined}>
    <path d="M18.5 12a6.5 6.5 0 1 1-2.1-4.8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" />
    <path d="M13.2 3.6 18.9 6.3 15.4 11.5Z" fill="currentColor" transform="rotate(-8 16 7.5)" />
  </svg>
{:else}
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style:transform="rotate({rot}deg)">
    <path d="M4 12h12.5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" />
    <path d="M13 5.5 20.5 12 13 18.5Z" fill="currentColor" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round" />
  </svg>
{/if}
