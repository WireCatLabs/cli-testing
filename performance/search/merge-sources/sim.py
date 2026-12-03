"""Replays merge variants offline on the per-source lists that `search all` dumped (WCAT_EXP_DUMP), and scores them.

python3 sim.py <size> <set: q|u> <variant>... ; a variant is name[:param=value,...]. `base` is today's oneList.
CHECK=runs/base-1x.jsonl compares the simulated base with what the CLI printed.
"""
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BENCH = Path("/home/leemour/.cache/wcat-bench2")
size, qset, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
DUMP = Path(f"/var/tmp/wcat-merge/stores/{size}/store/home/dump")
keys_path = BENCH / "data" / ("unseen/" if qset == "u" else "") / size / "keys.json"
KEYS = {k["id"]: k for k in json.loads(keys_path.read_text())}
refmap = json.loads((BENCH / f"stores/{size}/wcat-3.10.11/store/state.json").read_text())["keys"]
refmap.update({"2d86a6824b": "document:20", "f2ac259b86": "document:124"} if size == "1x" else {"034f55cb46": "document:13"})
queries = [i for i in json.loads(Path(f"/var/tmp/wcat-merge/h/{qset}{size}.json").read_text())
           if KEYS[i["q"]]["type"] != "unanswerable"]
LIMIT, PERIOD_DEPTH, PERIOD_BOOST, RRF_K = 10, 100, 0.015, 60
DISCOVER = json.loads(Path("/var/tmp/wcat-merge/h/discover.json").read_text())


def parse_at(at):
    if not at:
        return math.nan
    return datetime.fromisoformat(at.replace("Z", "+00:00")).timestamp() * 1000


def places(d):
    """Each hit once, at its best rank in its source, with the cosine oneList gives it."""
    place = {}
    for li, lst in enumerate(d["lists"]):
        above = -math.inf
        for rank, item in enumerate(lst):
            above = d["cosines"].get(item["ref"], above)
            held = place.get(item["key"])
            if not held or rank < held["rank"]:
                place[item["key"]] = {**item, "rank": rank, "cos": above, "own": item["ref"] in d["cosines"],
                                      "src": li, "n": len(lst)}
    return list(place.values())


