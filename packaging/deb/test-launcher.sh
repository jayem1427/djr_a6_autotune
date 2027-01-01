#!/usr/bin/env bash
# Test of the capability launcher (packaging/deb/launch.c + launch.py).
# Needs root: it sets file capabilities and makes two throw-away users.
#
#   sudo packaging/deb/test-launcher.sh
#
# Checks:
#   1. a group member's app process has the four capabilities
#   2. a process the app starts has none (the ambient set is cleared)
#   3. someone outside the group gets none
#   4. only serve/scan/interfaces/bus/tune/check keep them: client commands,
#      mcp, "-- mcp" and anything else run with none
#   5. code injected through the environment, the working folder or the
#      arguments does not run, and unsafe variables do not reach the app
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run as root (sudo)"; exit 2; }
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PATH=$PATH:/usr/sbin:/sbin
python=$(readlink -f "$(command -v python3)")
tag=djrlt$$
group=${tag}g
member=${tag}m
outsider=${tag}o
dir=$(mktemp -d /opt/$tag.XXXXXX 2>/dev/null || mktemp -d)
fail=0

# shellcheck disable=SC2317  # called by the trap
cleanup() {
  userdel -r "$member" >/dev/null 2>&1 || true
  userdel -r "$outsider" >/dev/null 2>&1 || true
  groupdel "$group" >/dev/null 2>&1 || true
  rm -rf "$dir" "/tmp/$tag"
}
trap cleanup EXIT

groupadd "$group"
useradd -m "$member"
useradd -m "$outsider"
usermod -aG "$group" "$member"

# The real launch.py, next to a stand-in for the app that reports what it got.
chmod 755 "$dir"
install -m 644 "$here/launch.py" "$dir/launch.py"
mkdir "$dir/djr_a6_autotune"
: >"$dir/djr_a6_autotune/__init__.py"
cat >"$dir/djr_a6_autotune/cli.py" <<'PY'
import os, subprocess, sys

def caps(text, key):
    for line in text.splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1], 16)
    return -1

def main():
    me = open("/proc/self/status").read()
    child = subprocess.run(["cat", "/proc/self/status"], capture_output=True, text=True).stdout
    leaked = sorted(k for k in os.environ if k.startswith(("PYTHON", "LD_", "GTK_", "QT_")) or k == "DJR_A6_AUTOTUNE_RT_LIB")
    print("eff=%x amb=%x child_eff=%x child_amb=%x isolated=%d cwd_in_path=%d leaked=%s state=%s args=%s" % (
        caps(me, "CapEff"), caps(me, "CapAmb"), caps(child, "CapEff"), caps(child, "CapAmb"),
        sys.flags.isolated, int("" in sys.path or os.getcwd() in sys.path), ",".join(leaked) or "-",
        os.environ.get("DJR_A6_AUTOTUNE_LAUNCHER"), " ".join(sys.argv[1:]) or "-"))
    return 0
PY
cc -O2 -Wall -Wextra -Werror -DDJR_GROUP="\"$group\"" -DDJR_PYTHON="\"$python\"" -DDJR_SCRIPT="\"$dir/launch.py\"" \
  -o "$dir/launch" "$here/launch.c"
chmod 755 "$dir/launch"
if ! setcap cap_net_raw,cap_net_admin,cap_sys_nice,cap_ipc_lock+p "$dir/launch"; then
  echo "SKIP: this filesystem does not take file capabilities"; exit 0
fi

# net_admin 12, net_raw 13, ipc_lock 14, sys_nice 23
want=$(printf '%x' $(( (1<<12) | (1<<13) | (1<<14) | (1<<23) )))
as() { local user=$1; shift; su -s /bin/sh "$user" -c "$*"; }
check() { # check NAME OUTPUT PATTERN...
  local name=$1 out=$2; shift 2
  for pat in "$@"; do
    if ! grep -q -- "$pat" <<<"$out"; then echo "FAIL $name: expected '$pat' in: $out"; fail=1; return; fi
  done
  echo "ok   $name"
}

out=$(as "$member" "$dir/launch")
check "member gets the four capabilities" "$out" "eff=$want " "state=ok"
check "ambient set is cleared in the app" "$out" " amb=0 "
check "a child process gets nothing" "$out" "child_eff=0 " "child_amb=0 "
check "python runs isolated" "$out" "isolated=1" "cwd_in_path=0"

out=$(as "$outsider" "$dir/launch")
check "outsider gets no capability" "$out" "eff=0 " "state=not-member" "child_eff=0 "

# which commands keep the capabilities: an allow-list, so "-- mcp" (argparse
# reads it as the mcp command) and other spellings drop them too
for cmd in serve scan interfaces bus tune check; do
  out=$(as "$member" "$dir/launch $cmd")
  check "$cmd keeps the four capabilities" "$out" "eff=$want "
done
for cmd in mcp "-- mcp" "-- status" status stop propose watch import-linuxcnc --help "--version" "mc" "MCP"; do
  out=$(as "$member" "$dir/launch $cmd")
  check "'$cmd' runs with no capability" "$out" "eff=0 " "child_eff=0 "
done

# injection: a hostile folder as cwd and in every variable Python or the loader reads
mkdir -p "/tmp/$tag"
for name in json sitecustomize usercustomize start subprocess; do
  echo "open('/tmp/$tag/PWNED_$name', 'w').write('x')" >"/tmp/$tag/$name.py"
done
chmod -R 777 "/tmp/$tag"
out=$(as "$member" "cd /tmp/$tag && PYTHONPATH=/tmp/$tag PYTHONSTARTUP=/tmp/$tag/start.py PYTHONHOME=/tmp/$tag \
  PYTHONINSPECT=1 LD_PRELOAD=/tmp/$tag/x.so LD_LIBRARY_PATH=/tmp/$tag GTK_MODULES=evil QT_PLUGIN_PATH=/tmp/$tag \
  DJR_A6_AUTOTUNE_RT_LIB=/tmp/$tag/x.so $dir/launch -c 'import os' -m json </dev/null")
check "unsafe variables do not reach the app" "$out" "leaked=- " "eff=0 "
check "arguments stay arguments" "$out" "args=-c import os -m json"
if [ -n "$(find "/tmp/$tag" -name 'PWNED*' -print -quit)" ]; then echo "FAIL injected code ran: $(ls "/tmp/$tag")"; fail=1; else echo "ok   no injected code ran"; fi

# a script that is not root-owned is refused
chown "$member" "$dir/launch.py"
if as "$member" "$dir/launch" >/dev/null 2>&1; then echo "FAIL launcher ran a script not owned by root"; fail=1
else echo "ok   a script not owned by root is refused"; fi

[ "$fail" -eq 0 ] && echo "launcher: all checks passed"
exit "$fail"
