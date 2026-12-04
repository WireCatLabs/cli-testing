#!/bin/sh
# Replays the 31-question and the dev-set queries at 1x and 10x into runs/<TAG>-*.jsonl, each on a fresh store copy.
# TAG names the run; WCAT_EXP_NAME (empty, v1, v2) picks the variant of the one build.
set -e
cd /var/tmp/wcat-name/h
mkdir -p runs
export MEMO=/home/leemour/Projects/AI/cli-memo-wt-name-query JOBS=${JOBS:-4} WCAT_EXP_NAME=${WCAT_EXP_NAME:-}
for SIZE in 1x 10x; do
  COPY=/var/tmp/wcat-name/stores/$TAG-$SIZE
  [ -e "$COPY" ] || cp -a /home/leemour/.cache/wcat-bench2/stores/$SIZE/wcat-3.10.17 "$COPY"
  export SIZE WHOME=$COPY/store/home
  QUERIES=q$SIZE.json KEYS= python3 replay.py runs/$TAG-$SIZE.jsonl
  QUERIES=u$SIZE.json KEYS=/home/leemour/.cache/wcat-bench2/data/unseen/$SIZE/keys.json python3 replay.py runs/$TAG-u$SIZE.jsonl
done
