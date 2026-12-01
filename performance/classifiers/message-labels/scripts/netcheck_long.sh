#!/usr/bin/env bash
# Three long runs (4,000 alt-gnome messages, about a minute each) for the onnxruntime contestants, appended to
# results/netcheck.csv. The attempts seen first came from runs of 45 s and more; the 5 short runs may miss a timer.
set -u
R=/home/leemour/.cache/wcat-bench2/classifiers
OUT=$R/results/netcheck.csv
SANDBOX="bwrap --unshare-net --dev-bind / / env HF_HOME=$R/hf HF_HUB_OFFLINE=1"
for i in 1 2 3; do
  log=$R/logs/net_e5_long_$i.log
  strace -f -s 100 -e trace=connect,sendto,sendmsg -o "$log" $SANDBOX $R/.venv/bin/python -I $R/scripts/embed.py e5 alt > /dev/null 2>&1
  code=$?
  echo "e5_python_ort1.32_long,$i,$(grep -c 'htons(53)' "$log"),$(grep -cE 'connect\([0-9]+, \{sa_family=AF_INET6?,' "$log"),$(grep -E 'connect\([0-9]+, \{sa_family=AF_UNIX' "$log" | grep -c ') = 0'),$code" | tee -a "$OUT"
done
for i in 1 2 3; do
  log=$R/logs/net_node_long_$i.log
  strace -f -s 100 -e trace=connect,sendto,sendmsg -o "$log" $SANDBOX node $R/node-probe/probe.mjs 90 > /dev/null 2>&1
  code=$?
  echo "e5_wirecat_node_ort1.30_long,$i,$(grep -c 'htons(53)' "$log"),$(grep -cE 'connect\([0-9]+, \{sa_family=AF_INET6?,' "$log"),$(grep -E 'connect\([0-9]+, \{sa_family=AF_UNIX' "$log" | grep -c ') = 0'),$code" | tee -a "$OUT"
done
