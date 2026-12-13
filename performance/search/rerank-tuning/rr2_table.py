"""NEED-71 C table (2026-12-13): switch off vs "keep top 3" vs "carry cosines" per question and in total, from
result.json, the judges' verdicts (judging-newkeys, keys-v2) and the transcripts. Prints counts, verdict letters and
call numbers only, never an answer or a message.

  python3 -I rr2_table.py            totals; add `rows` for the per-question table (private)

Control: runs/full/rr-off (1 session, NEED-65 A) and, for N7 and H20, rr2-off-1/-2. Variant arms: rr2-<arm>-1/-2.
Per arm, over its sessions: both judges correct, either judge correct, the first search all page held a key, input,
counted calls, seconds. Per question: both-correct share per arm. McNemar on questions (an arm counts as right on a
question when most of its sessions there are both-correct; a tie counts half — reported as wins / losses only).
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rr_table  # noqa: E402
import rr2_run  # noqa: E402

QUESTIONS = rr2_run.BIG + rr2_run.NEW
ARMS = {
  "off": ["rr-off", "rr2-off-1", "rr2-off-2"],
  "keep3": ["rr2-keep3-1", "rr2-keep3-2"],
  "carry": ["rr2-carry-1", "rr2-carry-2"],
}


def verdicts(run: str) -> dict:
  path = ROOT / "runs/full" / run / "judging-newkeys" / "verdicts.csv"
  out: dict = {}
  if path.exists():
    for row in csv.DictReader(path.open()):
      out.setdefault(row["question"], {})[row["judge"]] = row["verdict"]
  return out


def sessions(arm: str) -> dict:
  out: dict = {}
  for run in ARMS[arm]:
    judged = verdicts(run)
    for qid in QUESTIONS:
      result = ROOT / "runs/full" / run / "trials/wcat-b" / qid / "result.json"
      if result.exists():
        r = json.loads(result.read_text())
        if r.get("outcome") == "completed":
          out.setdefault(qid, []).append((run, r, judged.get(qid, {})))
  return out


def key_on_first_page(run: str, qid: str) -> bool:
  """rr_table's two readers, pointed at this run's folder (they build runs/full/rr-<arm> themselves)."""
  arm = run.removeprefix("rr-")
  original = rr_table.ROOT
  link = ROOT / "tmp" / "rr2-table-root"
  if run.startswith("rr2-"):
    (link / "runs" / "full").mkdir(parents=True, exist_ok=True)
    (link / "tmp").mkdir(exist_ok=True)
    alias = link / "runs" / "full" / f"rr-{run}"
    if not alias.exists():
      alias.symlink_to(ROOT / "runs" / "full" / run)
    rr_table.ROOT, arm = link, run
  try:
    return rr_table.first_search(arm, qid) in rr_table.key_calls(arm, qid)
  finally:
    rr_table.ROOT = original


def main(rows: bool) -> None:
  data = {arm: sessions(arm) for arm in ARMS}
  per_q = {arm: {} for arm in ARMS}
  for arm, by_q in data.items():
    n = both = either = page = inputs = calls = secs = 0
    for qid, items in by_q.items():
      ok = 0
      for run, r, v in items:
        n += 1
        b = v.get("claude") == v.get("gpt") == "correct"
        ok += b
        both += b
        either += "correct" in (v.get("claude"), v.get("gpt"))
        page += key_on_first_page(run, qid)
        inputs += r["usage"]["input_tokens"]
        calls += r["calls"]["counted"]
        secs += r["seconds"]
      per_q[arm][qid] = ok / len(items)
    if n:
      print(f"{arm}: sessions {n} on {len(by_q)} questions; both judges correct {both}; either correct {either}; "
            f"key on the first search all page {page}; input {inputs / 1e6:.3f}M (mean {inputs / n / 1e3:.1f}k); "
            f"counted calls mean {calls / n:.2f}; seconds mean {secs / n:.0f}")
  for arm in ("keep3", "carry"):
    common = [q for q in QUESTIONS if q in per_q[arm] and q in per_q["off"]]
    better = [q for q in common if per_q[arm][q] > per_q["off"][q]]
    worse = [q for q in common if per_q[arm][q] < per_q["off"][q]]
    print(f"{arm} vs off on {len(common)} questions (both-correct share): better {len(better)}, worse {len(worse)}"
          + (f" — better {','.join(better)}; worse {','.join(worse)}" if rows else ""))
  if rows:
    print("| Q | " + " | ".join(ARMS) + " |")
    print("|---|" + "---|" * len(ARMS))
    for qid in QUESTIONS:
      cells = []
      for arm in ARMS:
        items = data[arm].get(qid, [])
        cells.append(" ".join(rr_table.LETTER.get(v.get("claude"), "?") + rr_table.LETTER.get(v.get("gpt"), "?")
                              for _, _, v in items) or "–")
      print(f"| {qid} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
  main(len(sys.argv) > 1 and sys.argv[1] == "rows")
