#!/bin/bash
# usage: g.sh <tag> <tool> <args...>   tool = gthb | gh
# Logs one row per command to $UX_WORK/cmd.csv: tag,tool,exit,seconds,bytes,errbytes,command
L=${UX_WORK:-$PWD}
W=$L/w
T=$1; shift
TOOL=$1; shift
mkdir -p "$L/out"
f="$L/out/$T-$TOOL-$(date +%s%N).txt"
s=$(date +%s.%N)
if [ "$TOOL" = gthb ]; then
  env HOME=$W/home GTHB_CONFIG_DIR=$W/config GTHB_STATE_DIR=$W/state GTHB_CACHE_DIR=$W/cache GTHB_DATA_DIR=$W/data \
    MESSAGING_STORE=$W/wirecat.db XDG_CONFIG_HOME=$W/home/.config XDG_DATA_HOME=$W/home/.local/share \
    XDG_STATE_HOME=$W/home/.local/state XDG_CACHE_HOME=$W/home/.cache GTHB_NO_UPDATE_CHECK=1 NO_COLOR=1 \
    DBUS_SESSION_BUS_ADDRESS=disabled: node "${GTHB_JS:?path to github-cli dist/bin/gthb.js}" "$@" >"$f" 2>"$f.err" </dev/null
else
  "$TOOL" "$@" >"$f" 2>"$f.err" </dev/null
fi
e=$?
t=$(echo "$(date +%s.%N) - $s" | bc)
b=$(stat -c %s "$f")
eb=$(stat -c %s "$f.err")
echo "$T,$TOOL,$e,$t,$b,$eb,\"$*\"" >> "$L/cmd.csv"
echo "### exit=$e sec=$t bytes=$b errbytes=$eb file=$f"
head -c "${MAX:-4000}" "$f"; echo
[ "$eb" -gt 0 ] && { echo "--- stderr:"; head -c 2000 "$f.err"; echo; }
exit 0
