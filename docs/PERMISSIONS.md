# Permissions for real hardware

The simulator (`sim://…`) needs nothing. Talking to real drives needs two
things from the operating system: a raw socket on the EtherCAT network port,
and (for good timing) real-time scheduling. DJR A6 Autotune does not need to run as
root and should not.

## With the .deb package: nothing to do

The package does the root steps itself and needs no log out
([INSTALL.md](INSTALL.md) lists what it changes). How it gives the app its
rights, so you can judge it:

- The four capabilities in the table below sit on one small program,
  `/usr/lib/djr_a6_autotune/djr_a6_autotune-launch`, not on Python. It starts
  exactly one thing: `/usr/bin/python3 -I /usr/lib/djr_a6_autotune/launch.py`,
  both owned by root.
- Only members of the `djr-a6-autotune` group get the capabilities. The
  launcher looks the group up when it starts, so adding someone works at once.
  Anyone else gets the app without them: the simulator works, real drives do
  not.
- Nothing of the caller's reaches Python as code. The environment is rebuilt
  from a short list (display, language, home), so `PYTHONPATH`, `LD_PRELOAD`,
  GTK and Qt module paths and the app's own `DJR_A6_AUTOTUNE_*` overrides are
  dropped. `-I` makes Python ignore the working folder and the user's own
  packages. Arguments come after the script name, so none is read as a Python
  option.
- Only `serve` (or no command), `scan`, `interfaces`, `bus`, `tune` and
  `check` keep the capabilities. Every other command (the CLI client
  commands, `mcp`, `import-linuxcnc`, and any other spelling, such as
  `-- mcp`) drops them all before its code runs, so the MCP SDK from your own
  folder never runs with one. This is an allow-list: until 2027-01-01 it was a
  list of client commands, and `djr_a6_autotune -- mcp` (which Python 3.13's
  argparse reads as `mcp`) kept all four.
- The app's first act is to stop passing the capabilities on. A browser, the
  web view's helper processes and `sudo` for the bus helper start with none.
- Another program of yours cannot attach a debugger to the running app: the
  kernel refuses that for a process with more capabilities than the debugger.
- What it does not stop: a program already running as a group member can use
  the app itself, through its local web API. So group membership means "may
  move this machine". It also has not been reviewed by anyone outside this
  project.
- The bus handover helper is the same script as below, in `/usr/sbin`, and the
  sudoers rule names the `djr-a6-autotune` group instead of `realtime`.

`packaging/deb/test-launcher.sh` tests all of this (run in CI): a member gets
the capabilities, a child process and an outsider get none, only the allowed
commands keep them (`-- mcp`, `mcp` and the client commands get none), and
code planted in the environment, the working folder and the arguments does not
run.

## Who can move the machine

Anyone who can reach the app can move the machine. The app listens on
loopback (127.0.0.1) unless started with `--host`, refuses requests whose `Host` or `Origin` is not its
own, and needs a session token on every request that moves an axis or writes
to a drive or the bus. The token is new each time the app starts and is never
served over HTTP. The app's own window gets it from Python directly (the web
view's bridge). A browser, on this PC or another, shows **Pair this browser**
at its first write and needs the pairing code that the app printed in the
terminal it was started from, for example:

```
Browser pairing code: K7QM-3XPD  (for a browser or another PC; the app's own window needs none)
```

Until paired a browser reads only. Five wrong codes switch pairing off until the
app restarts (the window keeps working). Started from the desktop shortcut
(no terminal), no code is printed: use the window, or start the app from a
terminal to use a browser. The page also refuses to be shown inside another
page's frame.

Bound to one address (`--host 192.168.1.20`), the app answers that address
and this PC's host names. Bound to every address (`--host 0.0.0.0`), it will
not start unless you name what the other PC will type, with
`--allowed-host mill-pc --allowed-host 192.168.1.20` (repeatable). Any other
`Host` header gets a 403. Tune, Compare and the test move also need the
at-the-machine confirmation. Stop and Cancel run work without the token, always:
a page that is not paired sends them at once and asks for no code. Anything else
pressed on an unpaired page asks for the code and is not sent, also after the
code is typed: press again. Only what files something away (a mark, a backup, an
import) goes out by itself then.

What this stops: another web page, a script, or an assistant with a shell on
this PC trying the API (until 2027-01-01 the page and `GET /api/session` handed
the token to anyone who asked: one `curl` moved the machine). What it does not
stop, so keep untrusted programs off the machine PC:

- A program that can read the terminal's output, or a file it was redirected
  to (for example `serve > log.txt`), has the pairing code.
- Started without capabilities (the simulator, or a source install without
  `setcap`), the app can be debugged by another program of yours, which can
  then read the token from its memory. From the .deb the kernel refuses that.
- `at_machine` is still a field the page sends; it stops a slip, not a program
  that has the token.
