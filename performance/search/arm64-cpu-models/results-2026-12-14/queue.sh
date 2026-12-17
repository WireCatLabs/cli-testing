#!/bin/sh
# Board-side queue: one bench at a time, each only with >= 2 GB available, stopped by PID under 1 GB.
# Each line of the queue file: <name> <taskset cpus or -> <bench args after the sets/out dirs...>
set -u
cd /home/radxa/bench/arm64-models
D=/home/radxa/.local/share/mise/installs/node/24.24.0/lib/node_modules/@wirecat/wirecat/node_modules/@wirecat/cli-core/dist
M=/home/radxa/.local/share/WireCat/models/text
avail() { awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo; }
while read -r name cpus id out threads limit; do
  [ -z "$name" ] && continue
  free -g | tee -a work/logs/queue.log
  if [ "$(avail)" -lt 2048 ]; then echo "$(date +%T) SKIP $name: under 2 GB available" | tee -a work/logs/queue.log; continue; fi
  echo "$(date +%T) START $name" | tee -a work/logs/queue.log
  pin=""; [ "$cpus" != "-" ] && pin="taskset -c $cpus"
  DBUS_SESSION_BUS_ADDRESS=disabled: $pin node scripts/arm64-cpu-models/bench.mjs "$D" "$M" "$id" work/sets "$out" "$threads" $limit \
    > "work/logs/$name.out" 2> "work/logs/$name.log" < /dev/null &
  pid=$!
  echo "$pid" > work/logs/current.pid
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$(avail)" -lt 1024 ]; then kill "$pid"; echo "$(date +%T) KILLED $name: under 1 GB available" | tee -a work/logs/queue.log; fi
    sleep 5
  done
  wait "$pid"; echo "$(date +%T) END $name exit $?" | tee -a work/logs/queue.log
done < "$1"
echo "$(date +%T) QUEUE DONE" | tee -a work/logs/queue.log
