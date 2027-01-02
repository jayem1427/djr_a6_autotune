# DJR A6 Autotune UI

What the interface looks like, why, and where things are. The code is in
[../web/](../web/README.md) (source) and `djr_a6_autotune/server/static/` (built).

![Tune screen during a run](screenshots/10-tune-running-1920.png)

## Direction: an instrument, not a dashboard

DJR A6 Autotune is a measuring instrument that also moves a machine. The interface
borrows from the things that sit on a bench next to a servo drive: an
oscilloscope, a DRO, a dial indicator, a dimensioned drawing.

**Panel and glass.** There are two surfaces. Controls sit on a light, matte
panel the colour of anodised aluminium. Anything that is *measured* sits on
dark glass: the axis readouts, the traces, the spectrum, the gain ladder, the
jitter strip. If it is on glass it came from the drives; if it is on the panel
it is something you set. Nothing else is dark, and there are no cards, shadows
or gradients.

**Scope conventions for plots.** Traces use the channel colours every
four-channel scope uses (yellow, cyan, magenta, green), on a dotted graticule.
Scales are printed per division next to the channel name (`ERR 5 µm/div`)
instead of as axis ticks, and each channel has a zero marker on the left edge.
Command, following error and torque share one time base but each has its own
lane, so a 40 mm stroke and a 5 µm error are both readable.

**Drawing conventions for travel.** The tuning window is drawn like a
dimension: extension lines at both ends, a datum triangle at the zero, a
pointer where the axis is. Dashed while it rides on the pointer (zero not
set), amber when the axis is outside it, a red bar at an end whose limit input
is active.

**The STOP key.** It is the one loud thing: red, top right on every screen,
with the yellow edge of an E-stop station. A latched stop puts a red band with
a hazard edge across the whole window and it stays until cleared. The band
also carries the keys needed right after a stop: **Switch Z off (brake
holds)** for each vertical axis STOP left powered, and **Discard tune:
previous gains back** while a run's Apply changes? is open (issues #26, #27).

**Every page fits the window.** A page taller than the room under the top bar
is scaled down just enough (`web/src/lib/fit.ts`), to 65 % at the least; below
that it scrolls. The top bar, readouts and STOP are never scaled. Nothing is
rescaled while the pointer is down, so a held jog button does not move.

**The log is a record, not a story.** One line per event, in the same field
order every time, two spaces between fields:

```
22:14:03.512  Y  write  drive 1  C01.01 0x2001:02  26 → 32.5 Hz
22:14:05.870  Y  speed gain 32.5 Hz  accepted  peak 70.92 µm  RMS 31.05 µm  score 133.02  stable  trq 49 %
22:14:21.044  Y  speed gain 99.16 Hz  rejected  peak 30.86 µm  RMS 14.22 µm  score 59.30  ringing  141.8 Hz  trq 63 %
```

Time to the millisecond, axis (or `bus`, `alarm`, `stop`, `MCP`), item, state,
values with units. A write names the drive and the object index. Nothing is
logged twice, and nothing is explained in the log. The engine and the service
compose the lines (`djr_a6_autotune/runlog.py`); the page and the command line
only add the time and lay out the columns, so both show the same text. Values
are rounded to what the measurement supports.

**The live scope and "Magnify error".** On a 40 mm stroke the commanded and
actual positions are micrometres apart, less than a pixel, so at true scale
the two lines are one line. With *Magnify error* on (the default) the actual
line is drawn with its distance from the command multiplied by a round factor
(1, 2, 5 times a power of ten) picked so the largest gap in view is about half
a division. The factor is printed on the plot ("error ×2000"); off, it
reads "true scale". The error lane is never magnified. As a tune tightens the
loop, the factor climbs and the error lane shrinks. Data: `cmd` and `pos` in
the `scope` event, 100 Hz on real drives, on the readout's zero.

**Written like an instrument.** Every word in the app follows these rules:

- Labels are nouns: *Travel limits*, *Following error*, *Speed gain ceiling*. Buttons are a
  verb and an object: *Scan for drives*, *Write to drive*, *Hand drives back
  to LinuxCNC*.
- Status is state, value, unit: "4 drives connected", "2.1 → 0.67 µm RMS".
- No "you", "we" or "I", no questions, no reassurance, no advice and no praise.
  A number stands where "better" would.
