"""W4 against the control in batches (NEED-76, 2026-12-14): the fixed question order and each question's prior input.

  python3 -I w4_plan.py      writes w4-batches.json (prints ids and totals only)

The 65 keyed questions minus the 6 the tournament picked W4 on, shuffled with SEED; then the 14 unanswerable U*
questions, shuffled with the same seed, last (they cost the most). Batch n is the next BATCH questions. Prior input
is the mean wcat-b input of earlier full-store sessions (sv_pick.PRIOR), for the cost estimate only.
"""
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sv_pick  # noqa: E402

KEYS = ROOT / "keys-v2.json"
UNANS = ROOT / "unans.json"
PICKS = ROOT / "sv-picks.json"
OUT = ROOT / "w4-batches.json"
SEED = 20261214
BATCH = 10


def main() -> None:
  tainted = set(json.loads(PICKS.read_text())["questions"])
  keyed = sorted(q for q in json.loads(KEYS.read_text()) if q not in tainted)
  unans = sorted(json.loads(UNANS.read_text()))
  random.Random(SEED).shuffle(keyed)
  random.Random(SEED).shuffle(unans)
  order = keyed + unans
  batches = {f"b{i // BATCH + 1}": order[i:i + BATCH] for i in range(0, len(order), BATCH)}
  sessions = sv_pick.prior()
  fallback = sum(x["input"] for s in sessions.values() for x in s) / sum(len(s) for s in sessions.values())
  mean = {q: (sum(x["input"] for x in sessions[q]) / len(sessions[q])) if sessions.get(q) else fallback
          for q in order}
  OUT.write_text(json.dumps({"seed": SEED, "tainted": sorted(tainted), "batches": batches, "mean_input": mean,
                             "no_prior": [q for q in order if not sessions.get(q)]}, indent=1))
  for name, qs in batches.items():
    print(name, len(qs), f"{sum(mean[q] for q in qs) * 2 / 1e6:.2f}M at x1.0 for two arms")
  print(f"{len(keyed)} keyed + {len(unans)} unanswerable; no prior input: {len([q for q in order if not sessions.get(q)])}")


if __name__ == "__main__":
  main()
