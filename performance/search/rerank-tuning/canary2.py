"""NEED-71 canary check (2026-12-13): did each arm's variables reach its agent session? For each named run of one
question, the session's first `wcat search all` call: its message refs as the session saw them, then the same
command replayed in idea6's jail (the same prefix, models bound, no network) with the switch off and with that run's
variables. Prints counts and booleans only.

  python3 -I canary2.py <qid> keep3-1,carry-1

Pass: each session equals the replay with its own variables, and that replay differs from the switch-off replay.
"""
import gzip
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402
import pages  # noqa: E402
import rr2_run  # noqa: E402

REF = re.compile(r"\bmsg:telegram/\d+/-?\d+/\d+")
GROUP = re.compile(r"^# ref: (msg:telegram/\d+/-?\d+)/", re.M)
ID = re.compile(r"^#(\d+) ", re.M)


def refs(out: str) -> list[str]:
  group = GROUP.search(out)
  if group:
    return [f"{group[1]}/{i}" for i in ID.findall(out)]
  return [m[0] for line in out.splitlines() if (m := REF.match(line))]


def first_search(run: str, qid: str) -> str:
  trial = ROOT / "runs/full" / f"rr2-{run}" / "trials/wcat-b" / qid
  with tempfile.TemporaryDirectory(prefix="rr2-canary-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    for cmd, out in f1.calls(db):
      if "search all" in cmd:
        return cmd, out
  raise SystemExit(f"{run}: no search all call")


def replay(cmd: str, env: dict) -> str:
  name = "rr2canary"
  idea6.BUILDS[name] = {"prefix": rr2_run.PREFIX, "bin": Path(str(rr2_run.PREFIX) + "-bin"), "env": env}
  args = idea6.jail(name, False, ["/usr/bin/bash", "-c", cmd])
  extra = ["--ro-bind", str(pages.MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco",
           "--ro-bind", str(pages.RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{pages.RUNTIME.name}"]
  for engine in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(pages.ENGINES / engine), f"{idea6.INSIDE_MODELS}/../engines/{engine}"]
  i = args.index("--chdir")
  return subprocess.run([*args[:i], *extra, *args[i:]], capture_output=True, text=True, timeout=600).stdout


def main() -> None:
  qid, runs = sys.argv[1], sys.argv[2].split(",")
  verdict = True
  for run in runs:
    cmd, out = first_search(run, qid)
    seen = refs(out)
    own, off = refs(replay(cmd, rr2_run.RUNS[run])), refs(replay(cmd, {}))
    ok = seen == own and (own != off or not rr2_run.RUNS[run])
    print(f"{run}: session refs {len(seen)}; own replay {len(own)}, off replay {len(off)}; session equals own replay "
          f"{seen == own}; own differs from off {own != off}; variables {json.dumps(sorted(rr2_run.RUNS[run]))}")
    verdict &= ok
  print("PASS" if verdict else "FAIL")


if __name__ == "__main__":
  main()