- Standard motion-control terms, not everyday paraphrases.
- Errors say what failed, the value and the limit. An action follows only when
  there is one to take.
- Safety text is exempt from shortening. It is a fact or an instruction ("Clear
  the space under the tool"), and it stays visible.
- What is not needed to act goes in a tooltip or a closed disclosure, or is left
  out.

**Calm otherwise.** Sentence case, no icons standing in for words, no toasts.
Errors appear where they happened and stay there. Motion on screen is data
moving, nothing else; `prefers-reduced-motion` removes the one transition
there is.

### Colour

| Role | Value | Used for |
|---|---|---|
| Panel | `#d8dbd7` | page |
| Raised / well | `#e5e8e4` / `#f4f5f3` | bars and groups / inputs and keys |
| Ink | `#161a1c`, `#434b4f`, `#626b6f` | text, three steps |
| Glass | `#101c22` | every measured surface |
| Graticule | `#2c424d` | grid on glass |
| CH1 to CH4 | `#f3d34a` `#56d6e6` `#f27db8` `#86e07a` | command, error, torque, notch |
| Action | `#1b529c` | the primary key on a screen, selection, focus ring |
| Stop | `#cc2a1e` | STOP, cancel, tripped, errors |
| Caution | `#f1b62f` | warnings, a lit input lamp |
| Verdicts | `#7be0a0` `#f5b84a` `#c79bff` `#ff6b5e` | stable, ringing, high-frequency, fault |

Verdicts are never colour alone: the ladder uses a different marker shape for
each (disc, triangle, diamond, cross) and the words are written next to them.

### Type

| Face | Role | Licence |
|---|---|---|
| **Barlow Semi Condensed** 400/500/600/700 (Jeremy Tribby) | All text. A condensed grotesk in the DIN / road-sign family, the lettering of engineering drawings and equipment labels. Narrow enough for dense tables at a readable size | SIL Open Font License 1.1 |
| **B612** 400/700 (Airbus, ENAC, Intactile) | Every number: readouts, table values, plot labels. It was designed for aircraft cockpit displays, so digits stay distinct at a distance and in bad light. Figures are tabular; the decimal point is narrow, so `+10.0000` reads as one number | SIL Open Font License 1.1 |

Both are vendored as latin-subset WOFF2 in `web/src/fonts/`, with their licence
texts beside them. Nothing is fetched from a CDN.

Sizes: 16 px body, 14 px labels, 17 px section headings, 22 px page titles,
27 px axis readouts (legible from about a metre on a 24 inch 1080p screen).

### Layout

```
+-----------------------------------------------------------------------------+
| ~ DJR A6 Autotune | 1 Machine - 2 Tune          | tools  (4 drives) |  STOP   |  panel
+-----------------------------------------------------------------------------+
| X +12.3456 mm  err trq | Y ...            | Z ...            | A ...        |  glass
+-----------------------------------------------------------------------------+
| (stop latched band, only while latched)                                     |
+-----------------------------------------------------------------------------+
| screen                                                                      |  panel
```

The top two rows never change. Screens are left aligned, split into sections
by a 2 px rule, and sized to fit 1366x768 without sideways scrolling. Below
that the readout strip tightens by how much room each axis has (window width
divided by the number of axes): smaller figures first, then the limit lamps
go. Four drives fit down to 1024 px. Number boxes have no spin arrows, which
took the room the digits need. Machine
setup also fits that screen without scrolling down: the LinuxCNC import is a
dialog, and the result of a save is one line in the page head.

## The first-time path

The top bar is the path: **1 Machine, 2 Tune**, each with a tick when it is
done.

**Machine**: find the drives, connect, name the axes and enter the scale.
Connecting always lands here, never on Tune.

**Tune** is one working page, built around positioning (issue #13, rebuilt
2026-12-25). The app does not assume the machine starts somewhere safe: on
the mill the axes sat at LinuxCNC's home, at the end of travel, with no room
for a test move. So the page is laid out like a pendant next to a run sheet:

```
+-- Tune ------------------------------+  +-- Run  X, Y -----------------+
| [x] X  ready          +12.3456 mm  > |  | One at a time | Simultaneous |
| [x] Y  zero not set    +0.0001 mm  > |  | speed <= 120 Hz, pos, filter |
| [ ] Z  off                  -- mm  > |  |                              |
+--------------------------------------+  | [ ] Dry run    > Advanced    |
+-- Y  +0.0001 mm from arm point ------+  | moves table                  |
|  [====|=====]  window on the bar     |  | [ ] At the machine ...       |
|  [ - ] [ + ]  Jog Hold|0.1|1  Speed  |  | [        Start run        ]  |
|  Tuning window - [5] here + [30] here|  +------------------------------+
|                       [Set zero here]|
+--------------------------------------+
```

- **Axes list**: one line per axis: the tick (in the run or not), its state
  (*off*, *zero not set*, *ready*, *outside window*, *fault*) and its position.
  Clicking a line, or Up / Down, opens that axis in the panel. A key press that
  walks the list never also jogs, so on a vertical axis too it is Left / Right
  that jog from there.
- **Jog keys in every row** (issue #20): each axis has its own **−** / **+**
  (or **Arm** while it is off), so every axis can be walked without opening it.
  One Jog mode (Hold, 0.1, 1) and Speed (Slow, Fast) under the list applies to
  every axis. **Arm all** and **Switch all off** sit in the head, with a
  **Machine** back key.
- **Position panel**: the selected axis' window and zero; the Left / Right
  arrow keys walk it. Letting go of the key ends the jog whatever axis is open
  by then, and opening another axis ends it too. Jogging is **not** limited by the tuning window: it
  may go up to 500 mm (720 °) from the zero (`JOG_RANGE`), slow, held. What
  stops it at an end is the limit input, the stall detector, letting go, STOP
  or Esc; the panel says the app does not know where the end stops are.
- **Limit switches** (Machine, *More*): *Negative end* and *Positive end* are
  the ends of the axis: where a negative and a positive jog go. An end counts
  for the direction it was set for. Change the direction afterwards and a
  one-sided switch shows *Both ways, end not certain*, because the switch stays
  where it is while the ends swap. Turning the direction back before saving
  brings the end back. The same goes for a reversed axis in a setup saved by
  0.3.0rc3 or older, whose file does not tell which end was meant. Such a switch
  stops both ways, and every save and connect warns, until its end is set. Try
  the switch first. Switches of a gantry's second drive are set under *Second
  drive*.
- **Tuning window**: the room a run may use each way from the zero. Before
  **Set zero here** it is drawn dashed and rides on the pointer, showing where
  it lands if the zero is set now. After, it stays put and the pointer moves;
  outside it the band and pointer turn amber. The two numbers are edited in
  place (saved with the setup, the zero stays where it is). Each has a
  **here** button: jog to a safe end, press it, and that side of the window
  reaches the spot. That measures the room from the machine instead of
  guessing it.
- The next action is the blue button: **Arm X**, then **Set zero here**, then
  (after the tick) **Start run**. Setting a zero ticks the axis.
- Start is offered only when every ticked axis is armed, has its zero set
  since that arm, stands inside its window, and the test move has room from
  where it stands (the engine's own preflight rule: plus first, minus only if
  plus has no room and the axis is not vertical). The line above Start names
  the axis and what is missing. The server refuses a run from outside the
  window too. Start switches the same page to the live run.

Ctrl+C, `kill`, closing the terminal and closing the app's own window stop the
machine first too. The app then waits at most a few seconds for open pages, with
the stop latched and every request but STOP refused. Another Ctrl+C does not cut
that short: a tune that was cut off writes the old gains back first. After 30 s
one more ends the app whatever it is doing. On Windows use Quit, Ctrl+C or the
app's own window: closing the console window there ends the process without a
ramp.

**Quit** (next to STOP) stops everything, switches every drive off, closes
the bus, can give the bus back to LinuxCNC, and ends the app. Compare, Scope,
Drive parameters, Limits and History sit beside the path as tools.

The rules the screens follow:

- One main action per screen, in the same place: Scan for drives, Save and
  open Tune, Start run, New run.
- No step that only repeats the one before it. Scan for drives connects when
  it finds them. Save and open Tune always goes on to Tune; warnings stay
  under their row (issue #21). Tune remembers the axes ticked last time.
- The confirmation is on the Tune screen, not in a dialog: the table of
  moves, what will be written, and the tick "At the machine, path clear, E-stop
  within reach." Start run is disabled until it is ticked.
  The tick clears after every run, when the axes, ceiling or dry run change,
  and when a stop latches, so it is given fresh for each run.
- Ask only what cannot be guessed. Everything else has a safe starting value
  and sits one click away, showing its current value while closed.
- Assume no LinuxCNC config. The axis table asks per axis only: axis letter,
  linear or rotary, scale, vertical. Limit switches and every
  other setting sit under the row's **More**. Importing an INI is a quiet
  header button, not an offer on the screen.
- The result first, the detail behind it: RMS before and after ahead of the
  gain table, the speed gain ceiling ahead of the full limits, "4 drives" ahead of
  jitter and working counter (click the chip in the top bar).
- **Apply changes?** (issue #18): a run that wrote gains ends with one
  question and a tick per axis. Ticked keeps the new gains, unticked writes
  the gains from before the run back. New run waits for the answer; closing
  the bus unanswered writes the old gains back. A vertical axis that gets its
  old gains back is named with the brake note.
- **Simulator** (issue #22): a blue SIMULATOR ribbon with **Exit simulator**
  under the top bar for as long as one is open. The start page offers it only
  as a plain **Try the simulator** link; the gantry machine is a Standard /
  Gantry choice on the Machine page.
- Nothing is removed and no check is skipped. The confirmation before a run,
  the stop latch, backups before every write and the reconnect prompt are as
  they were. A finished run adds **Restore previous gains**, which restores the backup taken
  just before it.

## Screens

| Screen | Route | What it is for |
|---|---|---|
| Machine | `#/setup` (`#/connect` opens it too) | Step 1. Not connected: **Scan for drives** scans each real network card in turn, stops at the first with a servo drive and connects to it (connecting makes the app the EtherCAT master; it enables no drive and changes no setting). The simulator, a manual card chooser, LinuxCNC bus handover and the system check are below it. Connected: one row per axis with only what a run needs (drive, axis letter, linear or rotary, scale, travel each way, Vertical), devices no axis uses listed under them, and **Save and open Tune**. Each row's **More** opens that axis in place: scale calculator, travel bar, limit switches with live lamps and *Wired to* (`LimitInput.source_slave`), then speed and acceleration, test move, following-error trip, direction and second drive, each showing its value closed. *Machine and bus* holds the machine name, bus cycle and hardware IDs. **Import LinuxCNC INI** (`GET /api/import/linuxcnc/configs`) is a quiet button in the header, not offered by default. A motor turned by hand turns its row green. A prompt when a change needs the bus reopened. Warnings from the service appear under the row they belong to. I/O modules (issue #31, docs/IO_MODULES.md): a scan that finds only modules shows **Drive power** (module, output, at-the-machine tick, **Switch on and scan**); connected, an *I/O modules* panel lists outputs with their role and inputs, live, spare outputs switchable with *At the machine* ticked; **More** has *Brake output*; *Machine and bus* has *Drive power outputs* |
| Tune | `#/tune` | Step 2. Before a run: the axes list, the position panel and the Run column described in "The first-time path" above. Several ticked axes: **One at a time** or **Simultaneous** (each with a small line drawing and one line on what moves), and **Circle** for two linear axes on different drives (**Measure** or **Match lags**; the run shows a ballbar-style plot of radius error, magnified, CCW on CH1 and CW on CH2, the "before" circles faint under the "after" ones, three readouts with before → after, the parameters written and every matching step). The ceilings on one line (speed gain, position gain, torque filter; an amber line when the speed gain ceiling is raised above 120 Hz), Dry run, *Advanced* (algorithm, speed gain ceiling, margin, baseline repeats, Ms limit, no notch, no feedforward changes), the moves table and the tick. The live run: phase timeline per axis (short names on the chevrons, the full name on hover), a full-width **Live** scope of the moving axis (commanded and actual position on one lane, the following error under it, torque on request), and under it the gain ladder, the measured move or its spectrum, and the event log. A finished run: one headline per axis (RMS before and after), **Restore previous gains**, **Compare with previous**, and the full before and after behind a disclosure |
| Scope | `#/jog` | Every axis as a row: Arm and disarm, position on the window bar, jog (**Hold** while the button is held, or 0.1 / 1 steps, at **Slow** 2 or **Fast** 20 units/s, each held under a quarter of the axis maximum), Set zero here. A held jog runs toward the end of the jog range only while the page renews a 0.4 s lease every 150 ms; release (anywhere on the page), losing focus, hiding the page or closing the window stop it, and so does a jog the server has ended. Beside them a live error/torque strip and a single test move with its trace |
| Tune, marks and proposals | `#/tune` | During a run, a **Mark ringing** row under the live scope: the last step, the step moving now (key R), or the one picked on the ladder. A re-tune or restore asked for over MCP ([MCP.md](MCP.md)) shows at the top of the setup view as "MCP proposal: ..." with its limits or a table of old and new values, when it expires, and Refuse. A re-tune uses the same tick and Start as any run, with the dry run and Advanced settings locked out, because the server starts what it holds. A restore has its own tick |
| Tune, Circle | `#/tune` | Shown as a third mode, **Circle**, only when exactly two linear axes on different drives are chosen. The ceilings line is replaced by **Measure** / **Match lags** and one line on what the run does. The right panel shows the box each axis sweeps from where it sits (from `GET /api/contour/plan`), a one-line warning that both axes move at once so the tool sweeps an area, the moves made smaller or slower behind a disclosure, and the tick and Start. The run view (`CircleView.svelte`) is a ballbar-style polar plot on glass (`BallbarPlot.svelte`): the dashed ring is the commanded circle, radius error drawn out or in from it, magnified, with the µm per ring printed; CCW on CH1, CW on CH2; after matching the "before" circles are faint under the "after" ones on one shared scale; one button per feed. Beside it three readouts (circle error peak, lag difference, leading axis), the following error of each axis on its own lane (live while running, the plotted circles after; issue #17) with before → after, the parameters written (drive, code, before, after) and each matching step (kept, or written back and why). The top view of each move and the per-feed table (`ContourView.svelte`, `ContourPlot.svelte`) are under *All moves*. History shows the same view |
| Compare | `#/compare` | A/B. Pick an axis and two to four gain sets (what is on the drive, any backup, imported tuning-tab presets), run the same test move on each in both orders, read them side by side, write one to the drive. Details: [COMPARE.md](COMPARE.md) |
| Drive parameters | `#/params` | The drive's parameter table by group with units and ranges. Edits collect in a diff, are confirmed, then written. Backups with restore. *Developer tools* (closed) holds the rigidity readout and **Fast capture**: the minimum bus cycle of every drive, and one test move at 500 or 250 µs shown as four spectra (following error and torque, moving and at rest) with the jitter and missed frames above them. It needs the at-the-machine tick |
| Limits | `#/limits` | Every digital input as a lamp, which ones are limits, trip history, bus timing strip chart. On synthetic data there are buttons that stand in for pressing a switch |
| History | `#/runs/<id>` | History of runs. Each opens to its before and after, ladders, and every measurement's trace and spectrum |

Screenshots of each, at 1920x1080 and 1366x768, are in
[screenshots/](screenshots/) (`npm run screenshots` in `web/` regenerates them).
The Tune, History and Drive parameters pictures are a replay of runs recorded
on a real mill (`python3 -m djr_a6_autotune.server.replay`, a "replay" tag in
the top bar); the rest are the simulator. The README section "Where the
pictures come from" says exactly what is real in each.

| | |
|---|---|
| ![Start](screenshots/00-start-1366.png) | ![Drives found](screenshots/01-machine-1366.png) |
| ![One axis opened](screenshots/03c-setup-more-1366.png) | ![Machine, saved with warnings](screenshots/03-setup-1366.png) |
| ![Tune, one axis positioned](screenshots/08a-tune-arm-1366.png) | ![Tune, ready](screenshots/08-tune-setup-1366.png) |
| ![Jog](screenshots/04-jog-1366.png) | ![Limits with a latched stop](screenshots/05-limits-1366.png) |
| ![Drive parameters](screenshots/06-params-1366.png) | ![Confirm before a run](screenshots/09-tune-confirm-1366.png) |
| ![Run complete](screenshots/11-tune-finished-1366.png) | ![History](screenshots/12-runs-1366.png) |
| ![Reconnect prompt](screenshots/03b-setup-reconnect-1366.png) | ![Ladder from the keyboard](screenshots/10b-tune-ladder-keyboard-1366.png) |
| ![Run in progress, mark row](screenshots/10-tune-running-1366.png) | ![Fast capture](screenshots/17-fast-capture-1366.png) |

## Behaviour worth knowing

- **Stop.** The STOP key ("all axes off") and the Escape key call
  `POST /api/stop`. Every moving axis ramps down at its own deceleration and
  the stop latches. As soon as every axis stands still (at most 1 s), every
  enabled drive (armed or not, a gang follower included) is switched off and
  disarmed, and only then is a running tune,
  compare or readout told to end, so its restore writes find the drives off.
  A drive is never switched off while it still moves, which would let it
  coast. A vertical axis stays powered and holding, so it cannot fall, unless
  it is ticked "brake, off on STOP" on the Machine page: then STOP switches it
  off too and the brake holds it. The stop band offers one key to switch a
  held vertical axis off onto its brake. Gains written back with
  a stop latched (Discard, Apply changes?, a restore) reach the drive and leave
  it off: that counts as done, not as a failed re-enable. After a
  stop: clear it, then arm the axes again. A tune, Compare, engine compare or test
  move that was under way ends for good: it does not go on after Clear stop, and
  it never clears a STOP itself (a tune does clear the stop of its own following
  error trip). Escape only
  does this while a drive is armed or a run is going; with nothing enabled it
  keeps its normal job of closing a dialog. If the server does not confirm the
  stop, a red band says so and tells the user to use the machine's E-stop.
  The stop's log line names where it came from, as its second field:
  `stop  STOP key  motion halted  drives off and disarmed` (also `Esc key`,
  `Quit`, `CLI`, `MCP`, `disconnect`, and `page, no source` for a page loaded
  before sources existed). The page sends `{"source": "button"}` or
  `{"source": "esc"}`; the stop reason the core latches is "user stop" either way.
- **Ganged axis out of square.** The core refuses to switch a racked pair
  on. With both drives off, Jog shows "Racked" and a **Set as square** key
  (`POST /api/axes/{axis}/rebase_gang`). Square the axis by hand first: the
  key takes the racking reference from where both sides stand. Writing gains
  that differ between the two drives switches the pair off first (a vertical
  pair refuses the write). From verify on, racking above the gate counts as
  unstable.
- **Starting motion** always takes two steps for a tune run: the confirmation
  lists stroke, feed, cycles and the travel window per axis, and the start key
  stays disabled until "At the machine, path clear, E-stop within reach." is ticked. Jogs and the single
  test move are one click, and say on the key what they will do.
- **Writes** to a drive are never one click: edits are collected, shown as
  old and new, and confirmed.
- **Marking a step.** A finished run (on Tune and in History) shows the step
  number under every ladder point. Pick a step, then **Ringing** (tick
  *Severe* for a bad one) or **Clean**. A marked number is drawn on a
  coloured box: green for clean, amber for ringing, with a frame for severe. Once a
  step is marked as ringing, one main key appears: **Re-tune below step N**. It
  opens Tune with the axis chosen and the limits listed.
  The tick is never set for you. *Remove limits* goes back to a plain run.
  History says which run a re-tune came from, and which re-tunes a run has.
- **Lost server.** If the WebSocket drops, an amber band says the values are
  stale; the page reconnects by itself.
- **Reloading mid-run** shows the whole run again. The page asks
  `GET /api/runs/<id>` for the events so far and rebuilds the timeline, the
  ladder, every move and the event log from them; events that arrive on the
  socket meanwhile are held and replayed after. The same happens when the
  socket drops and comes back during a run. If the server cannot give the
  events (DemoService only keeps a run once it has finished), the run view says
  it joined part way through and shows what happens from then on.
- **Keyboard.** Everything is reachable with Tab; focus is a blue ring on the
  panel and a light outline on glass. The gain ladder is one tab stop: Left and
  Right (or Up and Down) walk the steps, Home and End jump to the first and
  last, and the move and spectrum follow. Each step is also a listbox option
  with its gain, score and verdict in words, for a screen reader.
- **Saving the setup on a connected bus.** The interface, the bus cycle, which
  drive is which axis and the limit inputs are fixed when the bus is opened.
  Changing one of them turns Save into a prompt that lists what will happen
  (disarm, disconnect, save, connect again) and does it in one go. Any other
  change with an axis armed prompts to disarm first, because the origin is
  lost. Everything else saves directly and applies the next time an axis is
  armed.
- **What a peak is called.** The service reports the largest spectral peak on
  every move. The spectrum calls it a resonance only when the engine judged
  the move ringing or high-frequency; on a stable move it is marked "largest
  peak" in grey, because it is usually the test move's own harmonic.
- **Jitter.** The top bar shows worst and RMS. The worst value turns amber over
  a quarter of the cycle time and red over half. `bus.realtime: false` in the
  state adds a "not real-time" tag (the service does not send that key yet).
- **Live replay** (issue #16, replay service only). The replay bar under the
  top bar plays a recorded run folder at the speed it was recorded, through
  the normal Tune run view: the recorded run (a select), **Play run** /
  **Pause run**, a seek bar, the run clock `mm:ss.s` (time since the run
  started, as recorded, to sync with a video by hand) and the speed (0.25 to
  4×). Choosing a run opens Tune at 00:00.0, paused. The server re-sends the
  recorded `events.json` with its original spacing
  (`djr_a6_autotune/server/live_replay.py`); a seek back sends `tune.started`
  and every event up to the new time at once, and the page rebuilds the run
  from them as it does after a reload. On a replayed run the run head shows
  **Run clock** instead of Elapsed, the event log shows the run clock, Cancel
  run is not offered (the bar holds pause and seek; `POST /api/tune/cancel`
  shows the rest of the recording at once), and a note says the recording has
  no live scope stream. The simulated scope is off while a run is loaded, so
  nothing simulated passes for measured. State key: `replay_player`
  (`run_id`, `t`, `duration`, `playing`, `speed`, `ended`, `has_scope`).
  Routes: `GET /api/replay/live`, `POST /api/replay/live/load`, `play`,
  `pause`, `seek` (`{"t": s}`), `speed` (`{"speed": x}`).
- **Optional state keys.** `sim` puts a "simulator" tag in the top bar;
  `replay` puts a "replay" tag there and the replay bar (above);
  `fallback` with `fallback_reason` adds a one-line notice that only the
  simulator can be opened, with the reason behind "Why". Per axis,
  `profile_name` is shown on Tune and Machine, `tunable: false` makes
  the axis jog-and-monitor only (it cannot be ticked on Tune), and `di_labels`
  name the inputs on Machine and Limits. `unit` is used when the saved
  setup has not arrived yet. The UI works without any of them.

## The server side

`djr_a6_autotune/server/app.py` serves the built UI and implements the HTTP API and
`/ws` from [../ARCHITECTURE.md](../ARCHITECTURE.md) on top of any
`contracts.Service`:

- Service calls block, so each runs in a thread pool. `stop`, `clear_stop` and
  `tune/cancel` use a separate small pool so they are never queued behind a
  slow call.
- Events from `Service.subscribe` arrive on worker threads and are handed to
  the event loop with `call_soon_threadsafe`. Each WebSocket keeps only the
  newest `state`, the last ten `scope` batches, and an ordered queue of
  everything else (2000 deep; a client that falls further behind is closed
  and reconnects).
- Because it can move a machine, the server refuses requests another web page
  could forge: writes and WebSockets with a foreign `Origin`, non-JSON bodies,
  and (when bound to loopback) a `Host` header that is not loopback. Writes
  also need the session token. The server never serves it: the app's window
  asks Python through pywebview's bridge, a browser shows **Pair this
  browser** at its first write and trades the code printed in the terminal
  (`web/src/lib/pair.svelte.ts`; `api.ts` adds the header). Until paired a
  browser reads only. See ARCHITECTURE.md.
- `index.html` is served `no-store`; hashed files under `assets/` are
  immutable for a year.
- Service errors map to HTTP: `ValueError` 400, `KeyError` 404, `RuntimeError`
  and `OSError` 409, anything else 500, always as `{"error": "..."}`.

`python -m djr_a6_autotune.server.demo` runs it on `DemoService`
(`djr_a6_autotune/server/demo_service.py`): four synthetic A6-EC drives, live state,
jogging, limit switches, parameters with backups, and tune runs that emit the
same events the real engine does. It also registers `POST /api/demo/input`
(press a simulated switch), which exists only for services that offer
`demo_set_input`.
