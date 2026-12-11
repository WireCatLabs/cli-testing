#!/usr/bin/env bash
# Size of `wcat search all --compact` before and after a change, on a copy of a store.
# Prints bytes, lines and `# missing: coverage:` lines per query: never the output itself, which holds private text.
#
#   STORE=/abs/copy/wirecat.db BEFORE="wcat" AFTER="node /abs/cli-memo/dist/bin/wcat-wirecat.js" ./measure.sh
#
# STORE must be a copy (sqlite3 <db> ".backup <copy>"): the run opens it read-only, but a branch build never opens the
# owner's real file.
set -euo pipefail

: "${STORE:?STORE=/abs/path/to/a/copy.db}"
: "${BEFORE:?BEFORE=<command that runs the old wcat>}"
: "${AFTER:?AFTER=<command that runs the new wcat>}"

QUERIES=(
  "meeting date>=2025-12-10"
  "invoice date>=2025-12-10"
  "price"
  "zzqxvplomb date>=2025-12-10"
)

measure() {
  local label=$1 run=$2 query=$3 out
  out=$(MESSAGING_STORE="$STORE" $run search all "$query" --compact 2>/dev/null || true)
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$query" \
    "$(printf '%s\n' "$out" | wc -c)" \
    "$(printf '%s\n' "$out" | wc -l)" \
    "$(printf '%s\n' "$out" | grep -c '^# missing: coverage:' || true)" \
    "$(printf '%s\n' "$out" | grep -c '^# more: change the words' || true)"
}

printf 'build\tquery\tbytes\tlines\tcoverage_lines\tmore_change_words\n'
for query in "${QUERIES[@]}"; do
  measure before "$BEFORE" "$query"
  measure after "$AFTER" "$query"
done
