"""Question audit: the second opinion's sample, and the tally of both opinions.

  python3 -I audit_sample.py mine               audit/mine-*.md → audit/audit-mine.json
  python3 -I audit_sample.py sample <dir>       copies the sample's input files to <dir> (outside the run folder, so
                                                the second reader cannot see my verdicts); prints the ids
  python3 -I audit_sample.py tally              audit-mine.json + audit/second-*.md → audit/audit.json, counts per set

The sample: every question I flagged, every one I marked borderline, and 10 more unflagged ones drawn with a fixed
seed (H8 is left out: the owner ruled on it). The ids are shuffled with the same seed, so the order says nothing.
"""
import collections
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIT = ROOT / "audit"
ROW = re.compile(r"^\| (\S+) \| (not|flag) \| (.*) \|$")
SEED = "question-audit-2026-12-15"


def rows(pattern: str) -> dict:
  out = {}
  for path in sorted(AUDIT.glob(pattern)):
    for line in path.read_text().splitlines():
      if m := ROW.match(line.strip()):
        out[m[1]] = {"verdict": m[2], "reason": m[3]}
  return out


def mine() -> dict:
  keys = json.loads((ROOT / "keys-v2.json").read_text())
  out = {q: v | {"set": keys[q]["set"]} for q, v in rows("mine-*.md").items()}
  assert set(out) == set(keys), set(keys) ^ set(out)
  (AUDIT / "audit-mine.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
  print(collections.Counter((v["set"], v["verdict"]) for v in out.values()))
  return out


def sample() -> list[str]:
  verdicts = json.loads((AUDIT / "audit-mine.json").read_text())
  flagged = [q for q, v in verdicts.items() if v["verdict"] == "flag"]
  borderline = [q for q, v in verdicts.items() if v["verdict"] == "not" and "Borderline" in v["reason"]]
  rest = sorted(q for q, v in verdicts.items() if q not in flagged + borderline + ["H8"])
  rng = random.Random(SEED)
  picked = flagged + borderline + rng.sample(rest, 10)
  rng.shuffle(picked)
  return picked


def main() -> None:
  if sys.argv[1] == "mine":
    mine()
  elif sys.argv[1] == "sample":
    target = Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=False)
    ids = sample()
    for n, q in enumerate(ids, 1):
      shutil.copy(AUDIT / "input" / f"{q}.md", target / f"{n:02d}-{q}.md")
    print(",".join(ids))
  elif sys.argv[1] == "tally":
    first = json.loads((AUDIT / "audit-mine.json").read_text())
    second = rows("second-*.md")
    both = {}
    for q, v in first.items():
      s = second.get(q)
      state = ("agree" if s and s["verdict"] == v["verdict"] else "disagree") if s else "not sampled"
      both[q] = {"set": v["set"], "mine": v["verdict"], "mine_reason": v["reason"],
                 "second": s["verdict"] if s else None, "second_reason": s["reason"] if s else None, "state": state}
    (AUDIT / "audit.json").write_text(json.dumps(both, ensure_ascii=False, indent=1))
    counts = collections.Counter((v["set"], v["mine"], v["second"], v["state"]) for v in both.values())
    for k in sorted(counts, key=str):
      print(k, counts[k])


if __name__ == "__main__":
  main()
