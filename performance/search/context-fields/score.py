import json, sys, os
SIZE = os.environ.get("SIZE", "1x")
from collections import defaultdict
KEYS = {k["id"]: k for k in json.load(open(f"/home/leemour/.cache/wcat-bench2/data/{SIZE}/keys.json"))}
RM = json.load(open(f"/home/leemour/.cache/wcat-bench2/stores/{SIZE}/wcat/store/state.json"))["keys"]
RM.update({"2d86a6824b": "document:20", "f2ac259b86": "document:124"} if SIZE == "1x" else {"034f55cb46": "document:13"})
def rerank(d):
    refs = d["refs"] or []
    d["ranks"] = {e: (refs.index(RM[e]) + 1 if RM.get(e) in refs else None) for e in KEYS[d["q"]]["evidence"]}
    return d
def load(p): return {(d["q"], d["query"]): rerank(d) for d in map(json.loads, open(p))}
runs = [load(p) for p in sys.argv[1:]]
common = set.intersection(*[set(r) for r in runs])
def stats(r, ks):
    hit = sum(1 for k in ks if any(v and v <= 5 for v in r[k]["ranks"].values()))
    top1 = sum(1 for k in ks if any(v == 1 for v in r[k]["ranks"].values()))
    rec = sum(sum(1 for v in r[k]["ranks"].values() if v and v <= 5) / len(r[k]["ranks"]) for k in ks) / len(ks)
    errs = sum(1 for k in ks if r[k]["refs"] is None)
    return hit, top1, round(rec, 3), errs
ks = sorted(common)
print("queries", len(ks))
for p, r in zip(sys.argv[1:], runs): print(p, "hit@5 #1 recall@5 errors", stats(r, ks))
byq = defaultdict(list)
for k in ks: byq[k[0]].append(k)
print("per question: hit@5 per run (n queries)")
for q in sorted(byq):
    row = [stats(r, byq[q])[0] for r in runs]
    rec = [stats(r, byq[q])[2] for r in runs]
    flag = " <" if row[-1] < row[0] or rec[-1] < rec[0] else (" >" if row[-1] > row[0] or rec[-1] > rec[0] else "")
    print(q, len(byq[q]), row, rec, flag)
