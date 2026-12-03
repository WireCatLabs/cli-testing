#!/bin/sh
# Replays the 31-question and the unseen queries at 1x and 10x into runs/<tag>-*.jsonl. TAG names the run.
set -e
cd /var/tmp/wcat-merge/h
mkdir -p runs
export MEMO=/home/leemour/Projects/AI/cli-memo-wt-merge-bench JOBS=${JOBS:-6}
for SIZE in 1x 10x; do
  export SIZE WHOME=/var/tmp/wcat-merge/stores/$SIZE/store/home
  QUERIES=q$SIZE.json KEYS= python3 replay.py runs/$TAG-$SIZE.jsonl
  QUERIES=u$SIZE.json KEYS=/home/leemour/.cache/wcat-bench2/data/unseen/$SIZE/keys.json python3 replay.py runs/$TAG-u$SIZE.jsonl
done
