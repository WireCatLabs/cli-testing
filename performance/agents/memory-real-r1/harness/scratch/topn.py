import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402

questions = json.loads((idea6.OUT / "questions.json").read_text())
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
for build in sys.argv[1:]:
  ranks = []
  later = 0
  for q in questions:
    keys = {(r["chat"], r["msg"]) for r in resolved[q["qid"]]}
    if (idea6.OUT / f"{build}-msgs" / f"{q['qid']}.json").exists():
      ranks.append(idea6.json_cell(f"{build}-msgs", q["qid"], keys)["rank"])
    if (idea6.OUT / f"{build}-page" / f"{q['qid']}.json").exists():
      later += idea6.page_cell(f"{build}-page", q["qid"], keys)["state"] == "later"
  row = {n: sum(r is not None and r <= n for r in ranks) for n in (5, 10, 15, 20, 25, 30, 50, 100)}
  print(build, len(ranks), row, "page key only as later line:", later)
