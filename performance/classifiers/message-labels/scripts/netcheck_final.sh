#!/usr/bin/env bash
# gemma with ORT_DISABLE_TELEMETRY=1 (3 runs), and 90 s runs of the libraries that were silent on short runs.
set -u
R=/home/leemour/.cache/wcat-bench2/classifiers
OUT=$R/results/netcheck.csv
run() {
  local name=$1 i=$2 envs=$3; shift 3
  local log=$R/logs/net_${name}_$i.log
  strace -f -s 100 -e trace=connect,sendto,sendmsg -o "$log" bwrap --unshare-net --dev-bind / / env HF_HOME=$R/hf HF_HUB_OFFLINE=1 $envs "$@" > /dev/null 2>&1
  local code=$?
  echo "$name,$i,$(grep -c 'htons(53)' "$log"),$(grep -cE 'connect\([0-9]+, \{sa_family=AF_INET6?,' "$log"),$(grep -E 'connect\([0-9]+, \{sa_family=AF_UNIX' "$log" | grep -c ') = 0'),$code" | tee -a "$OUT"
}
for i in 1 2 3; do run gemma_python_ort1.32_ORT_DISABLE_TELEMETRY $i ORT_DISABLE_TELEMETRY=1 $R/.venv/bin/python -I $R/scripts/embed.py gemma synthetic; done
for m in potion blink; do run ${m}_model2vec_long 1 X=1 $R/.venv/bin/python -I $R/scripts/long_light.py $m; done
run tfidf_fasttext_long 1 X=1 $R/.venv/bin/python -I $R/scripts/long_light.py tfidf_fasttext
echo FINALDONE
