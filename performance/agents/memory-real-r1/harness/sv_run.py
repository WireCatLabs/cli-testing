"""Skill-variant study (2026-12-13): arms, their skill folders and homes, the cost estimate and the paid driver.

  python3 -I sv_run.py folders <round>      each arm's skill folder (sv-skills/<arm>/) from its local wirecat branch
  python3 -I sv_run.py homes <round>        each arm's home made once, skill sha256 checked (sv_homes.py)
  python3 -I sv_run.py estimate <round>     the round's estimated input from sv-picks.json
  python3 -I sv_run.py run <round>          the sessions: 2 at a time, Codex only, stops at CAP

Arms live in sv-arms.json: {"<round>": {"<arm>": {"hints": null|"off"|"inline", "skill": null|"<branch>",
"factor": 1.2}}}. Runs are runs/full/sv<round>-<arm>-s<rep>; homes home-sv-<arm>. Every arm runs on one prefix; only
the skill folder and WIRECAT_EXPERIMENT_HINTS differ. Prints ids and totals only, never an answer.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sv_build_prefix  # noqa: E402

PYTHON = ROOT / "wcatbench" / ".venv" / "bin" / "python"
PILOT = HERE / "pilot.py"
HOMES = HERE / "sv_homes.py"
ARMS = ROOT / "sv-arms.json"
PICKS = ROOT / "sv-picks.json"
SKILLS = ROOT / "sv-skills"
LOG = ROOT / "sv-run.log"
PREFIX = ROOT / "tools" / "wcat-sv-bec560d-a795278"
WIRECAT = Path(os.environ["WCAT_REPOS_DIR"]) / "wirecat-wt-skill-texts"
CONTROL_HOME = ROOT / "stores/full/wcat-gpu/homes/home-sv-C"
SKILL_FOLDER = ".agents/skills/wcat"
VERSION = "3.14.1"
CAP = 4_000_000
MIN_FREE_GB = 8
AT_ONCE = 2
REPEATS = (1, 2)


def arms(round_: str) -> dict:
  return json.loads(ARMS.read_text())[round_]


def arm_env(round_: str, arm: str) -> dict:
  spec = arms(round_)[arm]
  env = {**os.environ, "WCAT_REAL_PREFIX": str(PREFIX),
         "WCAT_FOLD_REPOS": json.dumps(sv_build_prefix.gate_repos("local")),
         "WCAT_REAL_CODEX_ONLY": "1", "WCAT_REAL_HOME": f"home-sv-{arm}"}
  if spec.get("skill"):
    env["WCAT_REAL_SKILL_DIR"] = str(SKILLS / arm)
  if spec.get("hints"):
    env["WCAT_REAL_EXTRA_ENV"] = json.dumps({"WIRECAT_EXPERIMENT_HINTS": spec["hints"]})
  return env


def with_version_line(skill: str) -> str:
  head = "metadata:\n"
  if head not in skill:
    sys.exit("a variant has no metadata: block")
  return skill.replace(head, f'{head}  version: "{VERSION}"\n', 1)


def folders(round_: str) -> None:
  if not (CONTROL_HOME / SKILL_FOLDER).exists():
    sys.exit(f"make the control home first: sv_run.py homes {round_} (arm C)")
  for arm, spec in arms(round_).items():
    if not spec.get("skill"):
      continue
    text = subprocess.run(["git", "-C", str(WIRECAT), "show", f"{spec['skill']}:skills/wcat/SKILL.md"],
                          capture_output=True, text=True, check=True).stdout
    if len(text) > 4000:
      sys.exit(f"{arm}: {len(text)} characters, over 4,000")
    into = SKILLS / arm
    if into.exists():
      shutil.rmtree(into)
    shutil.copytree(CONTROL_HOME / SKILL_FOLDER, into)
    (into / "SKILL.md").write_text(with_version_line(text))
    sha = subprocess.run(["git", "-C", str(WIRECAT), "rev-parse", "--short", spec["skill"]],
                         capture_output=True, text=True, check=True).stdout.strip()
    print(f"{arm}: {spec['skill']} {sha}, {len(text)} characters")


def homes(round_: str) -> None:
  for arm in arms(round_):
    done = subprocess.run([str(PYTHON), "-I", str(HOMES), arm], cwd=ROOT, env=arm_env(round_, arm),
                          capture_output=True, text=True)
    last = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr[-600:]
    print(last, flush=True)
    if done.returncode:
      sys.exit(f"{arm}: home failed")


def jobs(round_: str) -> list[tuple[int, str, str]]:
  questions = json.loads(PICKS.read_text())["questions"]
  return [(rep, q, arm) for rep in REPEATS for q in questions for arm in arms(round_)]


def estimate_of(round_: str, arm: str, q: str) -> float:
  prior = json.loads(PICKS.read_text())["mean_input"][q]
  return prior * arms(round_)[arm].get("factor", 1.2)


def estimate(round_: str) -> float:
  total = sum(estimate_of(round_, arm, q) for _, q, arm in jobs(round_))
  per_arm = {arm: sum(estimate_of(round_, a, q) for _, q, a in jobs(round_) if a == arm) for arm in arms(round_)}
  print(json.dumps({"sessions": len(jobs(round_)), "estimate": round(total),
                    "per_arm": {a: round(v) for a, v in per_arm.items()}, "cap": CAP}))
  return total


def result(round_: str, arm: str, rep: int, q: str) -> dict | None:
  path = ROOT / "runs/full" / f"sv{round_}-{arm}-s{rep}" / "trials/wcat-b" / q / "result.json"
  return json.loads(path.read_text()) if path.exists() else None


# The one known flag of the real store: a message quotes an export path holding the owner's home folder. A flag passes only when every line holding it is that message's, and neither a command nor the
# answer holds it.
KNOWN_LEAK = (str(Path.home()), "/" + os.environ.get("WCAT_KNOWN_FLAG_MESSAGE", "none"))


def known_leak(arm: str, rep: int, q: str, r: dict) -> bool:
  import sv_check
  text, ref = KNOWN_LEAK
  if r.get("leaks") != [text] or text in (r.get("answer") or ""):
    return False
  trial = ROOT / "runs/full" / f"sv{ROUND}-{arm}-s{rep}" / "trials/wcat-b" / q
  lines = [line for _, a, o in sv_check.outputs(trial) for line in (a + "\n" + o).splitlines() if text in line]
  ok = bool(lines) and all(ref in line for line in lines)
  print(f"  known flag on {arm} s{rep} {q}: {'passes' if ok else 'REFUSED'} ({len(lines)} lines)", flush=True)
  return ok


def available_gb() -> float:
  for line in Path("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):
      return int(line.split()[1]) / 1024 / 1024
  return 0.0


def run(round_: str) -> None:
  global ROUND
  ROUND = round_
  print(f"log: {LOG}", flush=True)
  todo = [j for j in jobs(round_) if (result(round_, j[2], j[0], j[1]) or {}).get("outcome") != "completed"]
  # The pilot block: only the first N sessions still to run (SV_MAX_JOBS), checked before the rest.
  todo = todo[: int(os.environ.get("SV_MAX_JOBS", len(todo)))]
  spent = est_done = 0.0
  for rep, q, arm in jobs(round_):
    r = result(round_, arm, rep, q)
    if r and r.get("outcome") == "completed":
      spent += r["usage"]["input_tokens"] or 0
      est_done += estimate_of(round_, arm, q)
  running: list[tuple[tuple, subprocess.Popen]] = []
  with LOG.open("a") as log:
    while todo or running:
      for job, proc in list(running):
        if proc.poll() is None:
          continue
        running.remove((job, proc))
        rep, q, arm = job
        r = result(round_, arm, rep, q) or {}
        if proc.returncode or r.get("outcome") != "completed" or (r.get("leaks") and not known_leak(arm, rep, q, r)):
          print(f"STOP: {arm} s{rep} {q}: exit {proc.returncode} outcome={r.get('outcome')} leaks={r.get('leaks')}",
                flush=True)
          for _, other in running:
            other.wait()
          sys.exit(3)
        spent += r["usage"]["input_tokens"] or 0
        est_done += estimate_of(round_, arm, q)
        print(f"  {arm} s{rep} {q}: input {r['usage']['input_tokens']} calls {r['calls']['counted']} "
              f"provider {r['provider']} | spent {spent:.0f}", flush=True)
      if todo and len(running) < AT_ONCE:
        rep, q, arm = todo[0]
        ratio = max(1.0, spent / est_done) if est_done else 1.0
        in_flight = sum(estimate_of(round_, a, qq) for (_, qq, a), _ in running) * ratio
        projected = spent + in_flight + estimate_of(round_, arm, q) * ratio
        if projected >= CAP:
          print(f"STOP before {arm} s{rep} {q}: projected {projected:.0f} >= {CAP} (ratio {ratio:.2f})", flush=True)
          for _, other in running:
            other.wait()
          sys.exit(2)
        if available_gb() < MIN_FREE_GB:
          print(f"waiting: {available_gb():.1f} GB available", flush=True)
          time.sleep(60)
          continue
        todo.pop(0)
        print(f"start {arm} s{rep} {q} (projected {projected:.0f})", flush=True)
        running.append(((rep, q, arm), subprocess.Popen(
          [str(PYTHON), "-I", str(PILOT), "full", f"sv{round_}-{arm}-s{rep}", q, "wcat-b"],
          cwd=ROOT, env=arm_env(round_, arm), stdout=log, stderr=subprocess.STDOUT)))
        time.sleep(5)
        continue
      time.sleep(10)
  print(f"all done: input {spent:.0f}", flush=True)


if __name__ == "__main__":
  {"folders": folders, "homes": homes, "estimate": estimate, "run": run}[sys.argv[1]](sys.argv[2])
