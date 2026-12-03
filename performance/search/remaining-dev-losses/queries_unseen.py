"""The distinct search queries wcat-b and mem0-b agents ran on the 16 unseen dev questions (u01..u08), per size."""
import json
import re
import sys
from pathlib import Path

RUNS = Path("/home/leemour/.cache/wcat-bench2/runs")
VALUED = {"--limit", "--source", "--timezone", "--kind", "--offset", "--page", "--only", "--from", "--to", "--since",
          "--until", "--after", "--before", "--chat", "--account", "--profile", "--max-chars", "--sort", "--fields",
          "--top-k", "--threshold", "--user-id", "-k"}
FAMILIES = ("trials", "repeat-1/trials", "repeat-2/trials")


def words_of(args):
    words, skip = [], False
    for arg in args:
        if skip:
            skip = False
            continue
        if arg.split("=")[0] in VALUED and "=" not in arg:
            skip = True
            continue
        if arg.startswith("-"):
            continue
        words.append(arg)
    return " ".join(words).strip()


size, out = sys.argv[1], Path(sys.argv[2])
seen, rows = set(), []
# The retests' dev runs too: their trial folders come from dev-run-*/results.jsonl only, never from a set-2 run.
retest = sorted({Path(json.loads(line)["trial"]) / "out" / "calls.jsonl"
                 for res in (RUNS / size).glob("retest-*/dev-run-*/results.jsonl")
                 for line in res.read_text().splitlines()})
for family in FAMILIES + ("retest",):
    found = retest if family == "retest" else sorted((RUNS / size / "unseen" / family).glob("*-b/u*/out/calls.jsonl"))
    for calls in found:
        if not calls.exists():
            continue
        row, q = calls.parent.parent.parent.name, calls.parent.parent.name
        if not re.fullmatch(r"u\d\d", q):
            continue
        for line in calls.read_text().splitlines():
            call = json.loads(line)
            args = call.get("args") or []
            if call.get("tool") == "wcat-wirecat" and len(args) >= 3 and args[0] == "search":
                query = words_of(args[2:])
            elif call.get("tool") == "mem0" and "search" in args:
                query = words_of(args[args.index("search") + 1:])
            else:
                continue
            if not query or (q, query) in seen:
                continue
            seen.add((q, query))
            rows.append({"q": q, "query": query, "row": row, "from": str(calls.relative_to(RUNS))})
out.write_text(json.dumps(rows, ensure_ascii=False, indent=0))
print(size, len(rows), "queries,", len({r["q"] for r in rows}), "questions,",
      sum(r["row"] == "mem0-b" for r in rows), "from mem0-b")
