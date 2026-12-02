import json, shlex, collections
from pathlib import Path
R = Path("/home/leemour/.cache/wcat-bench2/runs/10x")
OUT = Path(__file__).parent / "q10x.json"
seen, out, kinds = set(), [], collections.Counter()
for f in ["batch-1", "batch-2", "run-2", "run-3"]:
    for line in (R / f / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not r["row"].startswith("wcat"):
            continue
        for c in r.get("per_call") or []:
            cmd = c.get("command") or ""
            for part in cmd.replace("&&", ";").replace("|", ";").split(";"):
                try:
                    w = shlex.split(part)
                except ValueError:
                    continue
                if len(w) < 4 or w[0] != "wcat" or w[1] != "search":
                    continue
                kind = w[2]
                args = [a for a in w[3:] if not a.startswith("-")]
                # skip option values of the form --limit 10
                q, skip = [], False
                for a in w[3:]:
                    if skip: skip = False; continue
                    if a in ("--limit", "--source", "--timezone", "--kind", "--offset", "--page"): skip = True; continue
                    if a.startswith("-"): continue
                    q.append(a)
                if not q: continue
                query = " ".join(q)
                kinds[kind] += 1
                key = (r["question"], query)
                if key in seen: continue
                seen.add(key)
                out.append({"q": r["question"], "query": query, "kind": kind, "run": f, "row": r["row"]})
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0))
print(len(out), kinds, len({o["q"] for o in out}))
