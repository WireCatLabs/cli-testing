"""Sanity checks of one wave of the full run: per row, sessions completed, leaks, memory calls counted, sessions with 0
memory calls, tokens against the pilot's estimate, judge agreement, and for every question no row answered right (by
both judges), how many of its key messages each row's tool output showed, by month. Totals go to stdout; the
per-question rows (ids, counts and months only, no text) go to a private file under the run.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I wave_check.py <wave 1|2|all>
"""
import csv
import gzip
import json
import os
import re
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs/full/full-run"
KEYS = ROOT / "keys.json"
UNANS = ROOT / "unans.json"
ROWS = ("wcat-b", "qmd-md", "ceiling")
WAVE_ONE = 20
ESTIMATE_INPUT = {"wcat-b": 68_000, "qmd-md": 170_000, "ceiling": 177_000}  # stage-2 pilot means per session
MADRID = ZoneInfo("Europe/Madrid")


def norm(text: str) -> str:
  return re.sub(r"\s+", " ", text).strip().lower()


def tool_text(trial: Path) -> str:
  packed = trial / "transcript.db.gz"
  if not packed.exists():
    return ""
  with tempfile.TemporaryDirectory(dir="/var/tmp") as scratch:
    db_path = Path(scratch) / "state.db"
    db_path.write_bytes(gzip.decompress(packed.read_bytes()))
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
      rows = db.execute("SELECT coalesce(content, '') FROM messages WHERE role = 'tool'").fetchall()
    finally:
      db.close()
  text = []
  for (content,) in rows:
    try:
      value = json.loads(content)
      text.append(str(value.get("output", content)) if isinstance(value, dict) else content)
    except json.JSONDecodeError:
      text.append(content)
  return norm("\n".join(text))


def seen(message: dict, text: str) -> bool:
  """A key message counts as seen when a 40-character piece of it (or all of it, if shorter) is in the tool output."""
  body = norm(message["text"])
  if not body:
    return False
  piece = body[:40] if len(body) <= 60 else body[len(body) // 2 - 20 : len(body) // 2 + 20]
  return piece in text


def main() -> None:
  wave = sys.argv[1]
  keys = json.loads(KEYS.read_text()) | json.loads(UNANS.read_text())
  every = list(keys)
  qids = {"1": every[:WAVE_ONE], "2": every[WAVE_ONE:], "all": every}[wave]
  per_row: dict[str, Counter] = defaultdict(Counter)
  tokens: dict[str, list[int]] = defaultdict(list)
  for row in ROWS:
    for qid in qids:
      file = RUN / "trials" / row / qid / "result.json"
      if not file.exists():
        per_row[row]["missing"] += 1
        continue
      r = json.loads(file.read_text())
      c = per_row[row]
      c["sessions"] += 1
      c["completed"] += r["outcome"] == "completed"
      c["leaks"] += bool(r.get("leaks"))
      c["leaks_counted_by_owner"] += bool(r.get("leaks")) and bool(r.get("counted_by_owner"))
      c["invalid_not_counted"] += not r.get("valid") and not r.get("counted_by_owner")
      c["calls_log"] += bool(r.get("calls_log"))
      c["unmatched_shim"] += r["calls"].get("unmatched_shim", 0)
      c["memory_calls"] += r["calls"]["counted"]
      c["zero_memory"] += r["calls"]["counted"] == 0
      c["turns_capped"] += bool(r.get("turns_capped"))
      c["seconds"] += round(r["seconds"])
      c["output_tokens"] += r["usage"]["output_tokens"]
      tokens[row].append(r["usage"]["input_tokens"])
  verdicts = list(csv.DictReader((RUN / "judging" / "verdicts.csv").open()))
  verdicts = [v for v in verdicts if v["question"] in qids]
  by = {(v["judge"], v["question"], v["row"]): v["verdict"] for v in verdicts}
  agree = Counter()
  for qid in qids:
    for row in ROWS:
      a, b = by.get(("claude", qid, row)), by.get(("gpt", qid, row))
      if a and b:
        agree["pairs"] += 1
        agree["same_verdict"] += a == b
        agree["same_correctness"] += (a == "correct") == (b == "correct")
        per_row[row]["both_correct"] += a == b == "correct"
        per_row[row]["split"] += (a == "correct") != (b == "correct")
  hard, private = [], []
  for qid in qids:
    if any(by.get(("claude", qid, r)) == by.get(("gpt", qid, r)) == "correct" for r in ROWS):
      continue
    item = keys[qid]
    messages = item.get("messages", [])
    texts = {row: tool_text(RUN / "trials" / row / qid) for row in ROWS}
    months = []
    for m in messages:
      month = datetime.fromtimestamp(m["sent_at_ms"] / 1000, MADRID).strftime("%Y-%m")
      months.append({"month": month, "seen_by": [row for row in ROWS if seen(m, texts[row])]})
    never = sum(1 for m in months if not m["seen_by"])
    hard.append({"question": qid, "set": item.get("set", "keys"), "key_messages": len(messages),
                 "seen_by_no_row": never})
    private.append({"question": qid, "verdicts": {r: [by.get(("claude", qid, r)), by.get(("gpt", qid, r))] for r in ROWS},
                    "key_messages": months})
  out = RUN / f"wave-{wave}-check.json"
  out.write_text(json.dumps({"hard_questions": private}, indent=1))
  out.chmod(0o600)
  summary = {
    "wave": wave, "questions": len(qids),
    "rows": {row: dict(per_row[row]) | {
      "input_tokens_mean": round(sum(tokens[row]) / len(tokens[row])) if tokens[row] else 0,
      "input_tokens_estimate": ESTIMATE_INPUT[row], "input_tokens_total": sum(tokens[row])} for row in ROWS},
    "judges": dict(agree), "no_row_correct": hard, "private_detail": str(out),
  }
  print(json.dumps(summary, indent=1))


main()
