#!/bin/sh
# Build libdjr_a6_autotune_rt and copy it into the Python package.
#
#   core/build.sh            release build + C tests
#   core/build.sh --asan     AddressSanitizer build in build-asan/ (not copied)
#   core/build.sh --sim-only no SOEM, no network needed, no GPL code linked
set -eu
here=$(cd "$(dirname "$0")" && pwd)
build="$here/build"
args=""
for a in "$@"; do
  case "$a" in
    --asan) build="$here/build-asan"; args="$args -DDJR_A6_AUTOTUNE_SANITIZE=ON -DDJR_A6_AUTOTUNE_COPY_LIB=OFF -DCMAKE_BUILD_TYPE=Debug" ;;
    --sim-only) args="$args -DDJR_A6_AUTOTUNE_WITH_SOEM=OFF" ;;
    *) echo "unknown option $a" >&2; exit 2 ;;
  esac
done
# shellcheck disable=SC2086
cmake -S "$here" -B "$build" $args
cmake --build "$build" -j
ctest --test-dir "$build" --output-on-failure
