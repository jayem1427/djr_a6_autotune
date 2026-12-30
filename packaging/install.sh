#!/usr/bin/env bash
# DJR A6 Autotune installer for Linux.
#
#   packaging/install.sh              build and install for this user
#   packaging/install.sh --sim-only   simulator only: no SOEM, no GPL code, no network
#   packaging/install.sh --window     also install pywebview (app window instead of a browser tab)
#   packaging/install.sh --steps      print the sudo steps again, change nothing
#   packaging/install.sh --uninstall  remove what this script installed
#
# Everything goes under your home folder. The script never runs sudo: the few
# steps that need root are printed at the end for you to run yourself.
#
# Environment:
#   DJR_A6_AUTOTUNE_PREFIX   install folder (default ~/.local/lib/djr_a6_autotune)
#   PYTHON            interpreter to build the venv from (default python3)
#   DJR_A6_AUTOTUNE_ALLOW_ROOT=1   allow running as root (containers, CI)
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
src=$(cd "$here/.." && pwd)
prefix=${DJR_A6_AUTOTUNE_PREFIX:-$HOME/.local/lib/djr_a6_autotune}
venv=$prefix/venv
bindir=$HOME/.local/bin
appdir=${XDG_DATA_HOME:-$HOME/.local/share}/applications
icondir=${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps
python=${PYTHON:-python3}
min_cmake="3.28"

sim_only=0; window=0; action=install
for arg in "$@"; do
  case "$arg" in
    --sim-only) sim_only=1 ;;
    --window) window=1 ;;
    --steps) action=steps ;;
    --uninstall) action=uninstall ;;
    -h|--help) sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "install.sh: unknown option $arg (try --help)" >&2; exit 2 ;;
  esac
done

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
note() { printf '  %s\n' "$*"; }
die()  { printf '\ninstall.sh: %s\n' "$*" >&2; exit 1; }

