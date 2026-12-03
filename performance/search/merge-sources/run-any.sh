#!/bin/sh
# Replays, with the any-word retry on, only the queries whose words lanes found nothing; dumps go to dump-any.
set -e
cd /var/tmp/wcat-merge/h
mkdir -p runs
export MEMO=/home/leemour/Projects/AI/cli-memo-wt-merge-bench JOBS=${JOBS:-6} WCAT_EXP_ANY=1 WCAT_EXP_DUMP=/home/agent/dump-any
for SIZE in 1x 10x; do
  export SIZE WHOME=/var/tmp/wcat-merge/stores/$SIZE/store/home
  python3 subset_nowords.py $SIZE q$SIZE.json qn$SIZE.json
  python3 subset_nowords.py $SIZE u$SIZE.json un$SIZE.json
  QUERIES=qn$SIZE.json KEYS= python3 replay.py runs/any-$SIZE.jsonl
  QUERIES=un$SIZE.json KEYS=/home/leemour/.cache/wcat-bench2/data/unseen/$SIZE/keys.json python3 replay.py runs/any-u$SIZE.jsonl
done
