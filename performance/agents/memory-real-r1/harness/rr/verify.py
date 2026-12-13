"""NEED-64 page check (2026-12-13): totals only, writes nothing. Off vs on for the agent's page (`--compact`) and for
the messages list (`--only messages --json --limit 100`).

  python3 -I verify.py rr0 rr1

Proof the reranker ran: wcat's JSON drops `messagesRerank`, so a question whose top-50 message order is identical in
both arms is one where the reranker may have been skipped; those are counted.
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402

off, on = sys.argv[1:3]
questions = [q["qid"] for q in json.loads((idea6.OUT / "questions.json").read_text())]
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())


def refs(label: str, qid: str) -> list[str]:
  r = json.loads((idea6.OUT / label / f"{qid}.json").read_text())
  return [i["ref"] for i in json.loads(r["stdout"]).get("items") or [] if i.get("kind") == "message"] if r["exit"] == 0 else []


def shown(cell: dict) -> bool:
  return cell["state"] in ("hit", "later")


same_order, same_set, pages = 0, 0, {off: [], on: []}
msgs = {off: [], on: []}
for qid in questions:
  keys = {(k["chat"], k["msg"]) for k in resolved[qid]}
  a, b = refs(f"{off}-msgs", qid)[:50], refs(f"{on}-msgs", qid)[:50]
  same_order += a == b
  same_set += set(a) == set(b)
  for label in (off, on):
    pages[label].append(idea6.page_cell(f"{label}-page", qid, keys))
    msgs[label].append(idea6.json_cell(f"{label}-msgs", qid, keys))

print(f"questions {len(questions)}; top-50 message order identical off/on: {same_order} (reranker skipped or no move);"
      f" same top-50 set: {same_set}")
for label in (off, on):
  cells = pages[label]
  n_shown = sum(map(shown, cells))
  hit10 = sum(c["state"] == "hit" and c["place"] <= 10 for c in cells)
  first = sum(c["state"] == "hit" and c["place"] == 1 for c in cells)
  exits = sum(c["state"].startswith("exit") for c in cells)
  secs = [c.get("seconds", 0) for c in cells]
  print(f"page {label}: key shown {n_shown}, key hit 1st {first}, in first 10 {hit10}, exits {exits}, "
        f"hits per page median {statistics.median(c.get('hits', 0) for c in cells)}, "
        f"seconds median {statistics.median(secs):.1f} max {max(secs):.1f}")
gained = sum(not shown(a) and shown(b) for a, b in zip(pages[off], pages[on]))
lost = sum(shown(a) and not shown(b) for a, b in zip(pages[off], pages[on]))
up = sum(a["state"] == b["state"] == "hit" and b["place"] < a["place"] for a, b in zip(pages[off], pages[on]))
down = sum(a["state"] == b["state"] == "hit" and b["place"] > a["place"] for a, b in zip(pages[off], pages[on]))
print(f"page: keys gained {gained}, lost {lost}; key place up {up}, down {down}")
for n in (1, 3, 5, 10, 20):
  row = [sum(1 for c in msgs[label] if c["rank"] is not None and c["rank"] <= n) for label in (off, on)]
  print(f"messages list: key in top {n}: off {row[0]}, on {row[1]}")
mrr = [sum(1 / c["rank"] for c in msgs[label] if c["rank"]) / len(questions) for label in (off, on)]
print(f"messages list MRR: off {mrr[0]:.3f}, on {mrr[1]:.3f}; time-cut lanes: "
      f"off {sum(c.get('time_cut', False) for c in msgs[off])}, on {sum(c.get('time_cut', False) for c in msgs[on])}")
