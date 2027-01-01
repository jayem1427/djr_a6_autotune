# Installing DJR A6 Autotune

Linux is the primary platform. Windows works for looking at drives and gentle
moves. Everything can be tried on the built-in simulator with no hardware and
no special permissions.

## Linux: the package

**Not yet tested on a real machine.** The package is built and exercised by
CI on Ubuntu 24.04 with simulated drives (install, run, remove). Nobody has
used it with a real network card, on a fresh PC that never had LinuxCNC, or
on a LinuxCNC ISO install. Until that is done, the source install below is
the one that has run on the mill.

```sh
sudo apt install ./djr-a6-autotune_<version>_amd64.deb
djr_a6_autotune
```

Get the `.deb` from the **djr-a6-autotune-deb** artifact of the branch's CI
run on GitHub (Actions tab), or build it: `packaging/build-deb.sh`.

No compiler, no `git`, no download and no log out. It needs Ubuntu 24.04 or
Debian 13 or newer, or Ubuntu 24.04 or newer (Debian 12 and Ubuntu 22.04 ship
`python3-aiohttp` 3.8 and an older numpy; the app needs aiohttp 3.9 and numpy
1.24: use the source install there).

To check the PC afterwards: `djr_a6_autotune check`. The Machine screen shows
the same list when something is missing, with the command that fixes it.

### What the package changes

| What | Where | Why |
|---|---|---|
| The app and the prebuilt real-time core | `/usr/lib/djr_a6_autotune` | |
| The command, a menu entry and an icon | `/usr/bin/djr_a6_autotune`, `/usr/share/applications`, `/usr/share/icons` | |
| A group, `djr-a6-autotune`, with the person who ran the install in it | `/etc/group` | Only its members may use real drives |
| Four capabilities on the launcher (not on Python) | `/usr/lib/djr_a6_autotune/djr_a6_autotune-launch` | Open the EtherCAT port, real-time priority, locked memory |
| The bus handover helper and its sudoers rule | `/usr/sbin/djr_a6_autotune-bus`, `/etc/sudoers.d/djr_a6_autotune-bus` | The Connect to drives and Hand drives back to LinuxCNC buttons |

It never touches `/etc/ethercat.conf` and never stops or starts LinuxCNC's
EtherCAT master while installing. What each of these allows is in
[PERMISSIONS.md](PERMISSIONS.md).

Another person on the same PC: `sudo adduser NAME djr-a6-autotune`, then
start the app again.

With `python3-webview` installed (apt does this by default) the app opens its
own window. Without it the app opens in your browser, and a menu-entry start
has no window of its own: start it from a terminal then.

### Removing

```sh
sudo apt purge djr-a6-autotune
```

This takes away everything in the table, the group included. Your setup,
backups and run history in `~/.config/djr_a6_autotune` and
`~/.local/share/djr_a6_autotune` are kept.

## Linux: from source

For development, for Debian 12, or for a distribution without `apt`. This is
the install that has run on the mill.

### 1. What you need first

- Python 3.10 or newer with the `venv` module
- a C compiler and `make`
- `git` (the build downloads SOEM, the EtherCAT library, from GitHub)

On Debian or Ubuntu:

```sh
sudo apt install python3 python3-venv build-essential git
```

CMake 3.28 or newer is also needed, but you do not have to install it: if the
system one is missing or older (Debian 12 has 3.25), the installer puts a
private copy inside DJR A6 Autotune's own folder.

### 2. Install

```sh
git clone https://github.com/jayem1427/djr_a6_autotune
djr_a6_autotune/packaging/install.sh
```

Run it as your normal user. It never runs `sudo`. If a package is missing it
says which one and stops. It takes about a minute and does this:

| What | Where |
|---|---|
| A Python environment with its own copy of the interpreter | `~/.local/lib/djr_a6_autotune/venv` |
| The real-time core, built and self-tested on simulated drives | `~/.local/lib/djr_a6_autotune/build` (log: `build.log` next to it) |
| The `djr_a6_autotune` command | `~/.local/bin/djr_a6_autotune` |
| A menu entry, an icon and a **desktop shortcut** (no terminal: the app has a Quit button, and starting it again only opens the page of the one already running; its output goes to `~/.local/state/djr_a6_autotune/app.log`) | `~/.local/share/applications/djr_a6_autotune.desktop` |

Options:

| Option | Effect |
|---|---|
| `--sim-only` | Simulator only. No SOEM, no download, no GPL code in the build |
| `--window` | Also install `pywebview`, so the app opens in its own window instead of a browser tab. Needs the system's GTK/WebKit or Qt WebEngine Python bindings |
| `--steps` | Print the sudo steps again without changing anything |
| `--uninstall` | Remove everything in the table above |
| `DJR_A6_AUTOTUNE_PREFIX=/some/dir` | Install somewhere other than `~/.local/lib/djr_a6_autotune` |
| `PYTHON=/usr/bin/python3.12` | Build the environment from a specific interpreter |

### 3. Try it on the simulator

![Connected to the simulator](screenshots/01-machine-1920.png)

*What you should see once the simulator is connected.*

```sh
djr_a6_autotune serve --sim
```

Four simulated A6-EC drives, nothing moves. Arm an axis, jog it, run a tune.
If `djr_a6_autotune` is "not found", `~/.local/bin` is not on your `PATH`: open a new
terminal, or run `~/.local/bin/djr_a6_autotune`.

### 4. The steps that need sudo (real drives only)