version_ge() { # version_ge HAVE WANT
  [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" = "$2" ]
}

pkg_hint() { # pkg_hint DEBIAN_PKGS FEDORA_PKGS ARCH_PKGS
  if command -v apt-get >/dev/null 2>&1; then echo "sudo apt install $1"
  elif command -v dnf >/dev/null 2>&1; then echo "sudo dnf install $2"
  elif command -v pacman >/dev/null 2>&1; then echo "sudo pacman -S $3"
  else echo "install: $1"; fi
}

# ---------------------------------------------------------------- sudo steps
print_steps() {
  local py=$venv/bin/python3 n=1 caps="" groups_now
  groups_now=$(id -nG 2>/dev/null || true)
  say "Steps that need sudo (run them yourself; this script never does)"
  note "The simulator needs none of this. Real drives need the first one;"
  note "the others make the timing good. Details: docs/PERMISSIONS.md"
  echo

  if [ -e "$py" ]; then caps=$(PATH=$PATH:/usr/sbin:/sbin getcap "$py" 2>/dev/null || true); fi
  if [[ "$caps" == *cap_net_raw* && "$caps" == *cap_net_admin* ]]; then
    note "[done] network capabilities are on $py"
  else
    note "$n. Let DJR A6 Autotune's own Python open the EtherCAT port (raw socket, promiscuous mode):"
    echo
    echo "       sudo setcap cap_net_raw,cap_net_admin+ep $py"
    echo
    note "   It is a private copy inside the install folder, not /usr/bin/python3."
    note "   Re-run this after any reinstall that recreates the venv."
    n=$((n + 1))
  fi

  if [[ " $groups_now " == *" realtime "* ]] && [ -e /etc/security/limits.d/99-djr_a6_autotune.conf ]; then
    note "[done] real-time limits file installed and you are in the realtime group"
  else
    note "$n. Real-time priority and locked memory for the 1 ms loop:"
    echo
    echo "       sudo install -m 644 $here/99-djr_a6_autotune.conf /etc/security/limits.d/"
    echo "       sudo groupadd -f realtime"
    echo "       sudo usermod -aG realtime ${USER:-$(id -un)}"
    echo
    note "   Then log out and back in."
    n=$((n + 1))
  fi

  if [ -e /etc/ethercat.conf ] || [ -e /dev/EtherCAT0 ] || command -v ethercat >/dev/null 2>&1; then
    local helper=/usr/local/sbin/djr_a6_autotune-bus rule=/etc/sudoers.d/djr_a6_autotune-bus
    if [ -x "$helper" ] && [ -e "$rule" ] && cmp -s "$here/djr_a6_autotune-bus" "$helper"; then
      note "[done] bus handover helper installed: the app's \"Connect to drives\" and"
      note "       \"Hand drives back to LinuxCNC\" buttons work without a terminal"
    else
      note "$n. This PC has the IgH EtherCAT master (LinuxCNC). Only one master can own the"
      note "   port. Install the handover helper once, and the app stops and starts the"
      note "   master itself (buttons on the Connect screen, or: djr_a6_autotune bus take / give):"
      echo
      echo "       sudo install -m 755 -o root -g root $here/djr_a6_autotune-bus /usr/local/sbin/"
      echo "       sudo visudo -cf $here/djr_a6_autotune-bus.sudoers && \\"
      echo "         sudo install -m 440 -o root -g root $here/djr_a6_autotune-bus.sudoers $rule"
      echo
      note "   It lets members of the realtime group run that one script as root. The script"
      note "   stops and starts the ethercat service (and the port's own network driver if"
      note "   the service leaves it unloaded), and refuses while LinuxCNC is running."
      note "   Re-run the first line after updating the app. Details: docs/PERMISSIONS.md"
      n=$((n + 1))
      echo
      note "   Without it, each time before connecting to real drives: close LinuxCNC, then"
      echo
      echo "       sudo systemctl stop ethercat"
      echo "       nmcli device set <port> managed no    # keep NetworkManager off the wire"
      echo
      note "   and to go back to LinuxCNC: sudo systemctl start ethercat"
      note "   (Stopping the service puts a native driver's port back by itself. If the port"
      note "   is still missing, see docs/PERMISSIONS.md.)"
    fi
  fi
  echo
}

# ---------------------------------------------------------------- uninstall
if [ "$action" = uninstall ]; then
  say "Removing DJR A6 Autotune"
  if [ -L "$bindir/djr_a6_autotune" ] && [[ "$(readlink "$bindir/djr_a6_autotune")" == "$venv/"* ]]; then
    rm -f "$bindir/djr_a6_autotune"; note "removed $bindir/djr_a6_autotune"
  fi
  rm -f "$appdir/djr_a6_autotune.desktop" "$icondir/djr_a6_autotune.svg"
  for d in "$(xdg-user-dir DESKTOP 2>/dev/null || true)" "$HOME/Desktop"; do
    [ -n "$d" ] && rm -f "$d/djr_a6_autotune.desktop"
  done
  if [ -d "$prefix" ] && [ -e "$prefix/.djr_a6_autotune-install" ]; then
    rm -rf "$prefix"; note "removed $prefix"
  elif [ -d "$prefix" ]; then
    note "left $prefix alone: it was not created by this script"
  fi
  note "Your setup, backups and run history are kept in ~/.config/djr_a6_autotune and"
  # shellcheck disable=SC2088
  note "~/.local/share/djr_a6_autotune. Delete them by hand if you want them gone."
  note "Root-owned leftovers, if you installed them: /etc/security/limits.d/99-djr_a6_autotune.conf"
  exit 0
fi

if [ "$action" = steps ]; then print_steps; exit 0; fi

# ---------------------------------------------------------------- checks
[ "$(uname -s)" = Linux ] || die "this script is for Linux. Windows: see docs/INSTALL.md."
[ "$(id -u)" -ne 0 ] || [ "${DJR_A6_AUTOTUNE_ALLOW_ROOT:-0}" = 1 ] || die "run this as your normal user, not root or sudo. (In a container: DJR_A6_AUTOTUNE_ALLOW_ROOT=1.)"

say "Checking what is needed"
missing_deb=(); missing_rpm=(); missing_arch=()
need() { missing_deb+=("$1"); missing_rpm+=("$2"); missing_arch+=("$3"); }

if ! command -v "$python" >/dev/null 2>&1; then
  need python3 python3 python
else
  pyver=$("$python" -c 'import sys; print("%d.%d" % sys.version_info[:2])')
  version_ge "$pyver" 3.10 || die "Python 3.10 or newer is needed; $python is $pyver. Set PYTHON=/path/to/newer/python3."
  note "python $pyver"
  "$python" -c 'import venv, ensurepip' >/dev/null 2>&1 || need python3-venv python3 python
fi
if command -v cc >/dev/null 2>&1 || command -v gcc >/dev/null 2>&1; then note "C compiler found"
else need build-essential "gcc make" base-devel; fi
command -v make >/dev/null 2>&1 || command -v ninja >/dev/null 2>&1 || need make make make
if [ "$sim_only" -eq 0 ] && ! command -v git >/dev/null 2>&1; then need git git git; fi

if [ "${#missing_deb[@]}" -gt 0 ]; then
  echo
  note "Missing packages. Install them, then run this script again:"
  echo
  echo "       $(pkg_hint "${missing_deb[*]}" "${missing_rpm[*]}" "${missing_arch[*]}")"
  echo
  exit 1
fi

# ---------------------------------------------------------------- venv
say "Python environment: $venv"
mkdir -p "$prefix"
: > "$prefix/.djr_a6_autotune-install"
if [ -x "$venv/bin/python3" ] && "$venv/bin/python3" -c 'import sys' >/dev/null 2>&1; then
  note "keeping the existing one (so a capability already set on it survives)"
else
  rm -rf "$venv"
  # --copies: a real interpreter file. File capabilities do not work through a symlink.
  "$python" -m venv --copies "$venv"
  note "created"
fi
# One interpreter file. "venv --copies" writes python, python3 and python3.X
# as three separate files, and a file capability (setcap cap_net_raw) sits on
# one file only. Keep python3, make the others links to it. A copy that
# already carries the capability becomes python3 (a rename keeps it).
for f in "$venv"/bin/python "$venv"/bin/python3.*; do
  if [ ! -e "$f" ] || [ -L "$f" ]; then continue; fi
  if [[ "$(PATH=$PATH:/usr/sbin:/sbin getcap "$f" 2>/dev/null || true)" == *cap_net_raw* ]] &&
     [[ "$(PATH=$PATH:/usr/sbin:/sbin getcap "$venv/bin/python3" 2>/dev/null || true)" != *cap_net_raw* ]]; then
    mv -f "$f" "$venv/bin/python3"
  fi
  ln -sfn python3 "$f"
done

pip() { "$venv/bin/python3" -m pip --disable-pip-version-check -q "$@"; }
pip install --upgrade pip

# ---------------------------------------------------------------- cmake
cmake_bin=""
if command -v cmake >/dev/null 2>&1; then
  have=$(cmake --version | awk 'NR==1 {print $3}')
  if version_ge "$have" "$min_cmake"; then cmake_bin=$(command -v cmake); note "cmake $have"; fi
fi
if [ -z "$cmake_bin" ]; then
  note "system cmake is missing or older than $min_cmake: installing a private one into the venv"
  pip install "cmake>=$min_cmake"
  cmake_bin=$venv/bin/cmake
fi

# ---------------------------------------------------------------- core
say "Building the real-time core"
cmake_args=(-S "$src/core" -B "$prefix/build" -DCMAKE_BUILD_TYPE=RelWithDebInfo)
if [ "$sim_only" -eq 1 ]; then
  cmake_args+=(-DDJR_A6_AUTOTUNE_WITH_SOEM=OFF); note "simulator only (no SOEM)"
else
  cmake_args+=(-DDJR_A6_AUTOTUNE_WITH_SOEM=ON); note "with SOEM (downloaded from GitHub on the first build)"
fi
log=$prefix/build.log
if ! { "$cmake_bin" "${cmake_args[@]}" && "$cmake_bin" --build "$prefix/build" -j "$(nproc 2>/dev/null || echo 2)"; } >"$log" 2>&1; then
  tail -n 30 "$log" >&2
  die "the core did not build. Full log: $log
  No internet? Try: $0 --sim-only"
fi
note "built"
if ! (cd "$prefix/build" && "$(dirname "$cmake_bin")/ctest" --output-on-failure) >>"$log" 2>&1; then
  tail -n 30 "$log" >&2
  die "the core's self-test failed. Full log: $log"
fi
note "self-test passed (simulated drives)"

# ---------------------------------------------------------------- package
say "Installing the app"
extra=""; [ "$window" -eq 1 ] && extra="[window]"
had_build=0; [ -e "$src/build" ] && had_build=1
pip install "$src$extra"
[ "$had_build" -eq 1 ] || rm -rf "$src/build"      # setuptools scratch, keep the checkout clean
rm -rf "$src/djr_a6_autotune.egg-info"
"$venv/bin/python3" - <<'PY'
from djr_a6_autotune.bus import rt
bus = rt.RtBus()
print("  core %s, EtherCAT transport: %s" % (bus.version(), "yes" if bus.has_ethercat() else "no (simulator only)"))
PY

mkdir -p "$bindir"
ln -sfn "$venv/bin/djr_a6_autotune" "$bindir/djr_a6_autotune"
note "command: $bindir/djr_a6_autotune"

mkdir -p "$appdir" "$icondir"
install -m 644 "$here/djr_a6_autotune.svg" "$icondir/djr_a6_autotune.svg"
# No terminal: the app has its own Quit button, and starting it a second time
# only opens the page of the one already running. What it prints goes to a log.
logdir=${XDG_STATE_HOME:-$HOME/.local/state}/djr_a6_autotune
mkdir -p "$logdir"
cat > "$appdir/djr_a6_autotune.desktop" <<DESKTOP
[Desktop Entry]
Version=1.0
Type=Application
Name=DJR A6 Autotune
GenericName=Servo tuning
Comment=EtherCAT servo tuning for CiA402 drives
Exec=sh -c 'exec "$venv/bin/djr_a6_autotune" >> "$logdir/app.log" 2>&1'
Icon=$icondir/djr_a6_autotune.svg
Terminal=false
Categories=Development;Engineering;Electronics;
Keywords=servo;ethercat;cia402;tuning;cnc;
DESKTOP
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database "$appdir" >/dev/null 2>&1 || true; fi
note "menu entry: DJR A6 Autotune (log: $logdir/app.log)"

# Desktop shortcut, when there is a Desktop folder. DJR_A6_AUTOTUNE_DESKTOP_ICON=0 skips it.
deskdir=""
if command -v xdg-user-dir >/dev/null 2>&1; then deskdir=$(xdg-user-dir DESKTOP 2>/dev/null || true); fi
[ -n "$deskdir" ] && [ "$deskdir" != "$HOME" ] || deskdir=$HOME/Desktop
if [ "${DJR_A6_AUTOTUNE_DESKTOP_ICON:-1}" != 0 ] && [ -d "$deskdir" ]; then
  shortcut=$deskdir/djr_a6_autotune.desktop
  install -m 755 "$appdir/djr_a6_autotune.desktop" "$shortcut"
  # Desktops ask "trust this launcher?" unless it is marked: GNOME and XFCE each have their own mark.
  if command -v gio >/dev/null 2>&1; then
    gio set "$shortcut" metadata::trusted true >/dev/null 2>&1 || true
    gio set -t string "$shortcut" metadata::xfce-exe-checksum "$(sha256sum "$shortcut" | awk '{print $1}')" >/dev/null 2>&1 || true
  fi
  note "desktop shortcut: $shortcut"
fi

# ---------------------------------------------------------------- done
say "Installed"
note "Try it now, nothing moves:      djr_a6_autotune serve --sim"
note "Real drives:                    djr_a6_autotune"
case ":$PATH:" in
  *":$bindir:"*) ;;
  *) note "($bindir is not on your PATH yet: open a new terminal, or run $bindir/djr_a6_autotune)" ;;
esac
[ "$sim_only" -eq 1 ] && note "This is a simulator-only build. Re-run without --sim-only for real drives."
[ "$sim_only" -eq 1 ] || print_steps