- Over `--host` the pairing code and the token cross the network in plain
  HTTP. Use it on a network you trust. Details: [ARCHITECTURE.md](../ARCHITECTURE.md#who-may-call-a-write-route).

Everything below describes the source install, and what the pieces are.

## Before anything else: one master at a time

DJR A6 Autotune is its own EtherCAT master. It cannot share the port with
LinuxCNC. Close LinuxCNC, hand the port over, tune, hand it back.

### With the handover helper (buttons, no terminal)

Install it once (the installer's sudo steps print these with your paths):

```sh
sudo install -m 755 -o root -g root djr_a6_autotune/packaging/djr_a6_autotune-bus /usr/local/sbin/
sudo visudo -cf djr_a6_autotune/packaging/djr_a6_autotune-bus.sudoers && \
  sudo install -m 440 -o root -g root djr_a6_autotune/packaging/djr_a6_autotune-bus.sudoers /etc/sudoers.d/djr_a6_autotune-bus
```

After that:

1. Close LinuxCNC. The app never does this for you, and it refuses to take
   the bus while LinuxCNC runs.
2. On the Machine screen press **Connect to drives** (or `djr_a6_autotune bus take`).
   It stops the IgH master, waits for the network port to come back, tells
   NetworkManager to leave it alone and looks for the drives.
3. When you are done press **Hand drives back to LinuxCNC** (or
   `djr_a6_autotune bus give`). It disconnects, then starts the IgH master.
   It refuses while an axis is armed or a run is going.
4. Start LinuxCNC and home.

`djr_a6_autotune bus status` says who has the port.

What the helper is, so you can judge it:

- One bash script, root-owned, in `/usr/local/sbin`. The sudoers rule lets
  members of the `realtime` group run it as root without a password, with
  one of three fixed words: `status`, `take`, `give`.
- It reads the port (MAC address) and the driver from `/etc/ethercat.conf`.
  The caller cannot name an interface, a module or a command.
- `take`: `systemctl stop ethercat`; if the port is still missing (a native
  driver such as `ec_e1000e` whose stock driver did not come back), `modprobe`
  of the stock driver named in `DEVICE_MODULES`; `nmcli device set <port>
  managed no`; `ip link set <port> up`.
- `give`: `rmmod` of a stock driver only if `take` loaded it, then
  `systemctl start ethercat`. Stop and start, never `restart`.
- The trade-off: anyone in the `realtime` group can stop and start the
  EtherCAT master without a password. On a machine PC that is the person at
  the machine. `take` refuses while LinuxCNC is running, so it cannot pull
  the bus out from under a running job.
- Re-run the first `install` line after updating the app; the installer says
  when the installed copy is out of date.

The script is tested against a fake `/etc`, `/sys` and stub commands
(`tests/service/test_handover.py`). On the mill, `take` has run (2026-12-08); **`give` has not run on a real PC yet.**

### By hand

1. Close LinuxCNC.
2. Stop the IgH master: `sudo systemctl stop ethercat` (or `sudo ethercatctl stop`).
3. If the IgH master uses a **native** driver (this mill does: `ec_e1000e`),
   the port is not a normal network interface while that driver is loaded, and
   DJR A6 Autotune will not see it. Stopping the service unloads it and loads
   the stock driver again. If the port is still missing afterwards, load the
   stock driver for the session:

   ```sh
   sudo modprobe e1000e
   ```

   Going back: `sudo rmmod e1000e` (only if you loaded it), then
   `sudo systemctl start ethercat`. Use stop → rmmod → start, not `restart`
   (see the repo's `docs/SETUP.md`).
4. Tell NetworkManager to leave the port alone, or it will send DHCP and IPv6
   frames onto the EtherCAT wire:
   `nmcli device set <ifname> managed no`

DJR A6 Autotune checks this itself. Scanning or connecting while the IgH master is
loaded is refused with a message that names what it found and what to
press or type. To ask without connecting:

```sh
~/.local/lib/djr_a6_autotune/venv/bin/python3 -m djr_a6_autotune.bus.rt conflict <ifname>
```

The first time on a machine, follow `FIRST_RUN.md`: it goes from this check
through a bus check that cannot enable a drive, before anything moves.

## Linux: what the core asks for

| Need | Why | Without it |
|---|---|---|
| `CAP_NET_RAW` | Open a raw packet socket on the EtherCAT port | Connect fails with a message that points here |
| `CAP_NET_ADMIN` | Switch the EtherCAT port to promiscuous mode (the EtherCAT library, SOEM, does this when it opens the port and treats a refusal as a failure) | Connect fails with the same message |
| `CAP_SYS_NICE` or an `rtprio` limit | `SCHED_FIFO` for the cyclic thread | Runs with normal scheduling; jitter is worse and the status shows "not real-time" |
| `CAP_IPC_LOCK` or a `memlock` limit | `mlockall`, no page faults in the cyclic thread | Runs unlocked; the status says so |
| Write access to `/dev/cpu_dma_latency` | Keep the CPU out of deep sleep states while connected | Skipped silently; on this PC the `performance` governor already helps |

Only the first one is required. A PREEMPT_RT kernel (the mill PC has one)
plus the next two is what makes the timing good.

### Recommended: group limits for timing, a capability for the socket

Real-time priority and memory locking can be granted to a group with no
capabilities at all. Create `/etc/security/limits.d/99-djr_a6_autotune.conf`:

```
@realtime  -  rtprio   90
@realtime  -  memlock  unlimited
```

```sh
sudo groupadd -f realtime
sudo usermod -aG realtime $USER      # log out and in again
```

The raw socket does need a capability. File capabilities go on a binary, and
the binary here is the Python interpreter, so give it to a **private copy**
inside the project's virtual environment, never to `/usr/bin/python3`:

```sh
python3 -m venv --copies ~/djr_a6_autotune-venv        # --copies: a real file, not a symlink
~/djr_a6_autotune-venv/bin/pip install -e djr_a6_autotune
sudo setcap cap_net_raw,cap_net_admin+ep ~/djr_a6_autotune-venv/bin/python3
getcap ~/djr_a6_autotune-venv/bin/python3              # check
```

If you skip the limits file, add the other two to the same command:
`sudo setcap cap_net_raw,cap_net_admin,cap_sys_nice,cap_ipc_lock+ep ~/djr_a6_autotune-venv/bin/python3`.

Trade-offs you should know about:

- **Anything run with that interpreter gets the capability**, not just
  DJR A6 Autotune. `CAP_NET_RAW` lets a program sniff and forge packets on every
  interface, and `CAP_NET_ADMIN` lets it reconfigure them. Keep the venv owned by you, don't use it for other projects, and
  don't make it world-writable.
- A binary with file capabilities runs in "secure execution" mode: the loader
  **ignores `LD_LIBRARY_PATH` and `LD_PRELOAD`**. DJR A6 Autotune loads its library by
  full path, so it is not affected, but the AddressSanitizer test run (which
  uses `LD_PRELOAD`) has to use a different interpreter.
- `setcap` is lost when the file is replaced: re-run it after recreating the
  venv or upgrading Python inside it.
- It does not work on filesystems mounted `nosuid`, and not through a symlink
  (hence `--copies`).

### Alternatives

| Approach | Good | Bad |
|---|---|---|
| `sudo djr_a6_autotune` | Nothing to set up | The web server, the browser-facing code and every dependency run as root. Not recommended |
| `systemd` unit with `AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN CAP_SYS_NICE CAP_IPC_LOCK`, `User=you`, `LimitRTPRIO=90`, `LimitMEMLOCK=infinity` | No capability on any file; easy to switch on and off; clean logs | Needs a unit file; started with `systemctl`, not from a terminal |
| One-off: `sudo capsh --caps='cap_net_raw,cap_net_admin,cap_sys_nice,cap_ipc_lock+eip cap_setpcap,cap_setuid,cap_setgid+ep' --keep=1 --user=$USER --addamb=cap_net_raw,cap_net_admin,cap_sys_nice,cap_ipc_lock -- -c 'djr_a6_autotune'` | No permanent change | Long command, needs `sudo` each time |
| A small launcher that holds the capabilities and starts Python with them (what the .deb package does, see the top of this page) | No capability on Python, no log out, limited to a group | One more program to trust |

### Checking

After connecting, the status panel (and `RtBus.snapshot_extra()`) shows
`rt_scheduled`, `memory_locked`, a note that names what was refused, and the
jitter figures. With everything granted on the PREEMPT_RT kernel, expect
jitter in the tens of microseconds. Hundreds of microseconds or overruns means
the thread is not real-time: fix that before tuning.

Useful commands:

```sh
ulimit -r ; ulimit -l                   # rtprio and memlock limits of this shell
getcap ~/djr_a6_autotune-venv/bin/python3
ip -br link                             # interface names
```

## Windows

Best effort. CI builds the core and runs the simulator tests on Windows; real
drives have not been tried there. The simulator works without Npcap.

- Install **Npcap** (https://npcap.com), with "WinPcap API-compatible mode"
  ticked. SOEM uses it to send and receive raw frames. Npcap's free licence is
  for personal use on a limited number of machines; check it before
  redistributing.
- Run DJR A6 Autotune from a normal account. Npcap can be installed so that only
  administrators may capture; if so, either run elevated or reinstall without
  that restriction.
- Interfaces are listed by their Npcap device name (`\Device\NPF_{…}`).
- Windows is not a real-time system. The core raises its thread priority and
  uses a high-resolution timer, but expect jitter in the hundreds of
  microseconds, and more under load. Disable power saving on the network
  adapter ("Energy Efficient Ethernet", "Green Ethernet") and use the High
  Performance power plan. It is fine for looking at drives and for gentle
  moves; do the real tuning from the Linux machine.
