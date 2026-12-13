"""NEED-65 canary check (2026-12-13): did the switch reach the agent's sessions? For each arm of one question, the
first `wcat search all` call: its message refs as the session saw them, then the same command replayed in idea6's
jail (rerank prefix, models bound) with the switch off and on. Prints counts and booleans only.

  python3 -I canary_check.py <qid>

Pass: in each arm the session's refs equal the replay with that arm's setting, and the off and on replays differ.
"""
import gzip
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent.parent / "retrieval-lanes"))
sys.path.insert(0, str(HERE))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402
import pages  # noqa: E402

PREFIX = ROOT / "tools" / "wcat-fold-f710a2c-c016a8d-reused"
REF = re.compile(r"\bmsg:telegram/\d+/-?\d+/\d+")
GROUP = re.compile(r"^# ref: (msg:telegram/\d+/-?\d+)/", re.M)
ID = re.compile(r"^#(\d+) ", re.M)


def refs(out: str) -> list[str]:
  group = GROUP.search(out)
  if group:
    return [f"{group[1]}/{i}" for i in ID.findall(out)]
  return [m[0] for line in out.splitlines() if (m := REF.match(line))]


def first_search(arm: str, qid: str) -> tuple[str, str]:
  trial = ROOT / "runs/full" / f"rr-{arm}" / "trials/wcat-b" / qid
  with tempfile.TemporaryDirectory(prefix="rr-canary-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    for cmd, out in f1.calls(db):
      if "search all" in cmd:
        return cmd, out
  raise SystemExit(f"{arm}: no search all call")


def replay(cmd: str, switch: bool) -> str:
  name = f"rrcanary-{'on' if switch else 'off'}"
  idea6.BUILDS[name] = {"prefix": PREFIX, "bin": Path(str(PREFIX) + "-bin"),
                        "env": {"WIRECAT_EXPERIMENT_RERANK": "1"} if switch else {}}
  args = idea6.jail(name, False, ["/usr/bin/bash", "-c", cmd])
  extra = ["--ro-bind", str(pages.MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco",
           "--ro-bind", str(pages.RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{pages.RUNTIME.name}"]
  for engine in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(pages.ENGINES / engine), f"{idea6.INSIDE_MODELS}/../engines/{engine}"]
  i = args.index("--chdir")
  return subprocess.run([*args[:i], *extra, *args[i:]], capture_output=True, text=True, timeout=600).stdout


def main() -> None:
  qid = sys.argv[1]
  verdict = True
  for arm in ("off", "on"):
    cmd, out = first_search(arm, qid)
    seen = refs(out)
    off, on = refs(replay(cmd, False)), refs(replay(cmd, True))
    matches = seen == (on if arm == "on" else off)
    print(f"{arm}: session refs {len(seen)}; replay off {len(off)}, on {len(on)}; off and on replays differ "
          f"{off != on}; session equals its own arm's replay {matches}; equals the other arm's {seen == (off if arm == 'on' else on)}")
    verdict &= matches and off != on
  print("PASS" if verdict else "FAIL")


if __name__ == "__main__":
  main()
