"""Hit@5 (any key record in the top 5), key record at #1 and mean recall@5 over the queries every run holds.

SIZE=1x python3 score.py before.jsonl after.jsonl [...]; SUBSET=dated keeps the queries that name a date or a month,
and every query of a temporal question.
"""
import json
import os
import re
import sys
from collections import defaultdict

SIZE = os.environ.get("SIZE", "1x")
KEYS = {k["id"]: k for k in json.load(open(f"/home/leemour/.cache/wcat-bench2/data/{SIZE}/keys.json"))}
DATED = re.compile(r"(january|february|march|april|june|july|august|september|october|november|december|январ|феврал"
                   r"|март|апрел|\bма[йяе]\b|июн|июл|август|сентябр|октябр|ноябр|декабр|\d{4}-\d{2}-\d{2}|сегодня|вчера"
                   r"|позавчера|назад|прошл\w* (недел|месяц|год)|last (week|month|year)|this (week|month))", re.I)


def dated(key):
    return KEYS[key[0]]["type"] == "temporal" or bool(DATED.search(key[1]))


def load(path):
    return {(d["q"], d["query"]): d for d in map(json.loads, open(path))}


runs = [load(p) for p in sys.argv[1:]]
keys = sorted(set.intersection(*[set(r) for r in runs]))
if os.environ.get("SUBSET") == "dated":
    keys = [k for k in keys if dated(k)]


def stats(run, ks):
    hit = sum(1 for k in ks if any(v and v <= 5 for v in run[k]["ranks"].values()))
    top1 = sum(1 for k in ks if any(v == 1 for v in run[k]["ranks"].values()))
    rec = sum(sum(1 for v in run[k]["ranks"].values() if v and v <= 5) / len(run[k]["ranks"]) for k in ks) / max(len(ks), 1)
    errors = sum(1 for k in ks if run[k]["refs"] is None)
    return hit, top1, round(rec, 3), errors


print(SIZE, "queries", len(keys))
for path, run in zip(sys.argv[1:], runs):
    print(f"  {path}: hit@5 {stats(run, keys)[0]}  #1 {stats(run, keys)[1]}  recall@5 {stats(run, keys)[2]}"
          f"  errors {stats(run, keys)[3]}")
by_q = defaultdict(list)
for k in keys:
    by_q[k[0]].append(k)
print("per question (n queries): hit@5 per run | recall@5 per run")
for q in sorted(by_q):
    hits = [stats(r, by_q[q])[0] for r in runs]
    recs = [stats(r, by_q[q])[2] for r in runs]
    flag = " <" if hits[-1] < hits[0] or recs[-1] < recs[0] else (" >" if hits[-1] > hits[0] or recs[-1] > recs[0] else "")
    print(f"  {q} ({len(by_q[q])}) {hits} | {recs}{flag}")
if os.environ.get("MOVES"):
    print("queries whose best key rank moved (first run -> last run):")
    for k in keys:
        a = min((v for v in runs[0][k]["ranks"].values() if v), default=None)
        b = min((v for v in runs[-1][k]["ranks"].values() if v), default=None)
        if a != b:
            print(f"  {k[0]} {a} -> {b}  {k[1][:110]}")
