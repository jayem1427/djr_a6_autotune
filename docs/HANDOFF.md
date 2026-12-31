# Handoff, 2026-12-30: after the first full machine test

Written for whoever picks the work up next (the owner's cloud agent). The mill
PC is switched off after this, so everything that was only on it is written
down here, in the issues, or on the field-data branch. Delete this file when
its list is done.

## Where things are

| What | Where |
|---|---|
| Code | `main`, release 0.2.0 (tag `v0.2.0`, 2026-12-31): `mill-test` merged into it |
| The work list | issues #15 to #25, in the table below |
| Today's run logs from the mill | branch `field-data/mill-2026-12-30` (its README lists every run) |
| Older mill data | branch `field-data/mill-2026-12-09`, issue #2 |
| What changed today | CHANGELOG.md, "Unreleased" |

Not on GitHub: the owner's video of the last two runs (his camera), and the
mill's LinuxCNC config (its own repo, `jayem1427/lemontart_lcnc_config`).

## The machine

Lemontart mill: three StepperOnline A6-EC drives on EtherCAT port `eno1`,
X = drive 0, Y = drive 1, Z = drive 2 (vertical, brake). 10 mm ballscrews,
13107.2 counts/mm. X and Y are separate axes: **the mill has no gantry.** The
4th axis (A, drive 3) is unplugged since 2026-12-29. LinuxCNC (IgH master)
shares the port; only one master may own it at a time.

Nobody can run anything on the mill while the PC is off. Anything that needs
real drives is a question for the owner, not something to mark as tested.

## What was run on the real drives on 2026-12-30

App build: `mill-test` at 788d3c7 plus the changes committed with this file
(the simulator/real setup split, Split button, page fit, new wording).

| Run | What | Result |
|---|---|---|
| 20261230_050144_XYZ | One at a time, X Y Z, ceiling 120 Hz, window ±10 mm | X no change (0.46 µm RMS, already 150 Hz / 360 rad/s). **Y improved 5.51 → 1.26 µm** (speed gain 37.5 → 114.5 Hz, position gain 90 → 250 rad/s, torque FF 125 → 143.8 %). Z no change (11.8 → 11.7 µm, 26 Hz / 50 rad/s): #23 |
| 20261230_051058_XY | Together (to be called Simultaneous), X+Y, dry run | baseline only |
| 20261230_051207_XY | Circle, Measure | measured, nothing written |
| 20261230_051304_XY | Circle, Match lags | already matched, nothing written |
| 20261230_052108_XY | Simultaneous, X+Y, dry run | baseline only |
| 20261230_052155_XYZ | Simultaneous, X+Y+Z, dry run. **Filmed** | baseline only |
| 20261230_052250_XY | Circle, Match lags. **Filmed** | contour error 7.6 µm peak, 2.6 µm RMS; X and Y lag both 2.75 ms, already matched, nothing written |

The Y gains from the first run are in the drive (the A6-EC stores every SDO
write in EEPROM) and the owner wants them kept. Backups before and after are
on the field-data branch under `backups/`.

Also used on the real machine: Connect to drives (bus handover from LinuxCNC),
scan, connect, Split, arm, jog, set zero, STOP.

**Not run on the real machine:** Hand drives back to LinuxCNC followed by a
LinuxCNC session, Compare, Limits, the Scope page, a tune with Simultaneous
that writes gains, Circle Match lags that actually changes a gain, a gantry
axis (the mill has none), any window other than ±10 mm.

The owner's verdict: "overall looks good", "pretty thrilled with the system",
ready to drop the untested flags and work toward a new release (#15).

## The work list

Status 2026-12-31: #15 to #22, #24 and #25 done (the changes after the mill test
ran in the simulator only). #23: the owner chose to leave Z tuning as it is.

Owner's notes from the test, one issue each. His words are quoted in the issues.

| Issue | What |
|---|---|
| #15 | Remove the untested flags, merge `mill-test`, new release |
| #16 | Live replay of the mill runs, to go with his video |
| #17 | Circle: live following error of X and Y, next to the polar plot (keep the polar plot) |
| #18 | End of a run: "Apply changes?" with a choice of drives |
| #19 | "Together" becomes "Simultaneous"; a small graphic for One at a time / Simultaneous / Circle |
| #20 | Jog: every axis' buttons at once, and Arm all |
| #21 | Machine page: drop the warnings after Save and open Tune; clear Back buttons |
| #22 | Simulator: Exit simulator, big SIMULATOR ribbon, one plain way in |

Found along the way, not from the owner:

| Issue | What |
|---|---|
| #23 | Z barely tunes (11.7 µm RMS at 26 Hz / 50 rad/s) |
| #24 | Tests that depend on the PC they run on |
| #25 | "Stop latched: STOP pressed" on opening the app, cause not found |

Small things with no issue:

- At 1366x768 the Machine page with every section under More open still
  scrolls (the page fit stops at 65 %). Every other page measured fits at
  1920x1080, 1920x940 and 1366x768.
- The owner asked whether a ±10 mm window gives enough data. Answer given:
  enough for the gains, thin for the steady-speed lag (stroke = 40 % of the
  window = 8 mm, capped at 40 mm, so ±50 mm gives the most the app can use; a
  vertical axis uses 80 % of the plus side, up only: `engine/config.py`,
  `default_stimulus`). He did not ask for a change. A hint next to the window
  field would answer it in the app.
- A real setup that the old bug already joined is not repaired by the fix. On
  the mill it was repaired by hand (Split, save).

## What changed in the code on 2026-12-30 (already on `mill-test`)

1. **Simulator setups never reach the real machine.** Joining two drives in the
   gantry simulator used to be saved as the real machine's setup, and the mill
   came up with X and Y as one axis. Now `setup.json` is the real machine's,
   `setup_sim.json` the standard simulator's, `setup_gantry.json` the gantry
   simulator's (`setup_family`, `_setup_file`, `setup_for` in `service.py`;
   `GET /api/setup?interface=`; `Connect.svelte` asks for the setup of the
   interface it is about to open). Tests: `tests/service/test_setup_families.py`.
