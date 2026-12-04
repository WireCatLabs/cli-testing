#!/bin/sh
# rank.sh <size> <query> [limit]: the rank of the u01/u03 dev key records in `search all --json` (MEMO, WHOME as set).
SIZE=$1
Q=$2
LIMIT=${3:-50}
cd /var/tmp/wcat-name/h
MEMO=${MEMO:-/home/leemour/Projects/AI/cli-memo-wt-name-query} WHOME=${WHOME:-/var/tmp/wcat-name/stores/smoke$SIZE/store/home} \
  ./ww search all "$Q" --json --limit "$LIMIT" | python3 -c '
import json, sys
items = json.load(sys.stdin)["items"]
refs = [i["ref"] for i in items]
want = {"cancel": "msg:telegram/1001/52883/37905640", "invoice": "msg:email/igor.aleksandrovich.ryabov%40kladovka.example/9103750444508011/3616703261295980", "zoya": "msg:telegram/1001/24010/149247581"}
print({k: (refs.index(v) + 1 if v in refs else None) for k, v in want.items()}, len(refs))
'
