#!/bin/sh
# Every text model of cli-core's catalogue, one after the other, on this machine's CPU.
#   sh run.sh <cli-core dist> <memory-r3-data-v2 dir> <work dir> [model id...]
# The models must be downloaded first (`wcat-wirecat models download <id>`); embeddinggemma-gpu installs its engine on
# first use.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
dist=$1
data=$2
work=$3
shift 3
models=${*:-e5-small embeddinggemma embeddinggemma-gpu e5-large}
dir=$(node -e 'import(process.argv[1]).then((m) => console.log(m.textModelsDirectory()))' "$dist/embeddings/embed.js")
[ -f "$work/sets/chunks.json" ] || node "$here/../embedding-speed/quality/prepare.mjs" "$data" "$work/sets"
for id in $models; do
  free -m | sed -n 2p
  DBUS_SESSION_BUS_ADDRESS=disabled: node "$here/bench.mjs" "$dist" "$dir" "$id" "$work/sets" "$work/out" \
    2>>"$work/bench.log" | tee -a "$work/results.jsonl"
done
node "$here/score.mjs" "$work/sets" "$work/out" $models | tee "$work/scores.jsonl"
