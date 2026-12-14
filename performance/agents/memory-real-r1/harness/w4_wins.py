"""W4 refinement: where the NEVER texts (V2, W2, W4) win and lose against the control, by question type, from every
session so far. No model call; ids and counts only.

  python3 -I w4_wins.py

Tournament (3.14.1 build, 6 questions): control = sv1-C-s1/s2; NEVER = sv1-V2, sv2-V2, sv2-W2, sv2-W4 (2 each).
Batches (reranking build): control = svb1/svb2-C-s1; NEVER = svb1/svb2-W4-s1. Rates are within a build.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count  # noqa: E402
import sv_table  # noqa: E402

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
TYPES = json.loads((ROOT / "w4-types.json").read_text())
GROUPS = {
  "tournament": {"control": ["sv1-C-s1", "sv1-C-s2"],
                 "never": ["sv1-V2-s1", "sv1-V2-s2", "sv2-V2-s1", "sv2-V2-s2", "sv2-W2-s1", "sv2-W2-s2",
                           "sv2-W4-s1", "sv2-W4-s2"]},
  "batches": {"control": ["svb1-C-s1", "svb2-C-s1"], "never": ["svb1-W4-s1", "svb2-W4-s1"]},
}


def sessions(runs: list[str]) -> list[dict]:
  out = []
  for run in runs:
    v = sv_table.verdicts(run)
    for q, j in v.items():
      if not (ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json").exists():
        continue
      moves = adopt_count.session(run, q)["moves"]
      out.append({"q": q, "ok": j.get("claude") == "R" and j.get("gpt") == "R", "opened": moves["key_chat_read"],
                  "opens": moves["opens"], "searches": moves["searches"], "dates": moves["date_queries"]})
  return out


def main() -> None:
  for name, arms in GROUPS.items():
    print(f"\n## {name}")
    rows = {arm: sessions(runs) for arm, runs in arms.items()}
    print("| type | arm | sessions | both correct | answer's chat opened | mean opens | mean searches | date searches |")
    for t in "abcde":
      for arm, rs in rows.items():
        sel = [r for r in rs if TYPES[r["q"]] == t]
        if not sel:
          continue
        op = [r["opened"] for r in sel if r["opened"] is not None]
        print(f"| {t} | {arm} | {len(sel)} | {sum(r['ok'] for r in sel)} | {sum(op)} of {len(op)} | "
              f"{sum(r['opens'] for r in sel) / len(sel):.1f} | {sum(r['searches'] for r in sel) / len(sel):.1f} | "
              f"{sum(r['dates'] for r in sel)} |")
    per_q = {}
    for arm, rs in rows.items():
      for r in rs:
        per_q.setdefault(r["q"], {}).setdefault(arm, []).append(r["ok"])
    print("per question (type: control share, never share): " + "; ".join(
      f"{q} {TYPES[q]}: {sum(d.get('control', []))}/{len(d.get('control', []))} vs "
      f"{sum(d.get('never', []))}/{len(d.get('never', []))}" for q, d in sorted(per_q.items())))


if __name__ == "__main__":
  main()
