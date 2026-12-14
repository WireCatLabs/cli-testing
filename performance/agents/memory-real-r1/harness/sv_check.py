"""Skill-variant study: checks finished sessions saw their arm's skill and page. Per session: did the agent's
skill_view output hold the arm's marker sentence, and what hint lines its `search all` outputs held (footer,
inline, none). Ids and counts only.

  python3 -I sv_check.py <round> [<arm>,…]
"""
import gzip
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sv_run  # noqa: E402

# A sentence only that arm's SKILL.md holds (the control: one only 3.14.1's text holds).
MARKERS = json.loads((ROOT / "sv-markers.json").read_text())
FOOTER = re.compile(r"^# next: (?:\d+ hits from .+ lie within |\".+?\" was read as )", re.M)
INLINE = re.compile(r"^\s+(?:conversation: \d+ hits|period: \".+?\" was read as )", re.M)
# A missing or failing reranker never fails the search: it keeps the order and prints one note (cli-core #3964).
MODEL_NOTE = re.compile(r"mmarco|not downloaded|models download|rerank", re.I)


def outputs(trial: Path) -> list[tuple[str, str, str]]:
  with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    con = sqlite3.connect(db)
    pend, rows = [], []
    for role, tc, content in con.execute("select role, tool_calls, content from messages order by id"):
      if role == "assistant" and tc:
        pend += json.loads(tc)
      elif role == "tool":
        call = pend.pop(0) if pend else {}
        name = call.get("function", {}).get("name", "")
        try:
          args = json.loads(call["function"]["arguments"]).get("command", "")
        except Exception:
          args = ""
        try:
          out = json.loads(content).get("output", "") if name == "terminal" else content
        except Exception:
          out = content
        rows.append((name, args or "", out or ""))
    con.close()
  return rows


def main() -> None:
  round_ = sys.argv[1]
  arms = sys.argv[2].split(",") if len(sys.argv) > 2 else list(sv_run.arms(round_))
  for arm in arms:
    for rep in sv_run.reps(round_):
      base = ROOT / "runs/full" / f"sv{round_}-{arm}-s{rep}" / "trials/wcat-b"
      if not base.exists():
        continue
      for trial in sorted(p for p in base.iterdir() if "." not in p.name and (p / "transcript.db.gz").exists()):
        rows = outputs(trial)
        skill = [c for n, _, c in rows if n.startswith("skill")]
        searches = [c for n, a, c in rows if n == "terminal" and "search all" in a]
        print(f"{arm} s{rep} {trial.name}: skill read {len(skill)}, marker {any(MARKERS[arm] in c for c in skill)}; "
              f"searches {len(searches)}, footer hints {sum(len(FOOTER.findall(c)) for c in searches)}, "
              f"inline hints {sum(len(INLINE.findall(c)) for c in searches)}, "
              f"model notes {sum(bool(MODEL_NOTE.search(c)) for c in searches)}")


if __name__ == "__main__":
  main()
