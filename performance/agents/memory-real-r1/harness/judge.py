"""Blind judging of one run: a sheet per question with the key (key note + key messages) and every row's answer under
a random letter, masked with round 2's masks plus qmd's name; two judges (Claude through `claude -p` with no settings,
skills or tools; GPT through the pinned Codex, read-only) with the frozen judge.md. Writes, privately, under the run:
judging/sheets/<qid>.json, judging/letters.json (letter -> row), judging/<judge>/<qid>.json, judging/verdicts.csv.
Prints totals per row only.

  .venv/bin/python -I judge.py <slice> <run name>
"""
import csv
import hashlib
import json
import os
import random
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
from wcatbench.pipeline import memory_r2_judge as judge  # noqa: E402

# NEED-28 A re-judge: JUDGE_KEYS=keys-v2.json JUDGE_DIR=judging-newkeys; unset, the original keys and folder.
KEYS = ROOT / os.environ.get("JUDGE_KEYS", "keys.json")
JUDGE_DIR = os.environ.get("JUDGE_DIR", "judging")
UNANS = ROOT / "unans.json"
JUDGE_TEXT = Path(__file__).resolve().parent / "judge.md"
JUDGE_SHA256 = "see PILOT.md"
OLD_KEY = Path(os.environ["WCAT_EXPERIMENT_B_DIR"]) / "r3/key.md"
MADRID = ZoneInfo("Europe/Madrid")
QMD = re.compile(r"(?i)(?<![\w-])qmd(?![\w-])|result\.json|DataExport|Telegram Desktop")


def masked(text: str) -> str:
  return QMD.sub(judge.MASK, judge.masked(text))


def key_note(qid: str, item: dict | None = None) -> str:
  """For the old 30's numbered items, the Answer, Wrong detail and Scoring lines of round 3's written key, then the
  key fix's addendum (keys-v2.json `scoring_addendum`) when the blind audit added messages. A Checklist block is shown
  too: K6's and K13's Scoring lines count its points, and without it the judges saw "points found out of 6" with no
  list (FIND-7, 2026-12-09). `key_override` (owner's rulings, written by key_fix.py) replaces or adds a line by name."""
  lines: dict[str, str] = {}
  if qid.isdigit():
    text = OLD_KEY.read_text()
    match = re.search(rf"^### K{qid}\n(.*?)(?=^### K|\Z)", text, re.M | re.S)
    if match:
      keep = re.findall(r"^- \*\*(Answer|Wrong detail|Checklist|Scoring)(:\*\*|:)(.*?)(?=^- \*\*|\Z)", match[1],
                        re.M | re.S)
      lines = {name: " ".join((body.replace("**", "", 1) if name == "Checklist" else body).split())
               for name, _, body in keep}
  lines |= (item or {}).get("key_override", {})
  note = "\n".join(f"{name}: {body}" for name, body in lines.items())
  return "\n".join(part for part in (note, (item or {}).get("scoring_addendum", "")) if part)


