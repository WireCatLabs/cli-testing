#!/bin/sh
# usage: measure.sh <label> [out dir]   (run in a cli-docs checkout after `pnpm install` and `pnpm sync`)
# Runs `next build` like CI (4 cores, CI=1) and samples the RSS of the build's own process tree every 2 s. Writes
# <label>.build.log, <label>.samples (seconds, tree RSS in KB, largest process) and <label>.summary.
label=$1
dir=${2:-.}
out=$dir/$label
: > "$out.samples"
start=$(date +%s)
CI=1 NEXT_TELEMETRY_DISABLED=1 taskset -c 0-3 pnpm exec next build > "$out.build.log" 2>&1 &
pid=$!
tree() { echo "$1"; for c in $(pgrep -P "$1"); do tree "$c"; done; }
maxrss=0
maxtop=0
while kill -0 "$pid" 2>/dev/null; do
  pids=$(tree "$pid" | tr '\n' ',' | sed 's/,$//')
  rss=$(ps -o rss= -p "$pids" 2>/dev/null | awk '{s+=$1} END {print s+0}')
  top=$(ps -o rss=,comm= -p "$pids" 2>/dev/null | sort -rn | head -1)
  topkb=$(echo "$top" | awk '{print $1+0}')
  [ "$rss" -gt "$maxrss" ] && maxrss=$rss
  [ "${topkb:-0}" -gt "$maxtop" ] && maxtop=$topkb && toptxt=$top
  echo "$(( $(date +%s) - start )) $rss $top" >> "$out.samples"
  sleep 2
done
wait "$pid"
code=$?
{
  echo "label=$label exit=$code seconds=$(( $(date +%s) - start ))"
  echo "peak_build_tree_rss_gb=$(awk "BEGIN {printf \"%.1f\", $maxrss/1048576}")"
  echo "peak_single_process_gb=$(awk "BEGIN {printf \"%.1f\", $maxtop/1048576}") ($toptxt)"
  grep -E "Compiled|Generating static pages.*in|filesystem cache|cache" "$out.build.log"
} | tee "$out.summary"
