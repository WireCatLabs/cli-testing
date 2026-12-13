"""Runs inside the jail: each saved stage-2 `search all` query once with --compact, as the agent read it; per query the
exit, seconds, characters and lines, and the output kept privately in /out/<label>/."""
import json
import subprocess
import sys
import time
from pathlib import Path

label = sys.argv[1]
out = Path("/out") / label
queries = json.loads(Path("/out/queries.json").read_text())
version = subprocess.run(["wcat", "--version"], capture_output=True, text=True, timeout=120)
(out / "version.txt").write_text(version.stdout + version.stderr[-500:])
for q in queries:
  target = out / f"{q['idx']}.json"
  if target.exists():
    continue
  started = time.time()
  try:
    proc = subprocess.run(["wcat", "search", "all", q["query"], *q["extra"], "--compact"], capture_output=True,
                          text=True, timeout=180)
    code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
  except subprocess.TimeoutExpired:
    code, stdout, stderr = "timeout", "", ""
  seconds = round(time.time() - started, 2)
  target.write_text(json.dumps({"exit": code, "seconds": seconds, "chars": len(stdout), "lines": stdout.count("\n"),
                                "folds": stdout.count("more hits from this chat"), "stdout": stdout,
                                "stderr": stderr[-1500:]}, ensure_ascii=False))
  print(q["idx"], code, seconds, len(stdout), flush=True)
