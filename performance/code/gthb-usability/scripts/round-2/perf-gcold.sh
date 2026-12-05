#!/bin/sh
# A fresh Node compile cache per run, so each run starts cold.
P=${UX_WORK:-$PWD}/perf
NODE_COMPILE_CACHE=$P/ncc/cold-$(date +%s%N) exec "$(dirname "$0")/perf-g.sh" "$@"