def main() -> None:
  slice_, name = sys.argv[1], sys.argv[2]
  run = ROOT / "runs" / slice_ / name
  keys = json.loads(KEYS.read_text()) | json.loads(UNANS.read_text())
  trials = run / "trials"
  # Only question folders: a quota switch leaves `<qid>.codex-split-<time>` beside them (fallback.py).
  found = sorted({p.name for row in trials.iterdir() for p in row.iterdir()
                  if p.name in keys and (p / "result.json").exists()})
  # The full run names what it expects (go_full.py): every question × every row. Without them, every question and row
  # that has a result. A missing arm stops judging before anything is written (reviews 5 and 6, FIND-6 and FIND-7).
  qids = sys.argv[3].split(",") if len(sys.argv) > 3 else found
  rows = sys.argv[4].split(",") if len(sys.argv) > 4 else sorted(p.name for p in trials.iterdir() if p.is_dir())
  gaps = [f"{row}/{qid}" for qid in qids for row in rows if not (trials / row / qid / "result.json").exists()]
  if gaps:
    print(json.dumps({"stopped": "a question lacks a row's result; finish the sessions first", "missing": len(gaps)}))
    sys.exit(2)
  out = run / JUDGE_DIR
  (out / "sheets").mkdir(parents=True, exist_ok=True)
  out.chmod(0o700)
  letters: dict[str, dict[str, str]] = {}
  # Letters drawn earlier are kept: they depend on which questions a call judged, and the saved verdicts use them (a
  # 79-question re-tally after two wave calls drew new ones, 2026-12-09; letters_restore.py rebuilt the file).
  saved = json.loads((out / "letters.json").read_text()) if (out / "letters.json").exists() else {}
  rng = random.Random(f"{slice_}/{name}")
  sheets = []
  agents: dict[tuple[str, str], str] = {}
  for qid in qids:
    answers = []
    for row in sorted(trials / r for r in rows):  # only the rows checked complete above (review 7 FIND-8)
      result_file = row / qid / "result.json"
      result = json.loads(result_file.read_text())
      agents[(qid, row.name)] = f"{result.get('provider', '?')}/{result.get('model', '?')}"
      letter = f"{rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{rng.randrange(100, 1000)}"
      while letter in letters.get(qid, {}):
        letter = f"{rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{rng.randrange(100, 1000)}"
      if qid in saved:
        letter = {r: lt for lt, r in saved[qid].items()}[row.name]
      letters.setdefault(qid, {})[letter] = row.name
      answers.append({"letter": letter, "text": masked(result.get("answer") or "")})
    rng.shuffle(answers)
    item = keys[qid]
    sheet = {
      "question": qid,
      "asked": item["question"],
      "key_note": key_note(qid, item),
      "key_messages": [
        {"chat": m["chat_title"], "date": datetime.fromtimestamp(m["sent_at_ms"] / 1000, MADRID).date().isoformat(),
         "sender": m["sender"], "text": m["text"]}
        for m in item["messages"]
      ],
      "answers": answers,
    }
    if item.get("set") == "unans":
      sheet["no_answer"] = item["no_answer"]
      sheet["trap_messages"] = [
        {"chat": m["chat_title"], "date": datetime.fromtimestamp(m["sent_at_ms"] / 1000, MADRID).date().isoformat(),
         "sender": m["sender"], "text": m["text"]}
        for m in item["traps"]
      ]
    (out / "sheets" / f"{qid}.json").write_text(json.dumps(sheet, ensure_ascii=False, indent=1))
    sheets.append(sheet)
  (out / "letters.json").write_text(json.dumps(saved | letters, indent=1))
  frozen = hashlib.sha256(JUDGE_TEXT.read_bytes()).hexdigest()
  verdicts = []
  missing = []
  for judge_name, fn in (("claude", judge.claude_judge), ("gpt", judge.gpt_judge)):
    (out / judge_name).mkdir(exist_ok=True)
    for sheet in sheets:
      target = out / judge_name / f"{sheet['question']}.json"
      if not target.exists():
        try:
          reply = fn(sheet, judge_text=JUDGE_TEXT)
        except judge.Blocked as refusal:
          if judge_name != "gpt":
            raise
          # Codex quota: the Claude verdicts stand; no totals until a rerun of this script fills the GPT gaps.
          print(json.dumps({"gpt_judge_missing": sheet["question"], "reason": str(refusal)[:120]}), flush=True)
          missing.append(sheet["question"])
          continue
        target.write_text(json.dumps(reply | {"judge_text_sha256": frozen}, ensure_ascii=False, indent=1))
      reply = json.loads(target.read_text())
      for v in reply["verdicts"]:
        row = letters[sheet["question"]][v["letter"]]
        verdicts.append({"judge": judge_name, "question": sheet["question"], "row": row,
                         "agent": agents[(sheet["question"], row)], "verdict": v["verdict"],
                         "source_ok": v.get("source_ok")})
  if missing:
    print(json.dumps({"stopped": "GPT verdicts missing; run judge.py again when Codex has quota", "sheets": len(missing)}))
    sys.exit(2)
  with (out / "verdicts.csv").open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=["judge", "question", "row", "agent", "verdict", "source_ok"])
    writer.writeheader()
    writer.writerows(verdicts)
  # Totals per row and per answering agent: after a quota switch a row has Codex and Claude sessions (owner's rule).
  totals: dict[str, dict[str, int]] = {}
  by = {(v["judge"], v["question"], v["row"]): v["verdict"] for v in verdicts}
  for (_, qid, row) in {(None, v["question"], v["row"]) for v in verdicts}:
    both = by.get(("claude", qid, row)) == by.get(("gpt", qid, row)) == "correct"
    split = (by.get(("claude", qid, row)) == "correct") != (by.get(("gpt", qid, row)) == "correct")
    t = totals.setdefault(f"{row} ({agents[(qid, row)]})", {"sessions": 0, "both_correct": 0, "split": 0})
    t["sessions"] += 1
    t["both_correct"] += both
    t["split"] += split
  print(json.dumps({"judge_text_sha256": frozen, "totals": totals}, indent=1))


main()
