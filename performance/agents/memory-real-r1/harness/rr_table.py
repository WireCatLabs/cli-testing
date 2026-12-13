"""NEED-65 A table (2026-12-13): the reranker A/B (rr-off vs rr-on) per question and in total, from result.json, the
judges' verdicts (judging-newkeys, keys-v2) and the transcripts. Prints counts, verdict letters and call numbers only,
never an answer or a message.

  python3 -I rr_table.py

Per arm: both judges correct, either judge correct, input, counted calls, seconds; the first call whose output held a
key message (idea6's hit lines, the grouped one-chat page, `messages show` lines) and whether call 1's page held it.
"""
import csv
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
from math import comb
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "retrieval-lanes"))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402

ARMS = ("off", "on")
LETTER = {"correct": "R", "partial": "P", "wrong": "W", "no_data": "N"}
GROUP = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)/", re.M)
SHOW_ID = re.compile(r"^#(\d+) ", re.M)
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())


def verdicts(arm: str) -> dict:
  path = ROOT / "runs/full" / f"rr-{arm}" / "judging-newkeys" / "verdicts.csv"
  out: dict = {}
  if path.exists():
    for row in csv.DictReader(path.open()):
      out.setdefault(row["question"], {})[row["judge"]] = row["verdict"]
  return out


def first_search(arm: str, qid: str) -> int | None:
  trial = ROOT / "runs/full" / f"rr-{arm}" / "trials/wcat-b" / qid
  with tempfile.TemporaryDirectory(prefix="rr-table-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    return next((n for n, (cmd, _) in enumerate(f1.calls(db), 1) if "search all" in cmd), None)


def key_calls(arm: str, qid: str) -> list[int]:
  keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
  trial = ROOT / "runs/full" / f"rr-{arm}" / "trials/wcat-b" / qid
  found = []
  with tempfile.TemporaryDirectory(prefix="rr-table-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    for n, (cmd, out) in enumerate(f1.calls(db), 1):
      hits = {(m[1], m[2]) for line in out.splitlines() if (m := idea6.HIT.match(line) or idea6.LATER.match(line))}
      # `#<id>` lines belong to one chat: a grouped page's, or the chat `messages show` opened.
      chats = set(GROUP.findall(out))
      if "messages show" in cmd or "messages list" in cmd:
        chats |= set(re.findall(r"telegram/\d+/(-?\d+)", cmd))
      shown = {(c, i) for c in chats for i in SHOW_ID.findall(out)}
      if hits & keys or shown & keys:
        found.append(n)
  return found


def main() -> None:
  results = {arm: {} for arm in ARMS}
  for arm in ARMS:
    for result in (ROOT / "runs/full" / f"rr-{arm}" / "trials/wcat-b").glob("*/result.json"):
      if "." not in result.parent.name:
        results[arm][result.parent.name] = json.loads(result.read_text())
  qids = sorted(set(results["off"]) & set(results["on"]))
  judged = {arm: verdicts(arm) for arm in ARMS}
  print("| Q | off C/G | on C/G | off input | on input | off calls | on calls | off key at call | on key at call |")
  print("|---|---|---|---:|---:|---:|---:|---|---|")
  both = {arm: {} for arm in ARMS}
  either = {arm: 0 for arm in ARMS}
  first_page = {arm: 0 for arm in ARMS}
  for q in qids:
    cells = []
    for arm in ARMS:
      v = judged[arm].get(q, {})
      both[arm][q] = v.get("claude") == v.get("gpt") == "correct"
      either[arm] += "correct" in (v.get("claude"), v.get("gpt"))
      cells.append(LETTER.get(v.get("claude"), "?") + LETTER.get(v.get("gpt"), "?"))
    calls = {arm: key_calls(arm, q) for arm in ARMS}
    for arm in ARMS:
      first_page[arm] += first_search(arm, q) in calls[arm]
    r = {arm: results[arm][q] for arm in ARMS}
    print(f"| {q} | {cells[0]} | {cells[1]} | {r['off']['usage']['input_tokens'] / 1e3:.1f}k | "
          f"{r['on']['usage']['input_tokens'] / 1e3:.1f}k | {r['off']['calls']['counted']} | {r['on']['calls']['counted']} | "
          f"{calls['off'][0] if calls['off'] else 'never'} | {calls['on'][0] if calls['on'] else 'never'} |")
  print()
  n = len(qids)
  for arm in ARMS:
    inputs = [results[arm][q]["usage"]["input_tokens"] for q in qids]
    calls = [results[arm][q]["calls"]["counted"] for q in qids]
    secs = [results[arm][q]["seconds"] for q in qids]
    print(f"{arm}: questions {n}; both judges correct {sum(both[arm].values())}; either correct {either[arm]}; "
          f"key on the first search all page {first_page[arm]}; input {sum(inputs) / 1e6:.3f}M "
          f"(mean {sum(inputs) / n / 1e3:.1f}k); counted calls mean {sum(calls) / n:.2f}; seconds mean {sum(secs) / n:.0f}")
  gain = sum(both["on"][q] and not both["off"][q] for q in qids)
  loss = sum(both["off"][q] and not both["on"][q] for q in qids)
  k, m = min(gain, loss), gain + loss
  p = min(1.0, 2 * sum(comb(m, i) for i in range(k + 1)) / 2**m) if m else 1.0
  print(f"both-correct pairs: on gained {gain}, lost {loss}; McNemar exact two-sided p = {p:.3f}")


if __name__ == "__main__":
  main()
