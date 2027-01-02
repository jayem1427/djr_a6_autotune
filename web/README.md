# DJR A6 Autotune UI

The browser front end of DJR A6 Autotune. Svelte 5 + TypeScript, built with Vite. The
plots are plain canvas (no chart library). The design direction is in
[../docs/UI.md](../docs/UI.md).

Nothing is loaded from the network at run time: fonts and code are bundled, so
it works on a shop PC with no internet.

## Run it

You need Node 20 or newer, and Python with the `djr_a6_autotune` package's
dependencies (`numpy`, `aiohttp`).

```bash
# 1. a server to talk to: synthetic data, nothing moves
cd djr_a6_autotune
python3 -m djr_a6_autotune.server.demo --no-window        # http://127.0.0.1:8765

# 2. the UI with hot reload
cd web
npm install
npm run dev                                        # http://localhost:5173
```

`npm run dev` proxies `/api` and `/ws` to `http://127.0.0.1:8765`. Point it
somewhere else with `DJR_A6_AUTOTUNE_SERVER=http://127.0.0.1:9000 npm run dev`.

## Build

```bash
npm run build      # writes ../djr_a6_autotune/server/static/ (index.html + hashed assets)
npm run check      # svelte-check: types and Svelte diagnostics
```

The built files are committed, so someone who installs the Python package does
not need Node. Rebuild and commit `djr_a6_autotune/server/static/` whenever `src/`
changes.

## Tests of the page

`tests/ui` runs the built bundle in node with jsdom, a simulated browser page,
against a scripted server. jsdom is not one of this project's packages; without
it the tests are skipped.

```bash
npm run build && npm install --no-save jsdom
cd .. && python3 -m pytest tests/ui
```

## Screenshots

```bash
npm run build
npm run screenshots                         # ../docs/screenshots/*.png, 1920 and 1366 wide
                                            # tune, history and parameters from the replay of real runs, the rest from the simulator
node scripts/screenshots.cjs --out .shots   # scratch folder instead
node scripts/screenshots.cjs --width 1366   # one size only
```

The script starts its own demo server, walks every screen with Playwright
(Chromium) and prints a warning if a page overflows sideways or logs a console
error. Use it to look at a change before committing it.

## Layout

```
src/
  main.ts, App.svelte      shell: top bar, STOP, axis readouts, banners, routing (#/screen)
  lib/
    types.ts               shapes from ARCHITECTURE.md / contracts.py
    api.ts                 one function per REST route
    live.svelte.ts         the /ws connection and everything it delivers
    draft.svelte.ts        unsaved setup, tune options, last scan
    fmt.ts                 numbers, units, labels
    plot.ts                canvas helpers and the plot colours
  components/              Canvas, TracePlot, SpectrumPlot, LadderPlot, StripPlot,
                           RunCharts, SummaryTable, TravelBar, Readouts, Dialog
  screens/                 Connect, Setup, Jog, Tune, Params, Limits, Runs
  styles/app.css           tokens and the shared classes
  fonts/                   Barlow Semi Condensed, B612 (both SIL OFL 1.1) + licences
scripts/screenshots.cjs
```

## Conventions

- State that arrives 20 times a second (`live.status`) is `$state.raw`. Read
  the derived flags (`live.connected`, `live.tuning`, `live.stopLatched`) in
  effects, not `live.status`, or the effect runs 20 times a second.
- Scope and jitter samples never enter the reactive graph. They go into ring
  buffers and `StripPlot` repaints on a timer.
- Numbers are set in B612 with tabular figures (`class="num"`), always with a
  unit. Running text stays in Barlow, including numbers inside a sentence.
- Errors are shown where they happened and stay until the next attempt. There
  are no toasts.
- Sentence case everywhere. No icons without a word next to them.
