"""Every saved idea6 page pass, scored by the old page_cell (msg: lines only) and the fixed one. Counts only.

  python3 -I recount_pages.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402

questions = [q["qid"] for q in json.loads((idea6.OUT / "questions.json").read_text())]
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())


def old_score(stdout: str, keys: set) -> dict:
  hits, later, folds = [], set(), {}
  for line in stdout.splitlines():
    if m := idea6.HIT.match(line):
      hits.append((m[1], m[2]))
    elif m := idea6.LATER.match(line):
      later.add((m[1], m[2]))
    elif m := idea6.FOLD.match(line):
      folds[m[2]] = int(m[1])
  places = [i + 1 for i, h in enumerate(hits) if h in keys]
  if places:
    return {"state": "hit", "place": min(places)}
  if keys & later:
    return {"state": "later"}
  if any(chat in folds for chat, _ in keys):
    return {"state": "chat folded"}
  return {"state": "absent"}


def totals(cells: list) -> tuple:
  shown = sum(c["state"] in ("hit", "later") for c in cells)
  first = sum(c["state"] == "hit" and c["place"] == 1 for c in cells)
  ten = sum(c["state"] == "hit" and c["place"] <= 10 for c in cells)
  folded = sum(c["state"] == "chat folded" for c in cells)
  return shown, first, ten, folded


print("| Page pass | n | grouped pages | shown old → new | first old → new | first 10 old → new | fold hid old → new |")
print("|---|---:|---:|---|---|---|---|")
for folder in sorted(p for p in idea6.OUT.iterdir() if p.is_dir() and p.name.endswith("-page")):
  old, new, grouped = [], [], 0
  for qid in questions:
    path = folder / f"{qid}.json"
    if not path.exists():
      continue
    r = json.loads(path.read_text())
    if r["exit"] != 0:
      continue
    keys = {(k["chat"], k["msg"]) for k in resolved[qid]}
    grouped += any(idea6.GROUP_REF.match(line) for line in r["stdout"].splitlines())
    old.append(old_score(r["stdout"], keys))
    new.append(idea6.score_page(r["stdout"], keys))
  a, b = totals(old), totals(new)
  print(f"| {folder.name} | {len(new)} | {grouped} | " + " | ".join(
    f"{x} → {y}" if x != y else str(x) for x, y in zip(a, b)) + " |")
