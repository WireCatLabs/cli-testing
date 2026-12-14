"""W4 refinement rounds (x, y): per arm, per question type, and fresh vs reused sessions. Ids, letters and counts only.

  python3 -I w4_xtable.py [x|y]

A row comes from sv<round>-<arm>-s1, or, in a round that reuses (x), from the arm's batch session on that question.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count  # noqa: E402
import sv_run  # noqa: E402
import sv_table  # noqa: E402

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
TYPES = json.loads((ROOT / "w4-types.json").read_text())


def row(round_: str, arm: str, q: str) -> dict | None:
  old = sv_run.reused(arm, q) if sv_run.REFINE[round_]["reuse"] else None
  run = old or f"sv{round_}-{arm}-s1"
  res = ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json"
  if not res.exists():
    return None
  v = sv_table.verdicts(run).get(q, {})
  moves = adopt_count.session(run, q)["moves"]
  return {"q": q, "run": run, "reused": bool(old), "v": v.get("claude", "?") + v.get("gpt", "?"),
          "input": json.loads(res.read_text())["usage"]["input_tokens"] or 0, "opened": moves["key_chat_read"],
          "opens": moves["opens"], "dates": moves["date_queries"], "searches": moves["searches"]}


def cell(rs: list[dict]) -> str:
  if not rs:
    return "–"
  op = [r["opened"] for r in rs if r["opened"] is not None]
  return (f"{sum(r['v'] == 'RR' for r in rs)}/{len(rs)} · opened {sum(op)}/{len(op)} · "
          f"{sum(r['input'] for r in rs) / max(1, len(rs)) / 1000:.0f}k")


def main() -> None:
  round_ = sys.argv[1] if len(sys.argv) > 1 else "x"
  arms = list(sv_run.arms(round_))
  qs = sv_run.questions(round_)
  rows = {a: [r for q in qs if (r := row(round_, a, q))] for a in arms}
  print("| arm | both judges correct | either judge correct | answer's chat opened | input total | input mean |"
        " mean opens | date searches |")
  print("|---|---:|---:|---:|---:|---:|---:|---:|")
  for a, rs in rows.items():
    op = [r["opened"] for r in rs if r["opened"] is not None]
    total = sum(r["input"] for r in rs)
    print(f"| {a} | {sum(r['v'] == 'RR' for r in rs)} of {len(rs)} | {sum('R' in r['v'] for r in rs)} of {len(rs)} | "
          f"{sum(op)} of {len(op)} | {total} | {total / max(1, len(rs)):.0f} | "
          f"{sum(r['opens'] for r in rs) / max(1, len(rs)):.1f} | {sum(r['dates'] for r in rs)} |")
  print("\nper type (both correct/sessions · answer's chat opened · input mean):")
  print("| type | " + " | ".join(arms) + " |")
  print("|---|" + "---|" * len(arms))
  for t in "abcde":
    print(f"| {t} | " + " | ".join(cell([r for r in rows[a] if TYPES[r['q']] == t]) for a in arms) + " |")
  if sv_run.REFINE[round_]["reuse"]:
    reused_qs = {r["q"] for a in arms for r in rows[a] if r["reused"]}
    print("\nfresh questions (every arm new) vs questions with reused rows:")
    print("| group | " + " | ".join(arms) + " |")
    print("|---|" + "---|" * len(arms))
    for name, keep in (("fresh", lambda q: q not in reused_qs), ("with reused rows", lambda q: q in reused_qs)):
      print(f"| {name} | " + " | ".join(cell([r for r in rows[a] if keep(r['q'])]) for a in arms) + " |")
  print("\nper question (type, C/G letters): " + "; ".join(
    f"{q} {TYPES[q]}: " + " ".join(f"{a} {next((r['v'] for r in rows[a] if r['q'] == q), '--')}" for a in arms)
    for q in qs))
  spent = sum(r["input"] for a in arms for r in rows[a] if not r["reused"])
  print(f"\nnew sessions' input: {spent}")


if __name__ == "__main__":
  main()
