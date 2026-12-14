"""On/off timing pairs in one jail (NEED-77, 2026-12-14): see paired_inner.py.

  RR_PREFIX=<prefix> python3 -I paired2.py run <label> <width> <reps> <qid,qid…> [env json]
  python3 -I paired2.py sum <label> [<label>…]

`sum` prints, per label: calls, the median and mean of the per-question on − off difference, both medians, and how
many "on" calls were scored by the reranker or skipped (and why), from stderr and the JSON envelope.
"""
import json
import os
import statistics as st
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402

HERE = Path("/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr2")
OUT = HERE / "out"
STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
MMARCO = STATE / "models/text/mmarco"
ENGINES = STATE / "engines"
RUNTIME = STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"
idea6.OUT = OUT


def run(label: str, width: str, reps: str, qids: str, env_json: str) -> int:
  prefix = ROOT / "tools" / os.environ["RR_PREFIX"]
  idea6.BUILDS[label] = {"prefix": prefix, "bin": prefix / "node_modules/.bin", "env": json.loads(env_json)}
  inner = ["/usr/bin/python3", "-I", "/opt/rr2/paired_inner.py", label, width, reps,
           json.dumps(idea6.PAGE, ensure_ascii=False), json.dumps([*idea6.PAGE, "--no-rerank"], ensure_ascii=False),
           qids]
  args = idea6.jail(label, False, inner)
  extra = ["--ro-bind", str(HERE / "paired_inner.py"), "/opt/rr2/paired_inner.py",
           "--ro-bind", str(MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco",
           "--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
  for name in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  i = args.index("--chdir")
  return subprocess.run([*args[:i], *extra, *args[i:]]).returncode


def rerank_of(row: dict) -> str:
  for line in row["stderr"].splitlines():
    if line.startswith("messages not reranked:"):
      return "skipped: " + line.split(":", 1)[1].split(" — ")[0].strip()
  # --compact tells only a skip, on stderr.
  return "no skip note"


def summary(label: str) -> None:
  rows = [json.loads(line) for line in (OUT / label / "rows.jsonl").read_text().splitlines()]
  by = {(r["qid"], r["rep"], r["arm"]): r for r in rows}
  diffs, ons, offs = [], [], []
  for (qid, rep, arm), row in by.items():
    if arm == "on" and (qid, rep, "off") in by:
      off = by[(qid, rep, "off")]["seconds"]
      diffs.append(row["seconds"] - off)
      ons.append(row["seconds"])
      offs.append(off)
  told: dict[str, int] = {}
  for row in rows:
    if row["arm"] == "on":
      told[rerank_of(row)] = told.get(rerank_of(row), 0) + 1
  print(json.dumps({"label": label, "pairs": len(diffs), "median_extra_s": round(st.median(diffs), 2),
                    "mean_extra_s": round(st.mean(diffs), 2), "median_on_s": round(st.median(ons), 2),
                    "median_off_s": round(st.median(offs), 2), "exits": sorted({r["exit"] for r in rows}),
                    "rerank": told}))


if __name__ == "__main__":
  if sys.argv[1] == "run":
    sys.exit(run(*sys.argv[2:6], sys.argv[6] if len(sys.argv) > 6 else "{}"))
  for name in sys.argv[2:]:
    summary(name)
