#!/usr/bin/env bash
# Counts public @name lookups in a row until Telegram asks for a wait over 60 s.
# Usage: resolve-count.sh <profile> [discovery.db] [out.csv]
# Env: DISCOVERY_DB, OUT_CSV (used when the arguments are not given).
set -u
PROFILE=${1:?usage: resolve-count.sh <profile> [discovery.db] [out.csv]}
DB=${2:-${DISCOVERY_DB:?pass the discovery.db path as the 2nd argument or DISCOVERY_DB}}
CSV=${3:-${OUT_CSV:-./resolve.csv}}
echo "csv: $CSV"
[ -f "$CSV" ] || echo "n,username,status,detail,time" > "$CSV"
names=$(sqlite3 -readonly "$DB" "select username from chats where username is not null and telegram_id is null order by id")
n=0
for u in $names; do
  grep -q ",$u," "$CSV" && continue
  n=$((n+1))
  out=$(tg "$PROFILE" chats inspect "https://t.me/$u" --json 2>&1)
  if echo "$out" | grep -q '"item"'; then
    st=ok; det=$(echo "$out" | jq -r '.item.kind' 2>/dev/null)
  else
    st=error; det=$(echo "$out" | jq -c '.error|{reason,message:(.message|.[0:160]),retry}' 2>/dev/null | tr ',' ';')
  fi
  echo "$n,$u,$st,$det,$(date -Is)" >> "$CSV"
  [ $((n % 10)) -eq 0 ] && echo "progress: $n done"
  if [ "$st" = error ] && echo "$det" | grep -qiE 'flood|wait|rate'; then
    echo "stopped at $n: $det"; break
  fi
  # 3 s ±25%, the pace discover uses by default
  sleep "$(awk -v r=$RANDOM 'BEGIN{printf "%.2f", 2.25 + (r/32767)*1.5}')"
done
echo "total: $n"
