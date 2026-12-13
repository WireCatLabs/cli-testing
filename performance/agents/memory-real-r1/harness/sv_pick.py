"""Skill-variant study (2026-12-13): the question set by the rule written in PILOT.md before the run, then the cost
cut. Reads the released 3.14.1 page pass (reviews/idea6/svrel-page) and the earlier sessions' verdicts and input.
Writes sv-picks.json (ids, numbers); prints ids and counts only, never question or message text.

  python3 -I sv_pick.py
"""
import csv
import json
import os
import re
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
PAGES = ROOT / "reviews/idea6/svrel-page"
KEYS = json.loads((ROOT / "reviews/idea6/keys-resolved.json").read_text())
PRIOR = ["full-r2a", "full-r2b", "p1-r1", "adopt-a1", "adopt-a2", "adopt-b1", "adopt-b2", "rr-off", "rr-on"]
OUT = ROOT / "sv-picks.json"
CAP = 4_000_000
# Σ arm factors of round 1 (sv-arms.json "1"): four at 1.2, V1 and V4 at 1.5.
FACTORS = 4 * 1.2 + 2 * 1.5
REPEATS = 2
THREAD = re.compile(r"^# next: \d+ hits from .+? lie within .*?: wcat messages show msg:telegram/\d+/(-?\d+)/\d+")
PERIOD = re.compile(r'^# next: ".+?" was read as ')
HIT = re.compile(r"^msg:telegram/\d+/(-?\d+)/\d+ · ")
GROUP = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)")


def page(qid: str) -> dict:
  out = json.loads((PAGES / f"{qid}.json").read_text()).get("stdout") or ""
  thread, period, chats = [], False, set()
  for line in out.splitlines():
    if m := THREAD.match(line):
      thread.append(m[1])
    if PERIOD.match(line):
      period = True
    if m := HIT.match(line) or GROUP.match(line):
      chats.add(m[1])
  return {"thread_chats": thread, "period": period, "chats": chats}


def prior() -> dict:
  sessions: dict[str, list[dict]] = {}
  for run in PRIOR:
    verdicts: dict[str, dict] = {}
    path = ROOT / "runs/full" / run / "judging-newkeys/verdicts.csv"
    for row in csv.DictReader(path.open()):
      if row["row"] == "wcat-b":
        verdicts.setdefault(row["question"], {})[row["judge"]] = row["verdict"]
    for q, v in verdicts.items():
      result = ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json"
      if not result.exists():
        continue
      used = json.loads(result.read_text())["usage"]["input_tokens"] or 0
      sessions.setdefault(q, []).append({"run": run, "rr": v.get("claude") == v.get("gpt") == "correct",
                                         "input": used})
  return sessions


def main() -> None:
  earlier = prior()
  rows = []
  for qid in sorted(KEYS):
    if not (PAGES / f"{qid}.json").exists() or qid not in earlier:
      continue
    p = page(qid)
    key_chats = {str(k["chat"]) for k in KEYS[qid]}
    s = earlier[qid]
    rows.append({
      "q": qid,
      "h": any(c in key_chats for c in p["thread_chats"]) or p["period"],
      "thread_on_key": any(c in key_chats for c in p["thread_chats"]),
      "period": p["period"],
      "key_chat_on_page": bool(key_chats & p["chats"]),
      "sessions": len(s),
      "miss_share": sum(not x["rr"] for x in s) / len(s),
      "mean_input": sum(x["input"] for x in s) / len(s),
    })
  order = lambda r: (-r["miss_share"], r["mean_input"])  # noqa: E731
  picked = sorted([r for r in rows if r["h"] and r["miss_share"] > 0], key=order)[:10]
  if len(picked) < 8:
    fill = sorted([r for r in rows if not r["h"] and r["miss_share"] > 0 and r["key_chat_on_page"]], key=order)
    picked += fill[: 8 - len(picked)]
  cut = []
  est = lambda rs: sum(r["mean_input"] for r in rs) * FACTORS * REPEATS  # noqa: E731
  while picked and est(picked) > CAP:
    drop = max(picked, key=lambda r: r["mean_input"])
    picked.remove(drop)
    cut.append(drop["q"])
  print(f"pool {len(rows)}; H {sum(r['h'] for r in rows)} (thread on a key chat {sum(r['thread_on_key'] for r in rows)},"
        f" period {sum(r['period'] for r in rows)}); H and M {sum(r['h'] and r['miss_share'] > 0 for r in rows)}")
  for r in picked:
    print(f"  {r['q']}: H thread={r['thread_on_key']} period={r['period']}, misses {r['miss_share']:.2f} of "
          f"{r['sessions']}, mean input {r['mean_input'] / 1000:.1f}k")
  print(f"cut for cost: {cut}; estimate {est(picked):.0f} for {len(picked)} questions")
  OUT.write_text(json.dumps({"questions": [r["q"] for r in picked], "cut": cut,
                             "mean_input": {r["q"]: r["mean_input"] for r in rows}, "rows": rows}, indent=1))


if __name__ == "__main__":
  main()
