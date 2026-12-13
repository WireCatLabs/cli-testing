"""Per question of one run's row: set, both judges' verdicts, input tokens (cached), memory calls, seconds; and the
stage-2 wcat-b values beside them. Question ids and totals only, never question or answer text.

  python3 -I fold_table.py <run name> <row> [qid,qid]      (run under runs/full; judging folder judging-newkeys)
  python3 -I fold_table.py stage2                          (every stage-2 wcat-b question)
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
STAGE2 = ROOT / "runs" / "full" / "full-run"
KEYS = json.loads((ROOT / "keys-v2.json").read_text()) | json.loads((ROOT / "unans.json").read_text())


def verdicts(run: Path, row: str) -> dict[tuple[str, str], str]:
  table = run / "judging-newkeys" / "verdicts.csv"
  if not table.exists():
    return {}
  return {(r["question"], r["judge"]): r["verdict"] for r in csv.DictReader(table.open()) if r["row"] == row}


def numbers(run: Path, row: str, qid: str) -> dict:
  result = run / "trials" / row / qid / "result.json"
  if not result.exists():
    return {}
  data = json.loads(result.read_text())
  usage = data.get("usage") or {}
  return {
    "in": usage.get("input_tokens"), "cached": usage.get("cache_read_tokens"),
    "calls": (data.get("calls") or {}).get("counted"), "s": data.get("seconds"), "outcome": data.get("outcome"),
  }


def short(verdict: str | None) -> str:
  return {"correct": "R", "wrong": "W", "partial": "P", "abstain": "A"}.get(verdict or "", (verdict or "-")[:4])


def main() -> None:
  if sys.argv[1] == "stage2":
    old = verdicts(STAGE2, "wcat-b")
    for qid in sorted({q for q, _ in old}, key=lambda q: (KEYS[q].get("set", ""), q)):
      n = numbers(STAGE2, "wcat-b", qid)
      print(f"{qid}\t{KEYS[qid].get('set')}\t{short(old.get((qid, 'claude')))}{short(old.get((qid, 'gpt')))}"
            f"\t{n.get('in')}\t{n.get('cached')}\t{n.get('calls')}\t{n.get('s')}")
    return
  run, row = ROOT / "runs" / "full" / sys.argv[1], sys.argv[2]
  qids = sys.argv[3].split(",") if len(sys.argv) > 3 else sorted(p.name for p in (run / "trials" / row).iterdir())
  new, old = verdicts(run, row), verdicts(STAGE2, "wcat-b")
  again = verdicts(run, "wcat-s2")
  print("qid\tset\tnew(c/g)\ts2-same-sheet\ts2-orig\tin\tcached\tcalls\ts\t|\ts2 in\tcalls\ts")
  total = {"in": 0, "cached": 0, "calls": 0, "s": 0.0, "n": 0}
  for qid in qids:
    n, o = numbers(run, row, qid), numbers(STAGE2, "wcat-b", qid)
    print(f"{qid}\t{KEYS[qid].get('set')}\t{short(new.get((qid, 'claude')))}{short(new.get((qid, 'gpt')))}"
          f"\t{short(again.get((qid, 'claude')))}{short(again.get((qid, 'gpt')))}"
          f"\t{short(old.get((qid, 'claude')))}{short(old.get((qid, 'gpt')))}"
          f"\t{n.get('in')}\t{n.get('cached')}\t{n.get('calls')}\t{n.get('s')}\t|\t{o.get('in')}\t{o.get('calls')}\t{o.get('s')}")
    if n.get("in") is not None:
      total["n"] += 1
      for k in ("in", "cached", "calls", "s"):
        total[k] += n.get(k) or 0
  if total["n"]:
    print(json.dumps({"sessions": total["n"], "input_total": total["in"], "input_avg": round(total["in"] / total["n"]),
                      "cached_share": round(total["cached"] / max(total["in"], 1), 2),
                      "calls_avg": round(total["calls"] / total["n"], 1), "seconds_avg": round(total["s"] / total["n"])}))


if __name__ == "__main__":
  main()
