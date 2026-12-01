"""Agreement between the author's labels and the blind second pass on the 20% sample."""
import json
from pathlib import Path
from sklearn.metrics import cohen_kappa_score
ROOT = Path("/home/leemour/.cache/wcat-bench2/classifiers")
gold = {r["id"]: r for r in map(json.loads, (ROOT / "data/synthetic.jsonl").open())}
second = [json.loads(l) for l in (ROOT / "data/relabel/output.jsonl").open()]
out = {}
for task in ["spam", "bot", "remember", "content"]:
  pairs = [(gold[s["id"]][task], s[task]) for s in second if gold[s["id"]][task] is not None]
  a, b = [str(p[0]) for p in pairs], [str(p[1]) for p in pairs]
  out[task] = {"n": len(pairs), "agree": round(sum(x == y for x, y in pairs) / len(pairs), 3),
               "kappa": round(cohen_kappa_score(a, b), 3)}
(ROOT / "results/agreement.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
