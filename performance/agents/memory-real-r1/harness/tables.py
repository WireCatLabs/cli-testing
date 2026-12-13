"""Writes runs/full/full-run/tables.json: the scores (scores.py) and statistics (stats.py) of the full run, with a
provenance block (sha256 of the results, the verdicts with old and new keys, the counting scripts and the judge text)
and prints the stamp for a page. Run after scores.py and stats.py; counts only.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I tables.py
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
RUN = ROOT / "runs" / "full" / "full-run"
PY = ROOT / "wcatbench" / ".venv" / "bin" / "python"
KEYS = ROOT / "keys.json"
UNANS = ROOT / "unans.json"
OUT = RUN / "tables.json"
ROWS = ("wcat-b", "qmd-md", "ceiling")


def sha(*paths: Path) -> str:
  h = hashlib.sha256()
  for p in paths:
    h.update(p.read_bytes())
  return h.hexdigest()


def run(script: str) -> dict:
  return json.loads(subprocess.run([str(PY), "-I", str(HERE / script)], check=True, capture_output=True, text=True).stdout)


questions = [*json.loads(KEYS.read_text()), *json.loads(UNANS.read_text())]
results = [RUN / "trials" / r / q / "result.json" for r in ROWS for q in questions]
tables = {
  "scores": run("scores.py"),
  "stats": run("stats.py"),
  "provenance": {
    "harness_commit": subprocess.run(["git", "-C", str(ROOT / "wcatbench"), "rev-parse", "HEAD"], check=True,
                                     capture_output=True, text=True).stdout.strip(),
    "results_sha256": sha(*results),
    "verdicts_oldkeys_sha256": sha(RUN / "judging-oldkeys" / "verdicts.csv"),
    "verdicts_newkeys_sha256": sha(RUN / "judging-newkeys" / "verdicts.csv"),
    "counting_sha256": sha(HERE / "scores.py", HERE / "stats.py", HERE / "judge.py"),
    "judge_text_sha256": sha(ROOT / "judge.md"),
    "keys_sha256": sha(KEYS, UNANS),
    "keys_v2_sha256": sha(ROOT / "keys-v2.json", UNANS),
  },
}
body = json.dumps(tables, indent=1, sort_keys=True)
OUT.write_text(body)
OUT.chmod(0o600)
print(f"<!-- numbers: runs/full/full-run sha256:{hashlib.sha256(body.encode()).hexdigest()[:12]} (private run folder) -->")