def merge(d, name, p):
    ps = places(d)
    best = max((x["cos"] for x in ps if x["own"]), default=-math.inf)
    weak = p.get("fw", 1) == 0 and d.get("fallback")
    words = lambda x: not weak and x["by"] is not None and any(b != "meaning" for b in x["by"])  # noqa: E731
    if p.get("fh", 1) == 0 and d.get("fallback"):
        # A retried page has no head: any-word hits lead their sources too easily.
        key = lambda x: (-x["cos"], x["rank"])  # noqa: E731
    elif name == "base":
        key =lambda x: (min(x["rank"], 1), -x["cos"], x["rank"])  # noqa: E731
    elif name == "cos":
        key = lambda x: (-x["cos"], x["rank"])  # noqa: E731
    elif name == "headw":
        # Every source's first hit leads, as today; a hit every query word found gains b over its cosine, inside the
        # head and, with rest=1, in the rest of the page too. Question and retry words are any-word, so they gain nothing.
        b, rest = p.get("b", 0.05), p.get("rest", 0)
        loose = d.get("fallback") or DISCOVER.get(d["text"], False)
        strong = lambda x: not loose and x["by"] is not None and any(b_ != "meaning" for b_ in x["by"])  # noqa: E731
        val = lambda x: x["cos"] + (b if strong(x) and (x["rank"] == 0 or rest) else 0)  # noqa: E731
        key = lambda x: (min(x["rank"], 1), -val(x), x["rank"])  # noqa: E731
    elif name == "rel":
        # Cosines calibrated per source: each hit's cosine minus lam times its source's best cosine.
        lam = p.get("lam", 0.5)
        top = {}
        for x in ps:
            if x["own"]:
                top[x["src"]] = max(top.get(x["src"], -math.inf), x["cos"])
        val = lambda x: x["cos"] - lam * top.get(x["src"], 0) if x["cos"] > -math.inf else math.inf  # noqa: E731
        key = lambda x: (min(x["rank"], 1) if p.get("head", 0) else 0, -val(x), x["rank"])  # noqa: E731
    elif name == "strong":
        # A source's first hit leads only when every word of the query found it (not a question, not the any-word
        # retry), or when its cosine is within gap of the page's best. Strong word hits lead the head; with tier=1
        # they also go before the hits only meaning found in the rest of the page.
        gap, tier = p.get("gap", 0.05), p.get("tier", 0)
        loose = d.get("fallback") or DISCOVER.get(d["text"], False)
        strong = lambda x: not loose and x["by"] is not None and any(b != "meaning" for b in x["by"])  # noqa: E731
        key = lambda x: (  # noqa: E731
            0 if x["rank"] == 0 and (strong(x) or (x["own"] and x["cos"] >= best - gap)) else 1,
            0 if strong(x) and (x["rank"] == 0 or tier) else 1, -x["cos"], x["rank"])
    elif name == "headgap":
        # A source's first hit goes to the head only when its cosine is near the best one.
        gap = p.get("gap", 0.05)
        key = lambda x: (0 if x["rank"] == 0 and x["cos"] >= best - gap else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headboth":
        # A source's first hit goes to the head only when words and meaning both found it.
        key = lambda x: (0 if x["rank"] == 0 and words(x) and x["own"] else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headwords":
        key = lambda x: (0 if x["rank"] == 0 and words(x) else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "wordsfirst":
        # Every hit both words and meaning found leads, by cosine; then the rest.
        key = lambda x: (0 if words(x) and x["own"] else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headboth_or_gap":
        gap = p.get("gap", 0.05)
        key = lambda x: (0 if x["rank"] == 0 and ((words(x) and x["own"]) or x["cos"] >= best - gap) else 1,  # noqa: E731
                         -x["cos"], x["rank"])
    elif name == "headbothn":
        # Up to n hits per source that words and meaning both found lead.
        n = p.get("n", 1)
        key = lambda x: (0 if x["rank"] < n and words(x) and x["own"] else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headtier":
        # Every source's first hit still leads; among them, those words found come first.
        key = lambda x: (min(x["rank"], 1), 0 if words(x) else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headtieronly":
        key = lambda x: (min(x["rank"], 1), 0 if words(x) or x["rank"] else 1, -x["cos"], x["rank"])  # noqa: E731
    elif name == "headtiergap":
        # As headtier, but a first hit only meaning found leads only when its cosine is near the best one.
        gap = p.get("gap", 0.05)
        key = lambda x: (0 if x["rank"] == 0 and (words(x) or x["cos"] >= best - gap) else 1,  # noqa: E731
                         0 if words(x) else 1, -x["cos"], x["rank"])
    elif name == "headbonus":
        # A source's first hit gains h over its cosine instead of a fixed head slot. One that only words found, with no
        # cosine at all, keeps its head slot as today.
        h = p.get("h", 0.05)
        key = lambda x: ((0, 0) if x["rank"] == 0 and x["cos"] == -math.inf  # noqa: E731
                         else (1, -(x["cos"] + (h if x["rank"] == 0 else 0))), x["rank"])
    elif name == "headbothgap":
        gap = p.get("gap", 0.05)
        key = lambda x: (0 if x["rank"] == 0 and x["cos"] >= best - gap and words(x) else 1, -x["cos"],  # noqa: E731
                         x["rank"])
    elif name == "rrf":
        # Two votes: the rank in its source and the rank by cosine across sources.
        k, w = p.get("k", 60), p.get("w", 1.0)
        by_cos = sorted(ps, key=lambda x: (-x["cos"], x["rank"]))
        crank = {id(x): i for i, x in enumerate(by_cos)}
        key = lambda x: (-(w / (k + x["rank"] + 1) + 1 / (k + crank[id(x)] + 1)), x["rank"])  # noqa: E731
    elif name == "score":
        # One score: the cosine, plus a bonus for a words match and for the place in its source.
        b, r = p.get("b", 0.02), p.get("r", 0.02)
        key = lambda x: (-(x["cos"] + (b if words(x) else 0) + r / (x["rank"] + 1)), x["rank"])  # noqa: E731
    else:
        raise SystemExit(f"unknown variant {name}")
    return sorted(ps, key=key)


def final(d, name, p):
    merged = merge(d, name, p)
    found = {x["ref"]: x for x in merged}
    top = [found.get(r, {"ref": r, "at": None}) for r in d["person"]]
    refs = set(d["person"])
    ordered = top + [x for x in merged if x["ref"] not in refs]
    period = d["period"]
    if period:
        def inside(x):
            at = parse_at(x.get("at"))
            return not math.isnan(at) and period["from"] <= at < period["to"]
        scored = [(1 - i / PERIOD_DEPTH + (PERIOD_BOOST if inside(x) else 0), i, x) for i, x in enumerate(ordered)]
        ordered = [x for _, _, x in sorted(scored, key=lambda t: (-t[0], t[1]))]
    out, seen = [], set()
    for x in ordered:
        if x["ref"] not in seen:
            seen.add(x["ref"])
            out.append(x["ref"])
    return out[:LIMIT]


def ranks_of(q, refs):
    return {e: (refs.index(refmap[e]) + 1 if refmap.get(e) in refs else None) for e in KEYS[q]["evidence"]}


def dump_of(text, retry=False):
    """Today's lists; with retry, the lists of the any-word retry where the words lanes found nothing."""
    name = hashlib.sha1(text.encode()).hexdigest() + ".json"
    retried = DUMP.with_name("dump-any") / name
    if retry and retried.exists():
        return json.loads(retried.read_text())
    f = DUMP / name
    return json.loads(f.read_text()) if f.exists() else None


def parse(spec):
    name, _, rest = spec.partition(":")
    return name, {k: float(v) for k, v in (kv.split("=") for kv in rest.split(",") if kv)}


rows, retry_rows = {}, {}
missing = 0
for i in queries:
    d = dump_of(i["query"])
    if d is None:
        missing += 1
        continue
    rows[(i["q"], i["query"])] = d
    retry_rows[(i["q"], i["query"])] = dump_of(i["query"], retry=True)
if os.environ.get("ANY"):
    rows = retry_rows
if os.environ.get("CHECK"):
    # CHECK_AS names the variant the checked run was built with (default: today's merge).
    real = {(r["q"], r["query"]): r["refs"] for r in map(json.loads, open(os.environ["CHECK"]))}
    as_name, as_p = parse(os.environ.get("CHECK_AS", "base"))
    same = sum(1 for k, d in rows.items() if real.get(k) == final(d, as_name, as_p))
    diff = [k for k, d in rows.items() if real.get(k) is not None and real.get(k) != final(d, as_name, as_p)]
    print(f"check: {same} of {len(rows)} the same; {len(diff)} differ; missing dumps {missing}")
    for k in diff[:5]:
        print("  ", k[0], k[1][:80], "\n    real", real[k][:10], "\n    sim ", final(rows[k], as_name, as_p))


def stats(res, ks):
    hit = sum(1 for k in ks if any(v and v <= 5 for v in res[k].values()))
    top1 = sum(1 for k in ks if any(v == 1 for v in res[k].values()))
    rec = sum(sum(1 for v in res[k].values() if v and v <= 5) / len(res[k]) for k in ks) / max(len(ks), 1)
    return hit, top1, round(rec, 3)


results = {}
for spec in ["base", *specs]:
    retry, plain = spec.startswith("any+"), spec.removeprefix("any+")
    name, p = parse(plain)
    results[spec] = {k: ranks_of(k[0], final((retry_rows if retry else rows)[k], name, p)) for k in rows}
ks = sorted(rows)
by_q = defaultdict(list)
for k in ks:
    by_q[k[0]].append(k)


def big_loss(a, b, n):
    """The gate, fixed before the variants were compared: a question loses big when its queries with a key in the top
    5 or at #1 drop by max(2, 10 % of its queries), or its mean recall@5 drops by 0.05 or more over 5+ queries."""
    step = max(2, math.ceil(n / 10))
    return a[0] - b[0] >= step or a[1] - b[1] >= step or (n >= 5 and a[2] - b[2] >= 0.05)


print(f"{size} {qset}: {len(ks)} queries")
for spec, res in results.items():
    s = stats(res, ks)
    big = [q for q in sorted(by_q) if big_loss(stats(results["base"], by_q[q]), stats(res, by_q[q]), len(by_q[q]))]
    print(f"  {spec:32s} top5 {s[0]:4d}  #1 {s[1]:4d}  recall@5 {s[2]:.3f}  big losses {','.join(big) or '-'}")
if os.environ.get("MOVEQ"):
    for spec, res in list(results.items())[1:]:
        print(f"queries of {os.environ['MOVEQ']} whose best key rank moved, base -> {spec}:")
        for k in by_q[os.environ["MOVEQ"]]:
            a = min((v for v in results["base"][k].values() if v), default=None)
            b = min((v for v in res[k].values() if v), default=None)
            if a != b:
                print(f"  {a} -> {b}  {k[1][:120]}")
if os.environ.get("PERQ"):
    for spec, res in list(results.items())[1:]:
        print(f"per question, base -> {spec} (top5, #1, recall@5):")
        for q in sorted(by_q):
            a, b = stats(results["base"], by_q[q]), stats(res, by_q[q])
            if a != b:
                flag = "BIG LOSS" if big_loss(a, b, len(by_q[q])) else ""
                print(f"  {q} ({len(by_q[q])}) {a} -> {b} {flag}")
