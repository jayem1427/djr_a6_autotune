#!/usr/bin/env bash
# Build the Debian package of DJR A6 Autotune.
#
#   packaging/build-deb.sh [OUTPUT_DIR]      default OUTPUT_DIR: dist/
#
# Needs: cmake >= 3.28, a C compiler, git (SOEM is downloaded), dpkg-deb,
# python3. The result installs with:  sudo apt install ./djr-a6-autotune_*.deb
# and needs none of those on the target PC.
#
# DJR_A6_AUTOTUNE_DEB_PYTHON=/usr/bin/python3.12 fixes another interpreter into
# the launcher (default /usr/bin/python3, the distribution's own).
#
# The core is linked against this machine's C library, so build on the oldest
# system you want to support (CI builds on Ubuntu 24.04; that also runs on
# Debian 13).
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
src=$(cd "$here/.." && pwd)
out=${1:-$src/dist}
pkg=djr-a6-autotune
group=djr-a6-autotune
libdir=/usr/lib/djr_a6_autotune
python=${DJR_A6_AUTOTUNE_DEB_PYTHON:-/usr/bin/python3}

die() { printf 'build-deb.sh: %s\n' "$*" >&2; exit 1; }
for tool in cmake cc dpkg-deb python3; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool is needed"
done

pyver=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$src/djr_a6_autotune/__init__.py")
[ -n "$pyver" ] || die "no __version__ in djr_a6_autotune/__init__.py"
# 0.2.0.dev0 -> 0.2.0~dev0, 0.2.0rc1 -> 0.2.0~rc1: sorts before 0.2.0 for dpkg
debver=$(printf '%s' "$pyver" | sed -E 's/\.?(dev|a|b|rc)([0-9]*)$/~\1\2/')
arch=$(dpkg --print-architecture)

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root=$work/root
build=$work/build

echo "== core (with SOEM)"
cmake -S "$src/core" -B "$build" -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DDJR_A6_AUTOTUNE_WITH_SOEM=ON -DDJR_A6_AUTOTUNE_COPY_LIB=OFF >"$work/cmake.log" 2>&1 ||
  { tail -n 30 "$work/cmake.log" >&2; die "cmake failed"; }
cmake --build "$build" -j "$(nproc 2>/dev/null || echo 2)" >>"$work/cmake.log" 2>&1 ||
  { tail -n 30 "$work/cmake.log" >&2; die "the core did not build"; }
(cd "$build" && ctest --output-on-failure) >>"$work/cmake.log" 2>&1 ||
  { tail -n 30 "$work/cmake.log" >&2; die "the core's self-test failed"; }
corelib=$(find "$build" -maxdepth 2 -name 'libdjr_a6_autotune_rt.so' | head -n1)
[ -n "$corelib" ] || die "libdjr_a6_autotune_rt.so was not built"

echo "== files"
install -d "$root$libdir" "$root/usr/bin" "$root/usr/sbin" "$root/usr/share/djr_a6_autotune" \
  "$root/usr/share/applications" "$root/usr/share/icons/hicolor/scalable/apps" \
  "$root/usr/share/doc/$pkg" "$root/DEBIAN"
[ -f "$src/djr_a6_autotune/server/static/index.html" ] || die "the UI is not built (web/: npm ci && npm run build)"
# the Python package, without caches or a core left over from a source build
(cd "$src" && find djr_a6_autotune -type f \
    ! -path '*/__pycache__/*' ! -name '*.pyc' ! -name '*.so' ! -name '*.dll' ! -name '*.dylib' \
    ! -name '.gitignore' -print0) |
  (cd "$src" && xargs -0 -I{} install -D -m 644 {} "$root$libdir/{}")
