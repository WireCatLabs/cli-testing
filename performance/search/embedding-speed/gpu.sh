#!/bin/sh
# llama.cpp (qmd's node-llama-cpp and GGUF) on the Radeon's Vulkan and on 6 CPU threads; network off, no D-Bus.
set -eu
here=$(dirname "$0")
library=$1
model=$2
out=$3
run() {
  DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net \
    node "$here/gpu-llama.mjs" "$library" "$model" "$here/sets/$1.json" "$out" $2 2>&1 | grep '^{'
}
for set in short long; do
  run "$set" "gpu=vulkan label=vulkan"
  run "$set" "gpu=vulkan parallel=4 label=vulkan4"
  run "$set" "gpu=cpu threads=6 label=llamacpu"
done
