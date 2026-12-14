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

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
REPOS_DIR = Path(os.environ.get("WCAT_REPOS_DIR") or Path.home() / "Projects/AI")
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
WIRECAT = REPOS_DIR / "wirecat-wt-skill-texts"
CONTROL_HOME = ROOT / "stores/full/wcat-gpu/homes/home-sv-C"
SKILL_FOLDER = ".agents/skills/wcat"
VERSION = "3.14.1"
CAP = 4_000_000
MIN_FREE_GB = 8
AT_ONCE = 2
REPEATS = (1, 2)


# NEED-76 (2026-12-14): rounds b1, b2, … are W4's batches against the control on the reranking build; their arms are
# sv-arms.json's "w4", their questions w4-batches.json's batch, one session each.
BATCHES = ROOT / "w4-batches.json"
W4_PREFIX = ROOT / "tools" / "wcat-w4-2d8b113-6d25aa3"
W4_VERSION = "3.15.0"
RR_STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
W4_OVERLAYS = [
  [str(RR_STATE / "models/text/mmarco"), "models/text/mmarco"],
  [str(RR_STATE / "engines/@wirecat"), "engines/@wirecat"],
  [str(RR_STATE / "engines/@huggingface"), "engines/@huggingface"],
  [str(RR_STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"), "models/runtime/onnxruntime-1.30.0-linux-x64"],
]
STAGGER_S = 20


# Owner ruling 2026-12-14: the batches stop; round x refines W4 on the same build, on w4-picks.json's questions.
# The control's and W4's batch sessions on those questions are reused, not run again.
# Round y (NEED-79 A): every session fresh, no reuse, auto-stop 2.5M.
REFINE = {"x": {"picks": ROOT / "w4-picks.json", "reuse": True, "cap": 2_800_000},
          "y": {"picks": ROOT / "w4-picks-y.json", "reuse": False, "cap": 2_500_000}}


def refine(round_: str) -> bool:
  return round_ in REFINE


def batch(round_: str) -> bool:
  """True for every round on the W4 build: the batches b1, b2, … and the refinement round x."""
  return (round_.startswith("b") and round_[1:].isdigit()) or refine(round_)


def reused(arm: str, q: str) -> str | None:
  for run in (f"svb{n}-{arm}-s1" for n in range(1, 9)):
    if (ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json").exists():
      return run
  return None


def arms(round_: str) -> dict:
  return json.loads(ARMS.read_text())["w4" if batch(round_) and not refine(round_) else round_]


def home_name(round_: str, arm: str) -> str:
  return f"home-w4-{arm}" if batch(round_) else f"home-sv-{arm}"


def skills_dir(round_: str) -> Path:
  return ROOT / "sv-skills-w4" if batch(round_) else SKILLS


def arm_env(round_: str, arm: str) -> dict:
  spec = arms(round_)[arm]
  w4 = batch(round_)
  env = {**os.environ, "WCAT_REAL_PREFIX": str(W4_PREFIX if w4 else PREFIX),
         "WCAT_FOLD_REPOS": json.dumps(sv_build_prefix.gate_repos("w4" if w4 else "local")),
         "WCAT_REAL_CODEX_ONLY": "1", "WCAT_REAL_HOME": home_name(round_, arm)}
  if w4:
    env["WCAT_REAL_EXTRA_OVERLAYS"] = json.dumps(W4_OVERLAYS)
  if spec.get("skill"):
    env["WCAT_REAL_SKILL_DIR"] = str(skills_dir(round_) / arm)
  if spec.get("hints"):
    env["WCAT_REAL_EXTRA_ENV"] = json.dumps({"WIRECAT_EXPERIMENT_HINTS": spec["hints"]})
  return env


def with_version_line(skill: str, version: str) -> str:
  head = "metadata:\n"
  if head not in skill:
    sys.exit("a variant has no metadata: block")
  return skill.replace(head, f'{head}  version: "{version}"\n', 1)


def folders(round_: str) -> None:
  control = ROOT / "stores/full/wcat-gpu/homes" / home_name(round_, "C")
  if not (control / SKILL_FOLDER).exists():
    sys.exit(f"make the control home first: sv_run.py homes {round_} (arm C)")
  for arm, spec in arms(round_).items():
    if not spec.get("skill"):
      continue
    text = subprocess.run(["git", "-C", str(WIRECAT), "show", f"{spec['skill']}:skills/wcat/SKILL.md"],
                          capture_output=True, text=True, check=True).stdout
    if len(text) > 4000:
      sys.exit(f"{arm}: {len(text)} characters, over 4,000")
    into = skills_dir(round_) / arm
    if into.exists():
      shutil.rmtree(into)
    shutil.copytree(control / SKILL_FOLDER, into)
    (into / "SKILL.md").write_text(with_version_line(text, W4_VERSION if batch(round_) else VERSION))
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


def reps(round_: str) -> tuple[int, ...]:
  return (1,) if batch(round_) else REPEATS


def questions(round_: str) -> list[str]:
  if refine(round_):
    return json.loads(REFINE[round_]["picks"].read_text())["questions"]
  if batch(round_):
    return json.loads(BATCHES.read_text())["batches"][round_]
  return json.loads(PICKS.read_text())["questions"]


def jobs(round_: str) -> list[tuple[int, str, str]]:
  every = [(rep, q, arm) for rep in reps(round_) for q in questions(round_) for arm in arms(round_)]
  if not refine(round_):
    return every
  reuse = REFINE[round_]["reuse"]
  todo = [j for j in every if not (reuse and reused(j[2], j[1]))]
  # The canary first: one session per arm on the cheapest question no arm has run yet.
  fresh = [q for q in questions(round_) if not (reuse and any(reused(a, q) for a in arms(round_)))]
  canary = min(fresh, key=lambda q: estimate_of(round_, "C", q))
  return sorted(todo, key=lambda j: j[1] != canary)


def estimate_of(round_: str, arm: str, q: str) -> float:
  source = REFINE[round_]["picks"] if refine(round_) else BATCHES if batch(round_) else PICKS
  return json.loads(source.read_text())["mean_input"][q] * arms(round_)[arm].get("factor", 1.2)


def cap(round_: str) -> float:
  if refine(round_):
    return REFINE[round_]["cap"]
  return 1.5 * sum(estimate_of(round_, arm, q) for _, q, arm in jobs(round_)) if batch(round_) else CAP


def estimate(round_: str) -> float:
  total = sum(estimate_of(round_, arm, q) for _, q, arm in jobs(round_))
  per_arm = {arm: sum(estimate_of(round_, a, q) for _, q, a in jobs(round_) if a == arm) for arm in arms(round_)}
  print(json.dumps({"sessions": len(jobs(round_)), "estimate": round(total),
                    "per_arm": {a: round(v) for a, v in per_arm.items()}, "cap": round(cap(round_))}))
  return total


def result(round_: str, arm: str, rep: int, q: str) -> dict | None:
  path = ROOT / "runs/full" / f"sv{round_}-{arm}-s{rep}" / "trials/wcat-b" / q / "result.json"
  return json.loads(path.read_text()) if path.exists() else None


# The one known flag of the real store: a stored message quotes an export path holding the owner's home folder. A
# flag passes only when every line holding it is that message's, and neither a command nor the answer holds it. The
# message id lives in the run folder's known-flag.json (private).
KNOWN_FLAG = ROOT / "known-flag.json"
KNOWN_LEAK = (str(Path.home()),
              "/" + (json.loads(KNOWN_FLAG.read_text())["message"] if KNOWN_FLAG.exists() else "no-known-flag"))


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
        if projected >= cap(round_):
          print(f"STOP before {arm} s{rep} {q}: projected {projected:.0f} >= {cap(round_):.0f} (ratio {ratio:.2f})",
                flush=True)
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
        # Two pilot.py starts at once collide on the launcher's and the bin folder's temp files (PILOT, NEED-71 C).
        time.sleep(STAGGER_S)
        continue
      time.sleep(10)
  print(f"all done: input {spent:.0f}", flush=True)


if __name__ == "__main__":
  {"folders": folders, "homes": homes, "estimate": estimate, "run": run}[sys.argv[1]](sys.argv[2])
