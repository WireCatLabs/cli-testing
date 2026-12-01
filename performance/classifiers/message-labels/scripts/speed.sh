#!/usr/bin/env bash
# Speed without strace: 3 runs per encoder over the synthetic set, no network (bwrap only), 4 threads.
set -u
R=/home/leemour/.cache/wcat-bench2/classifiers
for m in e5 gemma potion blink; do
  for i in 1 2 3; do
    bwrap --unshare-net --dev-bind / / env HF_HOME=$R/hf HF_HUB_OFFLINE=1 \
      $R/.venv/bin/python -I $R/scripts/embed.py "$m" synthetic > /dev/null 2>&1
    cp "$R/results/speed_$m.json" "$R/results/speed_${m}_run$i.json"
    cat "$R/results/speed_${m}_run$i.json"; echo
  done
done
