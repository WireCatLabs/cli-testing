#!/bin/sh
# Every model file over the three sets; network off, no D-Bus. Vectors land in vectors/.
set -eu
here=$(dirname "$0")
dist=$1
llama=$2
gguf=$3
mkdir -p "$here/vectors"
jail() { DBUS_SESSION_BUS_ADDRESS=disabled: bwrap --dev-bind / / --unshare-net "$@" 2>&1 | grep '^{'; }
models=/home/leemour/.local/share/WireCat/models/text
ref=/home/leemour/.cache/gpu-embed/ref
for set in quality:passage queries:query chunks:passage; do
  name=${set%%:*}
  kind=${set#*:}
  jail node "$here/embed-gguf.mjs" "$llama" "$gguf" "$here/sets/$name.json" "$kind" "$here/vectors/$name-q8-vulkan.f32" vulkan
  jail node "$here/embed-onnx.mjs" "$dist" "$models" embeddinggemma onnx/model_q4.onnx onnx/model_q4.onnx_data \
    "$here/sets/$name.json" "$kind" "$here/vectors/$name-q4.f32"
  # The full model on 3,136 chunks takes about an hour on a busy CPU: it is the reference for cosine only.
  [ "$name" = chunks ] && continue
  jail node "$here/embed-onnx.mjs" "$dist" "$ref" embeddinggemma-fp32 onnx/model.onnx onnx/model.onnx_data \
    "$here/sets/$name.json" "$kind" "$here/vectors/$name-fp32.f32"
done
jail node "$here/embed-gguf.mjs" "$llama" "$gguf" "$here/sets/quality.json" passage "$here/vectors/quality-q8-cpu.f32" cpu
