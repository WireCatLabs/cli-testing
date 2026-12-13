"""Skill-variant study (2026-12-13): makes each arm's session home before any paid session, so parallel sessions never
race to build one, and checks that the home's installed skill is the arm's.

  wcatbench/.venv/bin/python -I sv_homes.py <arm>     with the arm's environment set (sv_run.arm_env); prints
                                                       the home, the SKILL.md sha256 in both skill folders, the source's

The control (no WCAT_REAL_SKILL_DIR) gets wcat's own installer. A variant's folder is made by sv_run.skill_folder
from the control's installed folder, so only SKILL.md differs. No model call.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402


def main() -> None:
  arm = sys.argv[1]
  agent = pilot.HermesAgent(model=pilot.MODEL, toolsets="terminal,skills", config=pilot.r2.HERMES_CONFIG, timeout=60)
  run = pilot.ROOT / "runs" / "full" / f"sv-homes-{arm}"
  round_ = pilot.RealRound(dataset=pilot.dataset("full"), size="full", agent=agent, run=run, counter=pilot.counter)
  round_.install()
  row = round_.ROW_SET["wcat-b"]
  home = round_.wcat_home(row)
  shas = {folder: hashlib.sha256((home / folder / "SKILL.md").read_bytes()).hexdigest()
          for folder in pilot.r3.WCAT_SKILL_FOLDERS}
  source = os.environ.get("WCAT_REAL_SKILL_DIR")
  want = hashlib.sha256((Path(source) / "SKILL.md").read_bytes()).hexdigest() if source else None
  print(json.dumps({"arm": arm, "home": str(home), "skill_sha256": shas, "source_sha256": want,
                    "ok": want is None or set(shas.values()) == {want}}))


if __name__ == "__main__":
  main()
