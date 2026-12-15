"""Re-score everything judged under keys-v3, with no model calls (2026-12-15).

  python3 -I rescore.py          → Markdown tables on stdout; audit/rescore.json (private)

keys-v3 changes against keys-v2 (PILOT "Question audit"):
- questions with set `underspecified` leave the main totals and are counted on their own;
- H8 and 4 (owner's rulings: the agents' answer is correct): a session counts correct when at least one judge said
  correct. Every other question: correct = both judges said correct, as before.

The two effects are shown apart: "widened" keeps every question and applies only the H8/4 rule; "main" also drops the
underspecified questions.

1. The skill rounds (tournament 1 and 2, batches b1 and b2, rounds x and y), per arm, with the best-2 ranking re-applied
   (both correct, then either correct, then key in output, then fewer input tokens) on the main set.
2. Every other judged run (runs/full/*/judging-newkeys/verdicts.csv), per run and row.
3. Fix A's 65-question page check (base65-page against fix65-page), main set and underspecified set apart.
4. The 62 read-on sessions of the replay.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402
import sv_run  # noqa: E402
import sv_table  # noqa: E402

V2 = json.loads((ROOT / "keys-v2.json").read_text())
V3 = json.loads((ROOT / "keys-v3.json").read_text())
MOVED = {q for q, v in V3.items() if v["set"] == "underspecified"}
# The page checks score against the resolved keys, as replies_check.py and idea6 do.
RESOLVED = json.loads((idea6.OUT / "keys-resolved.json").read_text())
EITHER = {"H8", "4"}
ROUNDS = ("1", "2", "b1", "b2", "x", "y")


def ok_v2(q: str, v: str) -> bool:
  return v == "RR"


def ok_v3(q: str, v: str) -> bool:
  return "R" in v if q in EITHER else v == "RR"


def cell(cells: list[tuple[str, str]]) -> dict:
  main = [(q, v) for q, v in cells if q not in MOVED]
  moved = [(q, v) for q, v in cells if q in MOVED]
  return {
    "sessions": len(cells),
    "v2 correct": sum(ok_v2(q, v) for q, v in cells),
    "widened correct": sum(ok_v3(q, v) for q, v in cells),
    "main sessions": len(main),
    "main correct": sum(ok_v3(q, v) for q, v in main),
    "main either": sum("R" in v for _, v in main),
    "moved sessions": len(moved),
    "moved both correct": sum(v == "RR" for _, v in moved),
    "H8/4 sessions": sum(q in EITHER for q, _ in cells),
    "H8/4 changed": sum(ok_v3(q, v) != ok_v2(q, v) for q, v in cells if q in EITHER),
    "H8/4 no judge correct": sum("R" not in v for q, v in cells if q in EITHER),
  }


def skill_rounds() -> dict:
  out = {}
  for round_ in ROUNDS:
    ranking = []
    for arm in sv_run.arms(round_):
      rows = sv_table.arm_rows(round_, arm)
      c = cell([(r["q"], r["v"]) for r in rows])
      main = [r for r in rows if r["q"] not in MOVED]
      c["main key in output"] = sum(r["adopt"]["moves"]["key_in_output"] for r in main)
      c["main input"] = sum(r["input"] for r in main)
      c["v2 either"] = sum("R" in r["v"] for r in rows)
      c["v2 key in output"] = sum(r["adopt"]["moves"]["key_in_output"] for r in rows)
      c["v2 input"] = sum(r["input"] for r in rows)
      out[f"{round_}/{arm}"] = c
      ranking.append(arm)
    v2 = sorted(ranking, key=lambda a: (-out[f"{round_}/{a}"]["v2 correct"], -out[f"{round_}/{a}"]["v2 either"],
                                         -out[f"{round_}/{a}"]["v2 key in output"], out[f"{round_}/{a}"]["v2 input"]))
    v3 = sorted(ranking, key=lambda a: (-out[f"{round_}/{a}"]["main correct"], -out[f"{round_}/{a}"]["main either"],
                                         -out[f"{round_}/{a}"]["main key in output"],
                                         out[f"{round_}/{a}"]["main input"]))
    out[f"{round_}/ranking"] = {"keys-v2": v2, "keys-v3 main": v3}
  return out


def other_runs() -> dict:
  out = {}
  sv = {run for round_ in ROUNDS for arm in sv_run.arms(round_) for run in sv_table.runs_of(round_, arm)}
  for path in sorted((ROOT / "runs/full").glob("*/judging-newkeys/verdicts.csv")):
    run = path.parent.parent.name
    if run in sv:
      continue
    by: dict = {}
    for r in csv.DictReader(path.open()):
      if r["question"] in V2:
        by.setdefault(r["row"], {}).setdefault(r["question"], {})[r["judge"]] = sv_table.LETTER.get(r["verdict"], "?")
    for row, qs in by.items():
      out[f"{run}/{row}"] = cell([(q, j.get("claude", "?") + j.get("gpt", "?")) for q, j in qs.items()])
  return out


def full_run() -> dict:
  """The published memory-real-r1 run (79 questions): per row and set under keys-v3, and wcat against qmd paired."""
  unans = json.loads((ROOT / "unans.json").read_text())
  by: dict = {}
  for r in csv.DictReader((ROOT / "runs/full/full-run/judging-newkeys/verdicts.csv").open()):
    by.setdefault(r["row"], {}).setdefault(r["question"], {})[r["judge"]] = sv_table.LETTER.get(r["verdict"], "?")
  ok: dict = {}
  for row, qs in by.items():
    for q, j in qs.items():
      v = j.get("claude", "?") + j.get("gpt", "?")
      if q in MOVED:
        continue
      ok.setdefault(row, {})[q] = ok_v3(q, v) if q in V3 else v == "RR"
  sets = {"old30": "old", "held20": "held", "fresh15": "fresh"}
  out: dict = {"rows": {}}
  for row, qs in ok.items():
    cells = {name: [0, 0] for name in ("old", "held", "fresh", "unanswerable")}
    for q, good in qs.items():
      name = "unanswerable" if q in unans else sets[V3[q]["set"]]
      cells[name][0] += 1
      cells[name][1] += good
    out["rows"][row] = {"total": [sum(c[0] for c in cells.values()), sum(c[1] for c in cells.values())]} | cells
  w, m = ok["wcat-b"], ok["qmd-md"]
  out["paired"] = {"only wcat": sum(w[q] and not m[q] for q in w), "only qmd": sum(m[q] and not w[q] for q in w),
                   "both": sum(w[q] and m[q] for q in w), "neither": sum(not w[q] and not m[q] for q in w)}
  return out


def pages(label: str, qids: list[str]) -> dict:
  cells = []
  for q in qids:
    r = json.loads((idea6.OUT / label / f"{q}.json").read_text())
    cells.append(idea6.score_page(r["stdout"], {(row["chat"], row["msg"]) for row in RESOLVED[q]}))
  hit = [c for c in cells if c["state"] == "hit"]
  return {"questions": len(qids), "key on page": len(hit) + sum(c["state"] == "later" for c in cells),
          "key first": sum(c["place"] == 1 for c in hit), "key in top 10": sum(c["place"] <= 10 for c in hit)}


def replay() -> dict:
  plan = json.loads((idea6.OUT / "proof-a/plan.json").read_text())
  study = {f"{r['run']}/{r['q']}": r for r in json.loads((ROOT / "miss-study.json").read_text())}
  flipped = [sid for sid in plan if sid.split("/")[1] in EITHER and "R" in study.get(sid, {}).get("v", "")]
  moved = [sid for sid in plan if sid.split("/")[1] in MOVED]
  return {"sessions": len(plan), "on moved questions": len(moved), "now correct (H8/4 rule)": len(flipped),
          "still misses on the main set": len(plan) - len(moved) - len(flipped)}


def row_line(name: str, c: dict) -> str:
  return (f"| {name} | {c['sessions']} | {c['v2 correct']} | {c['widened correct']} | {c['main correct']} of "
          f"{c['main sessions']} | {c['moved sessions']} ({c['moved both correct']}) | {c['H8/4 changed']} | "
          f"{c['H8/4 no judge correct']} |")


HEAD = ("| {what} | sessions | correct, keys-v2 | correct, H8/4 widened only (same sessions) | correct, keys-v3 main | "
        "moved sessions (both correct) | changed by the H8/4 rule | H8/4 with no judge correct |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|")


def main() -> None:
  sr = skill_rounds()
  print(f"moved to underspecified: {sorted(MOVED)}\n")
  print(HEAD.format(what="round/arm"))
  for k, c in sr.items():
    if not k.endswith("/ranking"):
      print(row_line(k, c))
  print("\nbest-2 ranking (both correct, then either, then key in output, then fewer input tokens):")
  for k, c in sr.items():
    if k.endswith("/ranking"):
      print(f"- {k.split('/')[0]}: keys-v2 {' > '.join(c['keys-v2'])}; keys-v3 main {' > '.join(c['keys-v3 main'])}")
  orr = other_runs()
  print("\n" + HEAD.format(what="other judged run/row"))
  for k, c in orr.items():
    print(row_line(k, c))
  fr = full_run()
  print("\nfull run (memory-real-r1), keys-v3 main + unanswerable, correct / questions:")
  for row, c in fr["rows"].items():
    print(f"- {row}: {c['total'][1]} of {c['total'][0]}; " +
          ", ".join(f"{k} {c[k][1]} of {c[k][0]}" for k in ("old", "held", "fresh", "unanswerable")))
  print(f"- wcat against qmd, paired: {fr['paired']}")
  qids = sorted(V2)
  main_q = [q for q in qids if q not in MOVED]
  p = {f"{label}/{name}": pages(label, ids) for label in ("base65-page", "fix65-page")
       for name, ids in (("all 65", qids), ("main", main_q), ("underspecified", sorted(MOVED)))}
  print("\n| page pass / questions | questions | key on page | key first | key in top 10 |\n|---|---:|---:|---:|---:|")
  for k, v in p.items():
    print(f"| {k} | {v['questions']} | {v['key on page']} | {v['key first']} | {v['key in top 10']} |")
  rp = replay()
  print("\nreplay:", rp)
  (ROOT / "audit" / "rescore.json").write_text(json.dumps({"rounds": sr, "other": orr, "full run": fr, "pages": p,
                                                           "replay": rp}, indent=1))


if __name__ == "__main__":
  main()
