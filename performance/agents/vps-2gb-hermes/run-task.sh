#!/usr/bin/env bash
# As used, reconstructed from the run: the original lived on the test server, which is deleted.
#
# One Hermes task with a memory sample every second.
#   run-task.sh <name> <provider> <model> <prompt>
# Writes <name>.log (Hermes output) and <name>.mem, one line per second:
#   <epoch> used=<MB> avail=<MB> <proc>:<MB> <proc>:<MB> <proc>:<MB> <proc>:<MB>
# and prints the time, the peak of "used" and the lowest "available".
set -euo pipefail

name=$1 provider=$2 model=$3 prompt=$4
out=${OUT:-$PWD/runs}
mkdir -p "$out"
mem=$out/$name.mem

# A node process shows as "node" in comm; the script it runs (tg, max, wcat, hermes) says what it is.
top4() {
  ps -eo rss=,args= --sort=-rss | head -n 4 | awk '{
    cmd = $2; sub(".*/", "", cmd)
    if (cmd ~ /^(node|python[0-9.]*)$/) {
      for (i = 3; i <= NF && $i ~ /^-/; i++) {}
      if (i <= NF) { cmd = $i; sub(".*/", "", cmd); sub(/\.(m?js|py)$/, "", cmd) }
    }
    if ($0 ~ / serve( |$)/) cmd = cmd "-serve"
    printf " %s:%d", cmd, $1 / 1024
  }'
}

sample() {
  while :; do
    read -r used avail < <(free -m | awk '/^Mem:/ { print $3, $7 }')
    echo "$(date +%s) used=$used avail=$avail$(top4)" >>"$mem"
    sleep 1
  done
}

: >"$mem"
sample &
sampler=$!
trap 'kill "$sampler" 2>/dev/null || true' EXIT

start=$(date +%s)
hermes -z "$prompt" --provider "$provider" -m "$model" --yolo >"$out/$name.log" 2>&1 || echo "hermes exit $?" >>"$out/$name.log"
end=$(date +%s)

kill "$sampler" 2>/dev/null || true
wait "$sampler" 2>/dev/null || true

awk -v name="$name" -v secs=$((end - start)) '{
  split($2, u, "="); split($3, a, "=")
  if (u[2] + 0 > peak) { peak = u[2] + 0; at = $0 }
  if (min == "" || a[2] + 0 < min) min = a[2] + 0
} END {
  printf "%s: %d s, peak used %d MB, min available %d MB\n  at peak:%s\n", name, secs, peak, min, substr(at, index(at, "avail="))
}' "$mem"
