"""Split hook.mjs profiles of `search all` into stages: seconds and MB read per stage, median over the files given.

  python3 -I stages.py <profile.jsonl> [...]

A statement goes to the first stage whose test matches its call stack or SQL. Time outside SQL is startup (program
start to the first statement), the end (last statement to exit) and JS between statements.
"""
import json, re, statistics, sys
from collections import defaultdict


def has(fs, *names):
  return any(f.split("@")[0].split(".")[-1] in names for f in fs)


def path(fs, part):
  return any(part in f for f in fs)


STAGES = [
  ("store open (pragmas, schema check)", lambda fs, sql: has(fs, "openStore", "openDatabase", "migrate") or not fs),
  ("people ties of the page (shownReasons)", lambda fs, sql: has(fs, "shownReasons")),
  ("chat named in the question (namedChat)", lambda fs, sql: has(fs, "namedChat", "namedChats")),
  ("count of every message hit (countLucene)", lambda fs, sql: has(fs, "countLucene")),
  ("int8 vector scan (vec0 knn)", lambda fs, sql: "vector_index_" in sql),
  ("rescore by full vectors", lambda fs, sql: re.search(r"\bembeddings\b", sql) is not None and has(fs, "searchVectors", "rescored", "nearest", "nearestMessages", "nearestNotes")),
  ("meetings: any vectors? (status)", lambda fs, sql: has(fs, "nearestPassages") and has(fs, "status", "anyEmbedded")),
  ("later lane (withLater)", lambda fs, sql: has(fs, "withLater")),
  ("messages: meaning, other statements", lambda fs, sql: has(fs, "searchVectors", "nearestMessages")),
  ("messages: words and discovery", lambda fs, sql: has(fs, "messagesOf", "searchMessages")),
  ("records lane (mail, documents)", lambda fs, sql: has(fs, "searchRecordLane")),
  ("notes lane", lambda fs, sql: has(fs, "searchNotes")),
  ("meetings lane", lambda fs, sql: has(fs, "meetingLane", "withMeetingDocuments")),
  ("events lane", lambda fs, sql: has(fs, "searchEvents")),
  ("people lane", lambda fs, sql: has(fs, "inPersonRecords", "personMail")),
  ("other SQL", lambda fs, sql: True),
]


def one(file):
  rows = [json.loads(l) for l in open(file)]
  ev = [r for r in rows if "pid" not in r]
  launch = [r for r in rows if r.get("ev") == "launcher-hook"]
  hook = next(r for r in ev if r["ev"] == "hook")
  end = next(r for r in ev if r["ev"] == "exit")
  sql = [r for r in ev if r["ev"] in ("sql", "exec")]
  out = defaultdict(lambda: [0.0, 0.0])
  for r in sql:
    fs = r.get("at") or []
    for name, test in STAGES:
      if test(fs, r["sql"]):
        out[name][0] += r["dt"] / 1000
        out[name][1] += r.get("rb", 0) / 1e6
        break
  shift = (hook["origin"] - launch[0]["origin"]) if launch else 0
  first = sql[0]["t"]
  last = sql[-1]["t"] + sql[-1]["dt"]
  out["startup: launcher + program to first SQL"] = [(shift + first) / 1000, (sql and 0) or 0]
  out["after the last statement (print, exit)"] = [(end["t"] - last) / 1000, 0]
  in_sql = sum(r["dt"] for r in sql)
  out["JS and waits between statements"] = [(last - first - in_sql) / 1000, 0]
  # the reranker child, from spawn to exit: it loads the model and scores while the lanes run
  spawn = next((r["t"] for r in ev if r["ev"] == "spawn" and r.get("arg") == "reranker"), None)
  done = next((r["t"] for r in ev if r["ev"] == "child-exit" and r.get("arg") == "reranker"), None)
  if spawn is not None and done is not None:
    out["  reranker child alive (runs beside the lanes)"] = [(done - spawn) / 1000, 0]
  out["TOTAL (program, from launcher start)"] = [(shift + end["t"]) / 1000, end["proc"]["rb"] / 1e6]
  return out


runs = [one(f) for f in sys.argv[1:]]
names = [n for n, _ in STAGES] + [k for k in runs[0] if k not in dict(STAGES)]
for name in names:
  s = [r[name][0] for r in runs if name in r]
  mb = [r[name][1] for r in runs if name in r]
  if not s or (max(s) < 0.05 and max(mb) < 1):
    continue
  print(f"{statistics.median(s):7.2f} s {statistics.median(mb):7.0f} MB  {name}")
