#!/usr/bin/env bash
# Does ORT_DISABLE_TELEMETRY=1 stop the attempts? Two long runs per runtime, appended to results/netcheck.csv.
set -u
R=/home/leemour/.cache/wcat-bench2/classifiers
OUT=$R/results/netcheck.csv
SANDBOX="bwrap --unshare-net --dev-bind / / env HF_HOME=$R/hf HF_HUB_OFFLINE=1 ORT_DISABLE_TELEMETRY=1"
run() {
  local name=$1 i=$2; shift 2
  local log=$R/logs/net_${name}_$i.log
  strace -f -s 100 -e trace=connect,sendto,sendmsg -o "$log" $SANDBOX "$@" > /dev/null 2>&1
  local code=$?
  echo "$name,$i,$(grep -c 'htons(53)' "$log"),$(grep -cE 'connect\([0-9]+, \{sa_family=AF_INET6?,' "$log"),$(grep -E 'connect\([0-9]+, \{sa_family=AF_UNIX' "$log" | grep -c ') = 0'),$code" | tee -a "$OUT"
}
for i in 1 2; do run e5_python_ort1.32_long_ORT_DISABLE_TELEMETRY $i $R/.venv/bin/python -I $R/scripts/embed.py e5 alt; done
for i in 1 2; do run e5_wirecat_node_ort1.30_long_ORT_DISABLE_TELEMETRY $i node $R/node-probe/probe.mjs 90; done
