#!/usr/bin/env bash
# Repeat each contestant's inference 5 times with no network (bwrap --unshare-net) under strace, synthetic data only.
# Counts DNS (port 53) and other AF_INET/AF_INET6 connect attempts per run.
set -u
R=/home/leemour/.cache/wcat-bench2/classifiers
OUT=$R/results/netcheck.csv
PY="$R/.venv/bin/python -I"
SANDBOX="bwrap --unshare-net --dev-bind / / env HF_HOME=$R/hf HF_HUB_OFFLINE=1"
echo "contestant,run,dns_attempts,inet_connects,unix_connects_ok,exit" > "$OUT"
probe() {
  local name=$1; shift
  for i in 1 2 3 4 5; do
    local log=$R/logs/net_${name}_$i.log
    strace -f -s 100 -e trace=connect,sendto,sendmsg -o "$log" $SANDBOX "$@" > /dev/null 2>&1
    local code=$?
    local dns inet unix
    dns=$(grep -c 'htons(53)' "$log")
    inet=$(grep -cE 'connect\([0-9]+, \{sa_family=AF_INET6?,' "$log")
    unix=$(grep -E 'connect\([0-9]+, \{sa_family=AF_UNIX' "$log" | grep -c ') = 0')
    echo "$name,$i,$dns,$inet,$unix,$code" | tee -a "$OUT"
  done
}
probe e5_python_ort1.32 $PY $R/scripts/embed.py e5 synthetic
probe gemma_python_ort1.32 $PY $R/scripts/embed.py gemma synthetic
probe potion_model2vec $PY $R/scripts/embed.py potion synthetic
probe blink_model2vec $PY $R/scripts/embed.py blink synthetic
probe tfidf_fasttext $PY $R/scripts/train_light.py
probe e5_wirecat_node_ort1.30 node $R/node-probe/probe.mjs
