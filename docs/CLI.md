# The command line

`djr_a6_autotune` can be driven from a terminal, a script or Claude Code. It
talks to the app that is already running on this PC. It can read runs, mark the
step that rang, propose a re-tune and stop. It cannot move an axis or write to a
drive: a person at the machine starts every run, in the app.

The command line has the same powers as the MCP server ([MCP.md](MCP.md)) and
uses the same client, so the two can never drift apart. Not yet tried on a real
machine. Everything here is tested on the simulator.

## Set up

Start the app as usual (`djr_a6_autotune`). Then, in another terminal:

```sh
djr_a6_autotune status
```

If the app runs on another port, add `--port 8770` to any command.

## Commands

Every command prints text by default. Add `--json` for the exact data (the same
shape the MCP tools return).

| Command | What it does | Effect |
|---|---|---|
| `status` | connection, axes, stop latch, run in progress | none |
| `watch [--all] [--until-run-ends]` | follows the app live: one line per event (steps, log, stops, proposals); `--json` gives one JSON object per line | none |
| `runs list [--axis X] [--limit N]` | past runs, newest first, with rms error before and after | none |
| `runs show RUN` | one run: result, changed gains, every step | none |
| `runs step RUN AXIS STEP [--trace]` | one step: metrics, spectrum peaks, the trace (200 points at most) | none |
| `params AXIS` | parameters on the drive now | none (reads the drive) |
| `backups AXIS` | saved parameter backups | none |
| `preview AXIS --backup ID` or `--run RUN --step N` | old and new value of each parameter that would change | none |
| `marks list RUN` | marks on a run | none |
| `marks add RUN AXIS STEP [--kind ringing] [--severity slight] [--note TEXT]` | mark a step of a **finished** run | changes the run's `feedback.json` |
| `marks rm RUN AXIS STEP` | remove a mark | changes the run's `feedback.json` |
| `limits RUN [--axis X]` | the limits the marks give for a re-tune, with reasons | none |
| `propose retune AXIS RUN [--ceiling KEY=VALUE]` | put a re-tune on the Tune screen | none until a person starts it |
| `propose restore AXIS BACKUP` | put a restore on the Tune screen | none until a person accepts it |
| `proposal ID` | `pending`, `starting`, `accepted` (with the new run id), `refused` or `expired` | none |
| `stop` | the STOP key: ramps the axes down, switches the drives off, latches | **stops motion** |

`status` and `runs show` also show **Apply changes?**: a finished run whose new gains wait for an answer in the app (issue #18). The answer is given in the app only.

There is no command to start a run, arm, jog, write a parameter, restore a
backup, clear a stop, connect or change the setup. `--ceiling` can only make a
limit tighter than the marks give.

Following error is in thousandths of the axis unit (µm on a linear axis,
millidegrees on a rotary one).

## Exit codes and errors

| Code | Meaning |
|---|---|
| 0 | done |
| 1 | the app refused (the reason is printed), answered with an error page, or did not answer in time (it is running but busy); `watch --until-run-ends` also exits 1 when the run ends failed or cancelled |
| 2 | bad usage, including a `--port` outside 1-65535 and a step or `--limit` below 1 |
| 3 | the app is not running, or the program on the port is not this app |

Errors go to stderr. With `--json` they are `{"error": "...", "code": N}`.

## Commands that do not need the app

These stay local and never enable a drive:

- `check`: is this PC set up for real drives? Changes nothing.
- `interfaces`, `import-linuxcnc PATH [--save]`.
- `bus status|take|give`: hand the EtherCAT port over from LinuxCNC (needs `sudo`).
- `scan IFACE`: refused while the app runs, because the app holds the bus.
- `tune --sim ...`: a headless run on the **simulated** machine, for demos and
  tests. On real drives it is refused before the bus opens. Tune in the app, or
  `propose retune` from a script.

## A session with Claude Code

Allow the read commands without a prompt in `.claude/settings.json`:

```json
{"permissions": {"allow": [
  "Bash(djr_a6_autotune status*)", "Bash(djr_a6_autotune runs *)",
  "Bash(djr_a6_autotune params *)", "Bash(djr_a6_autotune limits *)",
  "Bash(djr_a6_autotune proposal *)", "Bash(djr_a6_autotune watch*)"
]}}
```

Leave `marks`, `propose` and `stop` to prompt if you prefer. A line for
`CLAUDE.md`: "Use `djr_a6_autotune --help` and `--json`. Never start motion.
Propose, then ask the person at the machine to start it in the app."

A typical session:

```sh
djr_a6_autotune runs list --axis Y --json          # find the run
djr_a6_autotune runs step 20261226-101500 Y 12 --json
djr_a6_autotune marks add 20261226-101500 Y 12 --note "rang after the stop"
djr_a6_autotune limits 20261226-101500 --json
djr_a6_autotune propose retune Y 20261226-101500   # appears on the Tune screen
# at the machine: read it, tick, Start run
djr_a6_autotune proposal 3fa9c1d2e8b0 --json       # gives new_run_id
djr_a6_autotune watch --until-run-ends             # follow it; exits when it ends
djr_a6_autotune runs show <new run> --json         # compare
```

## How it is kept to these powers

- Every request says `X-DJR-Client: cli`. The app refuses such a request on any
  route outside the client list (`CLIENT_ROUTES` in `server/app.py`), even with
  the page's session token.
- The command line never has the session token, and starting motion needs it
  plus the at-the-machine tick.
- Marks and proposals made here show `CLI` in the app's log and in the run's
  record, the same way MCP ones show `MCP`.
- A mark made in the app is changed or removed only in the app. The CLI and
  MCP may replace or remove their own marks, never the person's "rang".
- No proposal while a finished run waits for Apply changes. A restore
  proposal expires if the backup file changes after it was shown.

This keeps the CLI itself, and an assistant that only has these commands, away
from motion. It is no defence against a program (or an assistant with a shell)
that reads the token from the page itself ([PERMISSIONS.md](PERMISSIONS.md#who-can-move-the-machine)).

## For developers

- `djr_a6_autotune/client.py`: `AppClient` (the route list, one HTTP call),
  `Tools` (one method per command and MCP tool, the trimmed JSON shapes).
  Field names in `--json` output are a contract: add fields, never rename them.
- `djr_a6_autotune/cli_client.py`: the commands and their text output.
- `djr_a6_autotune/mcp_server.py`: each MCP tool is one `Tools` call.
- A new command: add the route to `ROUTES` and `CLIENT_ROUTES` (a test checks
  they match), a `Tools` method, then the CLI command and the MCP tool.
- `watch` and the MCP wait tools read the app's event stream (`GET /ws`,
  on the client list). The server marks such a connection as a watcher: it is
  never counted as an open window and gets no scope data. Messages from it are
  ignored except `ping`.
- `tests/server/test_real_process.py` runs the real `serve --sim` (real core,
  simulated drives) and drives it with the CLI, `watch` and `mcp` on stdio.
