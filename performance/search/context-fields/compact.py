"""For queries whose key record is in the top 5, does its --compact line show the answer value?"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CTX = Path(__file__).parent
SIZE = os.environ.get("SIZE", "10x")
KEYS = {k["id"]: k for k in json.load(open(f"/home/leemour/.cache/wcat-bench2/data/{SIZE}/keys.json"))}
RM = json.load(open(f"/home/leemour/.cache/wcat-bench2/stores/{SIZE}/wcat/store/state.json"))["keys"]
RM.update({"034f55cb46": "document:13"} if SIZE == "10x" else {"2d86a6824b": "document:20", "f2ac259b86": "document:124"})
TEXT = {}
for line in open(f"/home/leemour/.cache/wcat-bench2/data/{SIZE}/corpus.jsonl"):
    r = json.loads(line); TEXT[r["id"]] = r.get("text", "")
rows = [json.loads(l) for l in open(sys.argv[1])]
out = Path(sys.argv[2])
norm = lambda s: re.sub(r"[\s  ]+", " ", s.lower())
todo = []
for r in rows:
    k = KEYS[r["q"]]
    if not k.get("value_forms") or not r["refs"]: continue
    top = r["refs"][:5]
    ev = [e for e in k["evidence"] if RM.get(e) in top and any(norm(f) in norm(TEXT.get(e, "")) for f in k["value_forms"])]
    if ev: todo.append((r, ev))

def run(item):
    r, ev = item
    p = subprocess.run([str(CTX / "ww"), "search", "all", r["query"], "--compact", "--limit", "10"], capture_output=True, text=True, timeout=300)
    lines = p.stdout.splitlines()
    res = {}
    for e in ev:
        ref = RM[e]
        line = next((l for l in lines if l.lstrip().removeprefix("later: ").startswith(ref + " ")), None)
        forms = KEYS[r["q"]]["value_forms"]
        res[e] = None if line is None else any(norm(f) in norm(line) for f in forms)
    return {"q": r["q"], "query": r["query"], "shown": res}

with out.open("w") as f, ThreadPoolExecutor(4) as pool:
    for row in pool.map(run, todo):
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
rs = [json.loads(l) for l in open(out)]
vals = [v for r in rs for v in r["shown"].values()]
print(f"queries {len(rs)} records {len(vals)} value shown {sum(1 for v in vals if v)} hidden {sum(1 for v in vals if v is False)} line not found {sum(1 for v in vals if v is None)}")