2. **Split** button on the row of a gantry axis (`Setup.svelte`, `splitGang(i)`).
3. **Pages scale to the window** (`web/src/lib/fit.ts`, used on `<main>` in
   `App.svelte`): zoom on `.page`, 65 % at the least, never while a pointer is
   down. `LadderPlot.svelte` corrects pointer coordinates for the zoom.
4. **Wording:** Take bus → Connect to drives; Release bus to LinuxCNC → Hand
   drives back to LinuxCNC (owner's choice).
5. Two simulator cards with pictures on the scan screen. The owner does not
   like them: #22 replaces them.
6. CI: the workflow looked for a check label that had been renamed
   ("Open the EtherCAT port" → "EtherCAT port access"). It was red for the
   last three pushes for that reason alone. Fixed here; confirm it is green.

## How the owner wants things done

- He tests as a first-time user. Never pre-load his machine's limits, travel
  or LinuxCNC import into the app's setup or defaults: he wants to see what a
  stranger sees.
- UI: plain words, no jargon ("Take bus" was jargon), verb + object on
  buttons, little white space, no decoration that adds nothing, no indicators
  that carry no information. docs/UI.md has the rules; follow them.
- Short, casual answers that lead with the result.
- Document every change (CHANGELOG, the doc that covers it). Commit messages
  say what changed. No pull requests: commit to the branch, push when he asks.
- Say what was tested and what was not. Simulator-only is simulator-only.
- "Figure out why" means look, do not change.
- Nothing is posted to other projects (SOEM, LinuxCNC, vendors) without asking.

## Working on the code

- Python service + C real-time core (SOEM) + Svelte 5 UI. ARCHITECTURE.md is
  the map.
- UI: `cd web && npm ci && npm run check && npm run build`. The built bundle in
  `djr_a6_autotune/server/static` is **committed**: rebuild and commit it with
  every UI change (old `assets/index-*.js|css` are replaced by new names).
- Tests: `core/build.sh`, then pytest. Run `tests/core`, `tests/engine`,
  `tests/service`, `tests/server`, `tests/packaging` as separate pytest calls,
  or in one call (the conftest clash of #24 is fixed). About 4 minutes
  in parallel.
- No hardware: `djr_a6_autotune serve --sim` (own data folder), or the
  simulators on the scan screen. `python3 -m djr_a6_autotune.server.replay`
  replays recorded mill runs.
- Screens for review: `cd web && npm run screenshots` (Playwright, 1920x1080
  and 1366x768). The owner likes to see a picture before trying a UI change.
