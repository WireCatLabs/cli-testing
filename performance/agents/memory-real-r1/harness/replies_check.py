"""NEED-84 A (2026-12-15): the free proof of "replies first under a hit". No model calls.

  python3 -I replies_check.py <base label> <fix label>

Reads the page passes of the pinned build (<base>) and of the local fix build (<fix>) for the 65 keyed questions
(reviews/idea6/<label>/<qid>.json) and prints:
- 65-question totals per build: a key on the page (as a hit or a later: record), a key first, a key in the top 10,
  pages where a key shows only as a later: record; page length in characters and lines.
- the 6 read-on questions: for the 62 sessions that did not read on (proof-a/plan.json), whether a message the agent
  missed is on the question's page, as a hit or a later: record, on each build.
Tokens are not counted (no tokenizer here); characters stand in for them.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402
import miss_study  # noqa: E402

KEYS = json.loads((idea6.OUT / "keys-resolved.json").read_text())


def page(label: str, qid: str) -> dict:
  return json.loads((idea6.OUT / label / f"{qid}.json").read_text())


def on_page(stdout: str) -> set:
  return {(o["chat"], o["id"]) for o in miss_study.occurrences(stdout)}


def totals(label: str) -> dict:
  cells, chars, lines, failed = [], [], [], 0
  for qid, rows in KEYS.items():
    r = page(label, qid)
    if r["exit"] != 0:
      failed += 1
      continue
    keys = {(row["chat"], row["msg"]) for row in rows}
    cells.append(idea6.score_page(r["stdout"], keys))
    chars.append(len(r["stdout"]))
    lines.append(len(r["stdout"].splitlines()))
  hit = [c for c in cells if c["state"] == "hit"]
  return {"questions": len(KEYS), "failed": failed, "key on page": len(hit) + sum(c["state"] == "later" for c in cells),
          "key first": sum(c["place"] == 1 for c in hit), "key in top 10": sum(c["place"] <= 10 for c in hit),
          "key only as later": sum(c["state"] == "later" for c in cells), "chars total": sum(chars),
          "chars mean": round(sum(chars) / max(1, len(chars))), "lines mean": round(sum(lines) / max(1, len(lines)), 1)}


def read_on(base: str, fix: str) -> None:
  plan = json.loads((idea6.OUT / "proof-a/plan.json").read_text())
  measure = {r["sid"]: r for r in json.loads((idea6.OUT / "proof-a/measure.json").read_text())}
  out = {base: [0, 0], fix: [0, 0]}
  per_q: dict = {}
  for sid, v in plan.items():
    q = sid.split("/")[1]
    miss = {(c, i) for c, i, _ in v["missing"]}
    near = measure[sid]["needed_last"] <= 10
    for label in (base, fix):
      got = bool(miss & on_page(page(label, q)["stdout"]))
      out[label][0] += got
      out[label][1] += got and near
      per_q.setdefault(q, {}).setdefault(label, 0)
      per_q[q][label] += got
  n = len(plan)
  near_n = sum(measure[s]["needed_last"] <= 10 for s in plan)
  for label, (got, near_got) in out.items():
    print(f"{label}: a missed message on the question's page in {got} of {n} read-on sessions "
          f"(near group {near_got} of {near_n})")
  print("per question (private): " + "; ".join(f"{q}: {d}" for q, d in sorted(per_q.items())))
  for q in sorted(per_q):
    b, f = on_page(page(base, q)["stdout"]), on_page(page(fix, q)["stdout"])
    keys = {(row["chat"], row["msg"]) for row in KEYS[q]}
    missed = {(c, i) for sid, v in plan.items() if sid.split("/")[1] == q for c, i, _ in v["missing"]}
    print(f"  {q}: key messages on page {len(keys & b)} → {len(keys & f)}; distinct missed messages on page "
          f"{len(missed & b)} → {len(missed & f)} of {len(missed)}")


def later_counts(label: str) -> dict:
  """later: records per page and how many hits carry any, from the page text."""
  recs = hits_with = 0
  for qid in KEYS:
    out = page(label, qid)["stdout"].splitlines()
    n = sum(bool(idea6.LATER.match(line) or idea6.GROUP_LATER.match(line)) for line in out)
    recs += n
    hits_with += sum(1 for a, b in zip(out, out[1:]) if idea6.HIT.match(a) and idea6.LATER.match(b))
  return {"later records": recs, "hits with a later line (flat pages)": hits_with}


def main() -> None:
  base, fix = sys.argv[1:3]
  t = {label: totals(label) | later_counts(label) for label in (base, fix)}
  print("| measure | " + " | ".join(t) + " |\n|---|---:|---:|")
  for k in t[base]:
    print(f"| {k} | " + " | ".join(str(t[label][k]) for label in t) + " |")
  moved = []
  for qid, rows in KEYS.items():
    keys = {(row["chat"], row["msg"]) for row in rows}
    a, b = (idea6.score_page(page(label, qid)["stdout"], keys) for label in (base, fix))
    if (a["state"], a.get("place")) != (b["state"], b.get("place")):
      moved.append(f"{qid}: {a['state']} {a.get('place', '')} → {b['state']} {b.get('place', '')}")
  print(f"\nquestions whose key cell changed ({len(moved)}, private): " + "; ".join(moved))
  print()
  read_on(base, fix)


if __name__ == "__main__":
  main()