The installer ends by printing these with the right paths for your machine,
and marks the ones already done. `install.sh --steps` prints them again, and
`djr_a6_autotune check` (or the Machine screen) says which are still missing.
[PERMISSIONS.md](PERMISSIONS.md) explains each one and the alternatives.

1. **Raw socket.** Lets DJR A6 Autotune's private Python open the EtherCAT port.
   Required.

   ```sh
   sudo setcap cap_net_raw,cap_net_admin+ep ~/.local/lib/djr_a6_autotune/venv/bin/python3
   ```

2. **Real-time priority and locked memory.** Recommended; without it the app
   still runs, but the jitter shown in the top bar is much worse.

   ```sh
   sudo install -m 644 djr_a6_autotune/packaging/99-djr_a6_autotune.conf /etc/security/limits.d/
   sudo groupadd -f realtime
   sudo usermod -aG realtime $USER      # then log out and in again
   ```

3. **Bus handover helper.** Only if the PC also runs LinuxCNC with the IgH
   EtherCAT master. Lets the app stop and start that master itself, with the
   **Connect to drives** and **Hand drives back to LinuxCNC** buttons, so nobody needs a
   terminal after this. Recommended; what it is and what it may do is in
   [PERMISSIONS.md](PERMISSIONS.md).

   ```sh
   sudo install -m 755 -o root -g root djr_a6_autotune/packaging/djr_a6_autotune-bus /usr/local/sbin/
   sudo visudo -cf djr_a6_autotune/packaging/djr_a6_autotune-bus.sudoers && \
     sudo install -m 440 -o root -g root djr_a6_autotune/packaging/djr_a6_autotune-bus.sudoers /etc/sudoers.d/djr_a6_autotune-bus
   ```

   Without it: close LinuxCNC and `sudo systemctl stop ethercat` before
   connecting, `sudo systemctl start ethercat` afterwards.

### 5. Run it on real drives

```sh
djr_a6_autotune
```

Press Scan for drives on the Machine screen (it connects when it finds them) and fill in the axis rows. Start with
short travel limits and a dry run.

### Updating

```sh
cd djr_a6_autotune && git pull
packaging/install.sh
```

The existing Python environment is kept, so the `setcap` from step 1 stays in
place. Your setup, backups and run history live in `~/.config/djr_a6_autotune` and
`~/.local/share/djr_a6_autotune` and are not touched by installing or uninstalling.

### Removing

```sh
djr_a6_autotune/packaging/install.sh --uninstall
sudo rm /etc/security/limits.d/99-djr_a6_autotune.conf     # if you installed it
sudo rm /etc/sudoers.d/djr_a6_autotune-bus /usr/local/sbin/djr_a6_autotune-bus   # the handover helper
```

Do not keep both installs for long: with both, `djr_a6_autotune` on your
`PATH` may be either one. `djr_a6_autotune check` says which it is.

## Windows

Best effort. Windows is not a real-time system, so use a 2 to 4 ms cycle and
do the real tuning from a Linux machine.

You need Python 3.10+, CMake 3.28+, Git and the Visual Studio C++ build tools
("Desktop development with C++"). Then, in PowerShell:

```powershell
git clone https://github.com/jayem1427/djr_a6_autotune
powershell -ExecutionPolicy Bypass -File djr_a6_autotune\packaging\install.ps1
```

It installs into `%LOCALAPPDATA%\djr_a6_autotune` and adds a Start menu entry. Add
`-SimOnly` for a simulator-only build that needs neither SOEM nor Npcap.

There is no Windows installer package and Npcap is not bundled (its free
licence does not allow that). For real drives, download
[Npcap](https://npcap.com) yourself and install it with "WinPcap
API-compatible mode" ticked. Until Npcap is installed, a full (non
`-SimOnly`) build cannot start at all, including its simulator, because the
core library needs Npcap's `wpcap.dll` to load. More in
[PERMISSIONS.md](PERMISSIONS.md#windows).

## Troubleshooting

The rows about the installer and `~/.local` are for the source install.
With the package, start with `djr_a6_autotune check`.

| Symptom | Cause and fix |
|---|---|
| Package: "You are not in the djr-a6-autotune group" | `sudo adduser $USER djr-a6-autotune`, then start the app again. No log out |
| Package: `apt` says `python3-aiohttp (>= 3.9)` is not installable | Debian 12, Ubuntu 22.04 or older. Use the source install |
| Installer: "the core did not build" | Read the last lines it printed, or `~/.local/lib/djr_a6_autotune/build.log`. With no internet the SOEM download fails: use `--sim-only` |
| Installer: "Missing packages" | Run the one command it prints, then the installer again |
| Connect fails with a permissions message | Step 1 above was skipped, or the environment was recreated since. `/usr/sbin/getcap ~/.local/lib/djr_a6_autotune/venv/bin/python3` should show `cap_net_admin,cap_net_raw=ep` (both: with only `cap_net_raw` the message is the same) |
| `setcap` says "Operation not supported" | Your home folder is on a filesystem mounted `nosuid` or without extended attributes. Install elsewhere: `DJR_A6_AUTOTUNE_PREFIX=/opt/djr_a6_autotune` (a folder you own) |
| The EtherCAT port is not in the list | Another master owns it. Close LinuxCNC and stop the IgH master (step 3) |
| Jitter in the top bar is in the hundreds of µs | Step 2 was skipped, or you have not logged out and in since. `ulimit -r` should print 90 |
| No window opens | Without `pywebview` the UI opens in your browser. The address is printed in the terminal (default `http://127.0.0.1:8765`) |
| Windows: the app fails to start after a full build | Npcap is not installed, or was installed without WinPcap-compatible mode |
