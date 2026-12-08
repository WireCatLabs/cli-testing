#!/bin/sh
# After the `batches` flag: e5-small on the branch against main's earlier run, and embed-speed.mjs under strace.
set -eu
here=$(dirname "$0")
branch=$1
for set in short long; do
  DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
    node "$here/e2e.mjs" "$branch" "$here/sets/$set.json" "$here/e5" flagged 128 e5-small
done
mkdir -p "$here/strace2"
DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
  strace -f -qq -e trace=connect,sendto,sendmsg,socket,openat -o "$here/strace2/trace.txt" \
  node "$here/embed-speed.mjs" "$branch" "$here/sets/short.json" "$here/strace2" threads=8 batch=32 pool=256 bucket=exact
