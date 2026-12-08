#!/bin/sh
# One pass over the variants on both sets, network off, no D-Bus.
set -eu
here=$(dirname "$0")
dist=$1
out=$2
shift 2
for set in long short; do
  for variant in "$@"; do
    # shellcheck disable=SC2086
    DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
      node "$here/embed-speed.mjs" "$dist" "$here/sets/$set.json" "$out" $variant
  done
done
