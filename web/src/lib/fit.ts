// Fits the page to the window: when a screen is taller than the room under the
// top bar, its content is scaled down just enough. The top bar and STOP are
// outside the scaled part and keep their size.

/** Smallest scale. Below this the text is too small to read: the page scrolls instead. */
export const MIN_FIT = 0.65;
const STEP = 0.01;

export function fitPage(main: HTMLElement) {
  let frame = 0;
  let pointerDown = false;
  let page: HTMLElement | null = null;
  let scale = 1;

  const fits = (z: number) => {
    page!.style.zoom = z === 1 ? '' : String(z);
    return page!.scrollHeight <= page!.clientHeight;
  };

  function fit() {
    frame = 0;
    // Nothing may move under a pressed button: a jog is held with the pointer.
    if (!page || pointerDown) return;
    const top = page.scrollTop;
    if (fits(1)) scale = 1;
    else {
      let lo = Math.round(MIN_FIT / STEP), hi = Math.round(1 / STEP); // hi does not fit
      if (fits(MIN_FIT)) {
        while (hi - lo > 1) {
          const mid = (lo + hi) >> 1;
          if (fits(mid * STEP)) lo = mid; else hi = mid;
        }
      }
      scale = Number((lo * STEP).toFixed(2));
      fits(scale);
    }
    page.scrollTop = top;
  }
  const ask = () => { if (!frame) frame = requestAnimationFrame(fit); };

  // Content that grows or shrinks, a section that opens, a resized window.
  const sizes = new ResizeObserver(ask);
  const nodes = new MutationObserver(watch);
  function watch() {
    const now = main.querySelector<HTMLElement>('.page');
    if (now !== page) { page = now; scale = 1; }
    sizes.disconnect();
    sizes.observe(main);
    if (page) for (const el of page.children) sizes.observe(el);
    ask();
  }
  const down = () => { pointerDown = true; };
  const up = () => { pointerDown = false; ask(); };
  watch();
  nodes.observe(main, { childList: true, subtree: true });
  window.addEventListener('pointerdown', down, true);
  window.addEventListener('pointerup', up, true);
  window.addEventListener('pointercancel', up, true);
  window.addEventListener('blur', up);
  document.fonts?.ready.then(ask);

  return {
    destroy() {
      cancelAnimationFrame(frame);
      sizes.disconnect(); nodes.disconnect();
      window.removeEventListener('pointerdown', down, true);
      window.removeEventListener('pointerup', up, true);
      window.removeEventListener('pointercancel', up, true);
      window.removeEventListener('blur', up);
    },
  };
}
