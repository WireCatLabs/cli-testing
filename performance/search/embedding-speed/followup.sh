#!/bin/sh
# e5-small main against branch, then one branch run under strace for network calls; network off, no D-Bus.
set -eu
here=$(dirname "$0")
main=$1
branch=$2
mkdir -p "$here/e5" "$here/strace"
for set in short long; do
  for pair in "$main base" "$branch branch"; do
    # shellcheck disable=SC2086
    set -- $pair
    DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
      node "$here/e2e.mjs" "$1" "$here/sets/$set.json" "$here/e5" "$2" 128 e5-small
  done
done
DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
  strace -f -qq -e trace=connect,sendto,sendmsg,socket,openat -o "$here/strace/trace.txt" \
  node "$here/e2e.mjs" "$branch" "$here/sets/short.json" "$here/strace" branch 128
