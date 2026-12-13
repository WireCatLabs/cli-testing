"""PERF-5 evidence: per-call time of memory calls, wcat-b against qmd-md, over the 79 full-run sessions. Prints the
distribution per row and per subcommand (the word after the tool name, letters only); no query text.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I call_times.py
"""
import json
import os
import re
import shlex
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs" / "full" / "full-run"
OUT = RUN / "call-times.json"
TOOLS = {"wcat-b": "wcat", "qmd-md": "qmd"}


def verb(command: str, tool: str) -> str:
  try:
    words = shlex.split(command)
  except ValueError:
    words = command.split()
  for i, w in enumerate(words):
    if w.endswith(tool) and i + 1 < len(words):
      nxt = words[i + 1]
      return nxt if re.fullmatch(r"[a-z][a-z-]{1,20}", nxt) else "other"
  return "other"


def summary(xs: list[float]) -> dict:
  xs = sorted(xs)
  q = lambda p: round(xs[min(len(xs) - 1, int(p * len(xs)))], 1)  # noqa: E731
  return {"calls": len(xs), "total_s": round(sum(xs)), "mean": round(statistics.mean(xs), 1), "p50": q(0.5),
          "p90": q(0.9), "p99": q(0.99), "max": round(xs[-1], 1), "over_10s": sum(x > 10 for x in xs),
          "over_30s": sum(x > 30 for x in xs)}


questions = [*json.loads((ROOT / "keys.json").read_text()), *json.loads((ROOT / "unans.json").read_text())]
out = {}
for row, tool in TOOLS.items():
  every, by_verb = [], defaultdict(list)
  for q in questions:
    r = json.loads((RUN / "trials" / row / q / "result.json").read_text())
    for c in r["per_call"]:
      if c.get("memory"):
        every.append(c["seconds"])
        by_verb[verb(c["command"], tool)].append(c["seconds"])
  out[row] = {"all": summary(every), "by_subcommand": {v: summary(xs) for v, xs in sorted(by_verb.items())}}
OUT.write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
