"""Skill-variant study (2026-12-13): judging and the per-arm table of a round. Ids, verdict letters and counts only.

  python3 -I sv_table.py judge <round>    judge.py on every finished run of the round not judged yet (keys-v2, both)
  python3 -I sv_table.py table <round> [--extra <round>:<arm>,…]   the per-arm table, per-question letters,
                                           adoption (adopt_count.py) and the ranking by the written best-2 rule

The best-2 rule (PILOT): both judges correct, then either judge correct, then sessions whose output held a key
message, then lower total input.
"""
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count  # noqa: E402
import sv_run  # noqa: E402

LETTER = {"correct": "R", "partial": "P", "wrong": "W", "no_data": "N"}


def runs_of(round_: str, arm: str) -> list[str]:
  return [f"sv{round_}-{arm}-s{rep}" for rep in sv_run.reps(round_)]


def judge(round_: str) -> None:
  env = {**os.environ, "JUDGE_KEYS": "keys-v2.json", "JUDGE_DIR": "judging-newkeys"}
  for arm in sv_run.arms(round_):
    for run in runs_of(round_, arm):
      folder = ROOT / "runs/full" / run
      if not folder.exists() or (folder / "judging-newkeys/verdicts.csv").exists():
        continue
      done = subprocess.run([str(sv_run.PYTHON), "-I", str(Path(__file__).resolve().parent / "judge.py"), "full", run], cwd=ROOT, env=env,
                            capture_output=True, text=True)
      print(run, "exit", done.returncode, done.stdout.strip().splitlines()[-1:] if done.stdout else done.stderr[-300:],
            flush=True)


def verdicts(run: str) -> dict:
  path = ROOT / "runs/full" / run / "judging-newkeys/verdicts.csv"
  out: dict = {}
  if path.exists():
    for r in csv.DictReader(path.open()):
      out.setdefault(r["question"], {})[r["judge"]] = LETTER.get(r["verdict"], "?")
  return out


def arm_rows(round_: str, arm: str) -> list[dict]:
  rows = []
  questions = sv_run.questions(round_)
  for run in runs_of(round_, arm):
    v = verdicts(run)
    for q in questions:
      res = ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json"
      if not res.exists():
        continue
      r = json.loads(res.read_text())
      letters = v.get(q, {}).get("claude", "?") + v.get(q, {}).get("gpt", "?")
      adopt = adopt_count.session(run, q)
      rows.append({"run": run, "q": q, "v": letters, "input": r["usage"]["input_tokens"] or 0,
                   "calls": r["calls"]["counted"], "seconds": r["seconds"], "adopt": adopt})
  return rows


def hint_cell(rows: list[dict], feat: str) -> str:
  shown = [r for r in rows if r["adopt"]["features"][feat]]
  if not shown:
    return "0"
  used = sum(any(i["used"] for i in r["adopt"]["features"][feat]) for r in shown)
  noticed = sum(any(i["noticed"] for i in r["adopt"]["features"][feat]) for r in shown)
  return f"{len(shown)}/{noticed}/{used}"


def table(round_: str, extra: list[tuple[str, str]]) -> None:
  arms = [(round_, a) for a in sv_run.arms(round_)] + extra
  summary = []
  print("| arm | sessions | both correct | either correct | key in output | input total | input mean | mean calls |"
        " mean s | thread s/n/u | period s/n/u | later s/n/u | date: | --chat | windows |")
  print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---:|---:|---:|")
  per_q: dict = {}
  for rnd, arm in arms:
    rows = arm_rows(rnd, arm)
    n = len(rows)
    both = sum(r["v"] == "RR" for r in rows)
    either = sum("R" in r["v"] for r in rows)
    key = sum(r["adopt"]["moves"]["key_in_output"] for r in rows)
    total = sum(r["input"] for r in rows)
    mv = lambda k: sum(r["adopt"]["moves"][k] for r in rows)  # noqa: E731
    name = f"{arm}" if rnd == round_ else f"{arm} (round {rnd})"
    summary.append((name, both, either, key, total, n))
    print(f"| {name} | {n} | {both} | {either} | {key} | {total} | {total / max(1, n):.0f} | "
          f"{sum(r['calls'] for r in rows) / max(1, n):.1f} | {sum(r['seconds'] for r in rows) / max(1, n):.0f} | "
          f"{hint_cell(rows, 'thread')} | {hint_cell(rows, 'period')} | {hint_cell(rows, 'later')} | "
          f"{mv('date_queries')} | {mv('chat_flag')} | {mv('windows')} |")
    for r in rows:
      per_q.setdefault(r["q"], {}).setdefault(name, []).append(r["v"])
  print("\nper question (C/G letters, session 1 then 2):")
  for q, by in per_q.items():
    print(f"  {q}: " + "; ".join(f"{a} {' '.join(v)}" for a, v in by.items()))
  ranked = sorted(summary, key=lambda s: (-s[1], -s[2], -s[3], s[4]))
  print("\nranking (best-2 rule): " + " > ".join(f"{s[0]} ({s[1]}/{s[5]}, {s[2]}, {s[3]}, {s[4] / 1e6:.2f}M)"
                                                   for s in ranked))


if __name__ == "__main__":
  if sys.argv[1] == "judge":
    judge(sys.argv[2])
  else:
    extra = []
    if "--extra" in sys.argv:
      extra = [tuple(x.split(":")) for x in sys.argv[sys.argv.index("--extra") + 1].split(",")]
    table(sys.argv[2], extra)
