#!/bin/bash
# Replays every checkout of queries.json against a cli-core build, offline, with no profile and no keyring.
# CHECKOUTS: the folder holding the CLI checkouts; CORE: the built cli-core checkout. Optional $1: extra keywords.
here=$(cd "$(dirname "$0")" && pwd)
out=$here/results${1:+-with-keywords}
home=$(mktemp -d)
mkdir -p "$out"
for d in $(node -e 'console.log(Object.keys(require(process.argv[1])).join(" "))' "$here/queries.json"); do
  HOME=$home XDG_CONFIG_HOME=$home/.config XDG_STATE_HOME=$home/.state \
    XDG_DATA_HOME=$home/.data XDG_CACHE_HOME=$home/.cache DBUS_SESSION_BUS_ADDRESS=disabled: \
    node "$here/measure-after.mjs" "$CHECKOUTS/$d" "$CORE" "$here/queries.json" "$out/$d.json" ${1:+"$here/$1"} \
    | grep '^|' || echo "| $d | failed to load |"
done
node "$here/quality-table.mjs" "$here/results" "$here/results-with-keywords" > "$here/tables.md"
