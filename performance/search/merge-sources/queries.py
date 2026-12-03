"""The distinct search queries wcat-a and wcat-b agents ran on the 31 questions (k01..k31), per store size."""
import json
import re
import sys
from pathlib import Path

RUNS = Path("/home/leemour/.cache/wcat-bench2/runs")
VALUED = {"--limit", "--source", "--timezone", "--kind", "--offset", "--page", "--only", "--from", "--to", "--since",
          "--until", "--after", "--before", "--chat", "--account", "--profile", "--max-chars", "--sort", "--fields"}

size, out = sys.argv[1], Path(sys.argv[2])
# The scored sessions only: first trials, repeats and the 3.10.11 family; no asides, canaries or retests.
FAMILIES = {"trials", "repeat-1", "repeat-2", "repeat-3", "repeat-4", "repeat-5", f"wcat-3111-{size}"}
seen, rows = set(), []
for calls in sorted((RUNS / size).glob("**/wcat-[ab]/k*/out/calls.jsonl")):
    parts = calls.relative_to(RUNS / size).parts
    if parts[0] not in FAMILIES or any(p.startswith(("aside", "canary", "superseded", "heldout")) for p in parts):
        continue
    q = calls.parent.parent.name
    if not re.fullmatch(r"k\d\d", q):
        continue
    for line in calls.read_text().splitlines():
        call = json.loads(line)
        args = call.get("args") or []
        if call.get("tool") != "wcat-wirecat" or len(args) < 3 or args[0] != "search":
            continue
        words, skip = [], False
        for arg in args[2:]:
            if skip:
                skip = False
                continue
            if arg.split("=")[0] in VALUED and "=" not in arg:
                skip = True
                continue
            if arg.startswith("-"):
                continue
            words.append(arg)
        query = " ".join(words).strip()
        if not query or (q, query) in seen:
            continue
        seen.add((q, query))
        rows.append({"q": q, "query": query, "kind": args[1], "from": str(calls.relative_to(RUNS))})
out.write_text(json.dumps(rows, ensure_ascii=False, indent=0))
print(size, len(rows), "queries,", len({r["q"] for r in rows}), "questions")
