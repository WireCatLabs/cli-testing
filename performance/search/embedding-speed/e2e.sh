#!/bin/sh
# main and branch interleaved, twice, on both sets; network off, no D-Bus. Labels: base = main, the rest compared to it.
set -eu
here=$(dirname "$0")
main=$1
branch=$2
out=$3
run() {
  DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net node "$here/e2e.mjs" "$1" "$here/sets/$2.json" "$out" "$3"
}
for set in short long; do
  run "$main" "$set" base
  run "$branch" "$set" branch
  run "$main" "$set" mainB
  run "$branch" "$set" branchB
done
