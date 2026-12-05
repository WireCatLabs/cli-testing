#!/bin/sh
# Runs gthb with every folder moved into $UX_WORK/perf and no keyring, for the startup timings.
P=${UX_WORK:-$PWD}/perf
export HOME=$P/home GTHB_CONFIG_DIR=$P/cfg GTHB_STATE_DIR=$P/state GTHB_DATA_DIR=$P/data GTHB_CACHE_DIR=$P/cache
export MESSAGING_STORE=$P/data/wirecat.db
export XDG_CONFIG_HOME=$P/home/.config XDG_DATA_HOME=$P/home/.local/share XDG_STATE_HOME=$P/home/.local/state
export XDG_CACHE_HOME=$P/home/.cache DBUS_SESSION_BUS_ADDRESS=disabled: GTHB_NO_UPDATE_CHECK=1 NO_COLOR=1
exec node "${GTHB_JS:?path to github-cli dist/bin/gthb.js}" "$@"
