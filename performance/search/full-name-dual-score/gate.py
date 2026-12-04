"""Checks the five clauses of GATE.md for one variant against the baseline.

python3 gate.py <base tag> <variant tag>: reads runs/<tag>-{1x,10x,u1x,u10x}.jsonl.
"""
import json
import re
import sqlite3
import sys
from collections import defaultdict
from urllib.parse import unquote

BENCH = "/home/leemour/.cache/wcat-bench2"
SETS = [("1x", "", f"{BENCH}/data/1x/keys.json"), ("10x", "", f"{BENCH}/data/10x/keys.json"),
        ("1x", "u", f"{BENCH}/data/unseen/1x/keys.json"), ("10x", "u", f"{BENCH}/data/unseen/10x/keys.json")]
base_tag, var_tag = sys.argv[1], sys.argv[2]


def norm(text):
    return (text or "").lower().replace("ё", "е")


def words(text):
    return re.findall(r"\w+", norm(text))


def load(path):
    return {(d["q"], d["query"]): d for d in map(json.loads, open(path))}


def stats(run, ks):
    hit = sum(1 for k in ks if any(v and v <= 5 for v in run[k]["ranks"].values()))
    top1 = sum(1 for k in ks if any(v == 1 for v in run[k]["ranks"].values()))
    rec = sum(sum(1 for v in run[k]["ranks"].values() if v and v <= 5) / len(run[k]["ranks"]) for k in ks)
    return hit, top1, round(rec / max(len(ks), 1), 3)


failures, by_type = [], defaultdict(lambda: [0, 0, 0])
full_rows, own_rows = [], []
for size, prefix, keys_path in SETS:
    name = f"{prefix}{size}"
    keys = {k["id"]: k for k in json.load(open(keys_path))}
    db = sqlite3.connect(f"file:{BENCH}/stores/{size}/wcat-3.10.17/store/home/.local/share/WireCat/wirecat.db"
                         "?mode=ro&immutable=1", uri=True)
    refmap = json.load(open(f"{BENCH}/stores/{size}/wcat-3.10.11/store/state.json"))["keys"]
    full = [p for (n,) in db.execute("select name from persons where name is not null") if 2 <= len(p := words(n)) <= 3]

    def sender(ref):
        if not ref or not ref.startswith("msg:"):
            return None
        seg = ref.split("/")
        row = db.execute("select m.sender_name from messages m join chats c on c.id = m.chat_id "
                         "where m.external_id = ? and c.external_id = ?", (unquote(seg[-1]), unquote(seg[-2]))).fetchone()
        return norm(row[0]) if row else None

    base, var = load(f"runs/{base_tag}-{name}.jsonl"), load(f"runs/{var_tag}-{name}.jsonl")
    ks = sorted(set(base) & set(var))
    b, v = stats(base, ks), stats(var, ks)
    print(f"{name}: {len(ks)} queries  base top5 {b[0]} #1 {b[1]} r@5 {b[2]}  |  {var_tag} top5 {v[0]} #1 {v[1]} r@5 {v[2]}")
    if any(v[i] < b[i] for i in range(3)):
        failures.append(f"1 totals fall on {name}")
    by_q = defaultdict(list)
    for k in ks:
        by_q[k[0]].append(k)
        named = [p for p in full if all(x in set(words(k[1])) for x in p)]
        if named:
            full_rows.append((name, k))
            senders = {sender(refmap.get(e)) for e in keys[k[0]]["evidence"]}
            if any(" ".join(p) in senders for p in named):
                own_rows.append((name, k))
        kind = keys[k[0]]["type"]
        by_type[kind][0] += 1
        by_type[kind][1] += stats(base, [k])[0]
        by_type[kind][2] += stats(var, [k])[0]
    for q, qk in sorted(by_q.items()):
        sb, sv = stats(base, qk), stats(var, qk)
        allowed = max(2, 0.1 * len(qk))
        if sb[0] - sv[0] >= allowed or sb[1] - sv[1] >= allowed or (len(qk) >= 5 and sb[2] - sv[2] >= 0.05):
            failures.append(f"3 {name} {q} loses big: {sb} -> {sv} over {len(qk)} queries")
        if sb != sv:
            print(f"    {q} ({len(qk)}): top5 {sb[0]}->{sv[0]}  #1 {sb[1]}->{sv[1]}  r@5 {sb[2]}->{sv[2]}")
    globals()[f"runs_{name}"] = (base, var)

print("by type (queries, base top5, variant top5):")
for kind, (n, hb, hv) in sorted(by_type.items()):
    print(f"    {kind}: {n} {hb} -> {hv}")
    if hb - hv > max(2, 0.1 * n):
        failures.append(f"4 type {kind} loses {hb - hv} of {n}")
for label, rows in (("full-name", full_rows), ("own-sender", own_rows)):
    for set_name in ("1x", "10x", "u1x", "u10x"):
        sub = [k for s, k in rows if s == set_name]
        base, var = globals()[f"runs_{set_name}"]
        sb, sv = stats(base, sub), stats(var, sub)
        print(f"{label} {set_name}: {len(sub)} queries  top5 {sb[0]} -> {sv[0]}  #1 {sb[1]} -> {sv[1]}")
        if sv[0] < sb[0] or (label == "full-name" and sv[1] < sb[1]):
            failures.append(f"4 {label} subset falls on {set_name}: {sb} -> {sv}")
        if label == "own-sender" and any(sv[i] < sb[i] for i in range(3)):
            failures.append(f"5 own-sender subset falls on {set_name}: {sb} -> {sv}")
dev_rise = False
for s in ("u1x", "u10x"):
    base, var = globals()[f"runs_{s}"]
    ks = sorted(set(base) & set(var))
    if stats(var, ks)[0] > stats(base, ks)[0]:
        dev_rise = True
if not dev_rise:
    failures.append("2 dev top 5 does not rise at 1x or 10x")
print("PASS" if not failures else "FAIL:\n  " + "\n  ".join(failures))