install -D -m 644 "$corelib" "$root$libdir/djr_a6_autotune/lib/libdjr_a6_autotune_rt.so"
strip --strip-unneeded "$root$libdir/djr_a6_autotune/lib/libdjr_a6_autotune_rt.so" 2>/dev/null || true
install -m 644 "$here/deb/launch.py" "$root$libdir/launch.py"
cc -O2 -Wall -Wextra -Werror -D_FORTIFY_SOURCE=2 -fstack-protector-strong -fPIE -pie -Wl,-z,relro,-z,now \
  -DDJR_GROUP="\"$group\"" -DDJR_PYTHON="\"$python\"" -o "$root$libdir/djr_a6_autotune-launch" "$here/deb/launch.c"
strip "$root$libdir/djr_a6_autotune-launch" 2>/dev/null || true
chmod 755 "$root$libdir/djr_a6_autotune-launch"
ln -s "../lib/djr_a6_autotune/djr_a6_autotune-launch" "$root/usr/bin/djr_a6_autotune"
install -m 755 "$here/djr_a6_autotune-bus" "$root/usr/sbin/djr_a6_autotune-bus"
sed -e "s|%realtime|%$group|" -e "s|\"realtime\" group|\"$group\" group|" -e "s|/usr/local/sbin/|/usr/sbin/|g" -e '/^# Install with:/,/^#   sudo install -m 440/d' \
  "$here/djr_a6_autotune-bus.sudoers" >"$root/usr/share/djr_a6_autotune/djr_a6_autotune-bus.sudoers"
chmod 644 "$root/usr/share/djr_a6_autotune/djr_a6_autotune-bus.sudoers"
install -m 644 "$here/djr_a6_autotune.svg" "$root/usr/share/icons/hicolor/scalable/apps/djr_a6_autotune.svg"
install -m 644 "$here/deb/djr_a6_autotune.desktop" "$root/usr/share/applications/djr_a6_autotune.desktop"
install -m 644 "$here/deb/copyright" "$root/usr/share/doc/$pkg/copyright"

# The C library the binaries need: the highest GLIBC_x.y symbol version they use.
glibc=$(for f in "$root$libdir/djr_a6_autotune-launch" "$root$libdir/djr_a6_autotune/lib/libdjr_a6_autotune_rt.so"; do
          objdump -T "$f" 2>/dev/null | grep -o 'GLIBC_[0-9.]*' || true
        done | sed 's/GLIBC_//' | sort -V | tail -n1)
[ -n "$glibc" ] || glibc=2.34

size=$(du -sk "$root" | cut -f1)
cat >"$root/DEBIAN/control" <<CONTROL
Package: $pkg
Version: $debver
Architecture: $arch
Maintainer: DJR A6 Autotune maintainers <noreply@github.com>
Installed-Size: $size
Depends: libc6 (>= $glibc), python3 (>= 3.10), python3-numpy (>= 1:1.24), python3-aiohttp (>= 3.9), libcap2-bin, adduser, sudo
Recommends: python3-webview
Section: electronics
Priority: optional
Homepage: https://github.com/jayem1427/djr_a6_autotune
Description: EtherCAT servo tuning for CiA402 drives (StepperOnline A6-EC)
 Standalone tuning app: its own EtherCAT master with a real-time core, a
 simulator, and a local web UI. Cannot share the network port with LinuxCNC's
 EtherCAT master; it can take the port and give it back.
CONTROL
for script in postinst prerm postrm; do
  sed -e "s|@GROUP@|$group|g" -e "s|@LIBDIR@|$libdir|g" -e "s|@PYTHON@|$python|g" "$here/deb/$script" >"$root/DEBIAN/$script"
  chmod 755 "$root/DEBIAN/$script"
done
(cd "$root" && find usr -type f -print0 | xargs -0 md5sum) >"$root/DEBIAN/md5sums"
chmod 644 "$root/DEBIAN/md5sums"

mkdir -p "$out"
deb=$out/${pkg}_${debver}_${arch}.deb
dpkg-deb --root-owner-group --build "$root" "$deb" >/dev/null
echo "== built $deb"
dpkg-deb --info "$deb" | sed -n '1,20p'
