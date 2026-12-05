"""S4 search quality: runs the 10 queries of queries.tsv through one tool and writes s4-<mode>.csv in $UX_WORK.

usage: python3 s4.py gh | gthb-api | gthb-api-semantic | gthb-local | gthb-local-compact
The seconds column is measured around cmd(q), so for the semantic modes it includes the 7 s pause that keeps under
GitHub's semantic search limit; g.sh's own time in cmd.csv does not.
"""

import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
L = os.environ.get("UX_WORK", os.getcwd())
G = f"{HERE}/g.sh"
QUERIES = f"{HERE}/queries.tsv"
MODE = sys.argv[1]
OUT = f"{L}/s4-{MODE}.csv"


def cmd(q):
  if MODE == "gh":
    return ["gh", "search", "issues", "--repo", "tj/commander.js", "--limit", "5", "--json", "number", "--", *q.split()]
  if MODE == "gthb-api":
    return ["gthb", "tj", "api", "search", "issues-and-pull-requests", "--q", f"repo:tj/commander.js is:issue {q}",
            "--per-page", "5", "--json=number"]
  if MODE in ("gthb-api-semantic", "gthb-api-hybrid"):
    time.sleep(7)
    return ["gthb", "tj", "api", "search", "issues-and-pull-requests", "--q", f"repo:tj/commander.js is:issue {q}",
            "--per-page", "5", "--search-type", MODE.rsplit("-", 1)[1], "--json=number"]
  if MODE == "gthb-local":
    return ["gthb", "tj", "issues", "search", *q.split(), "--json", "--limit", "5"]
  if MODE == "gthb-local-compact":
    return ["gthb", "tj", "issues", "search", *q.split(), "--compact", "--limit", "5"]
  raise SystemExit(MODE)


with open(OUT, "w") as out:
  out.write("id,query,target,rank,returned,seconds,bytes,exit\n")
  for line in open(QUERIES):
    qid, q, targets = line.rstrip("\n").split("\t")
    targets = {int(t) for t in targets.split(",")}
    t = time.time()
    r = subprocess.run([G, f"S4-{MODE}-q{qid}", *cmd(q)], capture_output=True, text=True,
                       env={"MAX": "100000", **os.environ})
    secs = round(time.time() - t, 2)
    head = r.stdout.splitlines()[0]
    m = re.search(r"exit=(\d+) sec=\S+ bytes=(\d+)", head)
    body = "\n".join(r.stdout.splitlines()[1:]).split("--- stderr:")[0]
    nums = [int(n) for n in re.findall(r'"number"\s*:\s*(\d+)', body)]
    if MODE.startswith("gthb-local"):
      nums = [int(n) for n in re.findall(r"commander\.js#(\d+)", body)]
    seen = []
    for n in nums:
      if n not in seen:
        seen.append(n)
    rank = next((i + 1 for i, n in enumerate(seen[:5]) if n in targets), 0)
    out.write(f'{qid},"{q}",{"|".join(map(str, sorted(targets)))},{rank},{"|".join(map(str, seen[:5]))},{secs},'
              f"{m.group(2)},{m.group(1)}\n")
    out.flush()
    print(qid, rank, seen[:5], secs)
