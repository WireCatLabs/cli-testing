#!/bin/bash
# usage: g.sh <question-tag> <gthb args...>   (BIN=wcat to run wcat with the same env)
UX=${UX_WORK:-$PWD}
W=$UX/gthb-home
Q=$1; shift
mkdir -p "$UX/out"
f="$UX/out/$Q-$(date +%s%N).txt"
if [ "${BIN:-gthb}" = gthb ]; then CMD=(node "${GTHB_JS:?path to github-cli dist/bin/gthb.js}"); else CMD=("$BIN"); fi
s=$(date +%s.%N)
env HOME=$W/home GTHB_CONFIG_DIR=$W/config GTHB_STATE_DIR=$W/state GTHB_CACHE_DIR=$W/cache MESSAGING_STORE=$W/wirecat.db \
  DBUS_SESSION_BUS_ADDRESS=disabled: "${CMD[@]}" "$@" >"$f" 2>"$f.err" </dev/null
e=$?
t=$(echo "$(date +%s.%N) - $s" | bc)
b=$(stat -c %s "$f")
eb=$(stat -c %s "$f.err")
echo "### exit=$e sec=$t bytes=$b errbytes=$eb file=$f"
head -c "${MAX:-5000}" "$f"; echo
[ "$eb" -gt 0 ] && { echo "--- stderr:"; head -c 2500 "$f.err"; echo; }
