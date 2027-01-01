# Claude and the app (MCP)

`djr_a6_autotune mcp` lets Claude Desktop or Claude Code on the tuning PC read
runs, mark the step that rang, and prepare a re-tune. It cannot move an axis or
write to a drive. A person at the machine starts every run, in the app.

Not yet tried on a real machine. Everything here is tested on the simulator.

The same calls work from a terminal: [CLI.md](CLI.md). Each tool here is one
call on the client the command line uses (`djr_a6_autotune/client.py`), with
the same route list and the same results.

## Set up

Three commands, once:

```sh
djr_a6_autotune mcp --install-sdk   # the MCP SDK (version 2), into your own folder
djr_a6_autotune mcp --config        # prints the two setup lines below, with the full path
djr_a6_autotune mcp --check         # SDK found? app answering?
```

`--install-sdk` makes a Python venv in `~/.local/share/djr_a6_autotune/` and
installs `mcp>=2,<3` there with pip. It is for the .deb, whose system Python has
no MCP package; nothing outside your home folder changes. It needs
`python3-venv` (`sudo apt install python3-venv`) and internet access. Installed
with pip instead? `pip install "djr_a6_autotune[mcp]"` does the same.

Start the app as usual (`djr_a6_autotune`), then add the server to the client.

Claude Code:

```sh
claude mcp add djr-a6-autotune -- djr_a6_autotune mcp
```

Claude Desktop, in `claude_desktop_config.json` (Settings > Developer > Edit Config):

```json
{"mcpServers": {"djr-a6-autotune": {"command": "djr_a6_autotune", "args": ["mcp"]}}}
```

If the app runs on another port, add `--port 8770`. The server talks over
stdio and only to `127.0.0.1`. It opens no port of its own. From the .deb it
starts with no capabilities at all (the launcher drops them for every command
that only talks to the app), so the SDK in your folder never runs with one.

## A session

1. "The Y run rang from step 12 on."
2. Claude reads the run, marks step 12 and reads the limits that mark gives.
3. Claude makes a proposal. It appears on the **Tune** screen with every limit,
   the reason for it, and the moves.
4. Claude waits (`wait_for_proposal`). At the machine: read it, tick the
   at-the-machine box, press Start run. Or Refuse.
5. Claude waits for the run to end (`wait_for_run`), reads it and compares it
   with the old one. Apply changes stays a question for the person in the app.

## Tools

| Tool | What it does | Effect on a drive |
|---|---|---|
| `status` | connection, axes, stop latch, run in progress, a run waiting for Apply changes? (answered in the app only) | none |
| `list_runs`, `get_run`, `get_step` | runs, steps, one step's trace (200 points at most) | none |
| `get_params`, `list_backups` | parameters on the drive now, saved backups | none (reads) |
| `list_feedback` | marks on a run | none |
| `mark_step`, `remove_mark` | mark a step of a **finished** run, or remove the mark | none: changes the run's `feedback.json` |
| `limits_from_feedback` | the limits the marks give, with reasons | none |
| `preview_gains` | old and new value of each parameter for a backup or a step | none (reads) |
| `propose_retune`, `propose_restore` | put a proposal on the Tune screen | none until a person starts it in the app |
| `get_proposal` | `pending`, `starting`, `accepted` with the new run id, `refused` or `expired` | none |
| `wait_for_proposal` | returns when the person starts or refuses the proposal, or it expires (a stop voids it at once; a time-out is seen within 5 s). `timed_out` after `timeout_s`, 50 s default, 600 s max; the proposal it returns is always read at the end, never the copy from the start | none |
| `wait_for_run` | returns when a run ends: its result and up to 40 event lines (`timed_out` the same way; call again to keep waiting). With no run_id and no run in progress it returns at once with `reason: "no run in progress"` | none |
| `stop` | the STOP key: ramps the axes down, switches the drives off, latches | **stops motion** |

There is no tool to start a run, arm, jog, write a parameter, restore a backup,
clear a stop, connect or change the setup.

The waits run on the server's event loop, not on worker threads, and `stop`
has a thread of its own: open waits never hold up a stop (with 40 waits open
it answers in well under a second in the test).

An assistant with a **shell** tool cannot fetch the session token either: the
server never serves it over HTTP (the window gets it from Python, a browser
pairs with the code printed in the terminal). It could still read that code
if it can see the terminal's output, so do not start the app from a terminal
an assistant reads ([PERMISSIONS.md](PERMISSIONS.md#who-can-move-the-machine)).

`stop` is not an E-stop. A vertical axis stays powered and holding, as with
the STOP key.

## What a proposal can and cannot do

- Starting it needs the app page's session token and the at-the-machine tick.
  The MCP server has neither. The app also refuses any MCP or CLI request
  outside the shared client routes (`CLIENT_ROUTES`), with or without a token.
- The tick is never set for you. It clears when a proposal appears.
- One proposal at a time. It never changes once made, and Claude cannot
  withdraw or replace it: press Refuse.
- It expires after 10 minutes. It is also void when the drive's gains, the
  setup or the marks have changed, or a stop has latched, since it was made.
- A re-tune proposal starts from the limits the marks give. Claude can ask for
  tighter ones, never looser. It can set the gain ceilings and the noise limits,
  never above what the run itself allowed. Nothing else.
- A run in progress can be marked only in the app, because there a mark lowers
  a gain ([ALGORITHM.md](ALGORITHM.md#marks-during-a-run)).
- A ganged axis (two drives) can be restored only in the app.

Marks, proposals and `stop` appear in the app's log as `MCP` or "from MCP"; reads go to
the server's own log. A run started from a proposal says so in its record.

This guards against a mistaken or misled assistant. It is no defence against a
hostile program on the same PC ([PERMISSIONS.md](PERMISSIONS.md)).

## Problems

| Message | Cause |
|---|---|
| the app is not answering on http://127.0.0.1:8765 | the app is not running, or on another port (`--port`) |
| the MCP SDK is not installed | `djr_a6_autotune mcp --install-sdk`, or `pip install "djr_a6_autotune[mcp]"` in the app's Python |
| could not make a Python venv | `sudo apt install python3-venv`, then `--install-sdk` again |
| a wait comes back with `timed_out` | nothing went wrong: the client's tool call has a time limit. Call the tool again |
| a proposal is already pending | start or refuse it on the Tune screen, or wait 10 minutes |
| no marked step of this run gives a limit | mark a step first. A mark on the baseline gives no limit |
