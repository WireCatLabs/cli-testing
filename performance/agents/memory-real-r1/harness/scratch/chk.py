import json, csv, os, math
from collections import defaultdict

R = os.environ["WCAT_REAL_R1_DIR"]
RUN = R + "/runs/full/full-run"
ROWS = ["wcat-b", "qmd-md", "ceiling"]

keys = json.load(open(R + "/keys.json"))
unans = json.load(open(R + "/unans.json"))
qs = list(keys.keys()) + (list(unans.keys()) if isinstance(unans, dict) else [u.get("id", u.get("qid")) if isinstance(u, dict) else u for u in unans])
qs = [str(q) for q in qs]
print("questions", len(qs), "unique", len(set(qs)))

for row in ROWS:
    d = RUN + "/trials/" + row
    dirs = [x for x in os.listdir(d) if "." not in x]
    missing = [q for q in qs if q not in dirs]
    extra = [x for x in dirs if x not in qs]
    tok = 0; calls = []; secs = []; noresult = []
    for q in qs:
        p = d + "/" + q + "/result.json"
        if not os.path.exists(p):
            noresult.append(q); continue
        r = json.load(open(p))
        tok += r["usage"]["input_tokens"]
        calls.append(r["calls"]["counted"]); secs.append(r["seconds"])
    print(row, "dirs", len(dirs), "missing", missing, "extra", extra, "noresult", noresult)
    print(row, "tokens", tok, "n", len(calls), "mean calls %.2f" % (sum(calls) / len(calls)), "mean secs %.2f" % (sum(secs) / len(secs)))
    globals()["tok_" + row.replace("-", "_")] = tok
print("ratio qmd/wcat %.3f" % (tok_qmd_md / tok_wcat_b), "ceiling/wcat %.3f" % (tok_ceiling / tok_wcat_b))


def mcnemar(b, c):
    n = b + c
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n * 2
    return min(1.0, p)


for name in ["judging-oldkeys", "judging-newkeys"]:
    v = defaultdict(dict)
    dup = 0
    for r in csv.DictReader(open(RUN + "/" + name + "/verdicts.csv")):
        k = (r["question"], r["row"])
        if r["judge"] in v[k]:
            dup += 1
        v[k][r["judge"]] = r["verdict"]
    ok = {}
    for row in ROWS:
        judged = [q for q in qs if (q, row) in v]
        both = [q for q in qs if v.get((q, row), {}).get("claude") == "correct" and v.get((q, row), {}).get("gpt") == "correct"]
        incomplete = [q for q in judged if len(v[(q, row)]) != 2]
        ok[row] = set(both)
        print(name, row, "judged", len(judged), "both-correct", len(both), "incomplete", incomplete, "dups", dup)
    b = len(ok["wcat-b"] - ok["qmd-md"]); c = len(ok["qmd-md"] - ok["wcat-b"])
    print(name, "only-wcat", b, "only-qmd", c, "p", mcnemar(b, c))
    if name == "judging-newkeys":
        json.dump({f"{q}|{row}": v[(q, row)] for (q, row) in v}, open(os.environ["WCAT_REAL_R1_SCRATCH"] + "/newv.json", "w"))
