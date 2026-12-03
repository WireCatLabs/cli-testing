#!/bin/sh
# rank.sh <size> <query> [limit] [extra args]: prints the rank of each dev key record of u01/u03 in `search all --json`.
SIZE=$1
Q=$2
LIMIT=${3:-50}
shift 3 2>/dev/null
cd /var/tmp/wcat-gap2/h
MEMO=${MEMO:-/home/leemour/Projects/AI/cli-memo-wt-mem0-gap} WHOME=/var/tmp/wcat-gap2/stores/$SIZE/store/home \
  ./ww search all "$Q" --json --limit "$LIMIT" "$@" | python3 -c '
import json, sys
items = json.load(sys.stdin)["items"]
refs = [i["ref"] for i in items]
want = {"cancel": "msg:telegram/1001/52883/37905640", "invoice": "msg:email/igor.aleksandrovich.ryabov%40kladovka.example/9103750444508011/3616703261295980", "zoya": "msg:telegram/1001/24010/149247581"}
print({k: (refs.index(v) + 1 if v in refs else None) for k, v in want.items()}, len(refs))
for n, i in enumerate(items[:int(sys.argv[1])]):
    print(n + 1, i.get("found_by"), i["ref"][-30:], i.get("title", "")[:40], "|", (i.get("excerpt") or "")[:70].replace("\n", " "))
' "${SHOW:-0}"
