"""Stage 2 full run, for the owner's "go": 79 questions (65 with an answer, 14 without) × wcat-b, qmd-md, ceiling, then
both judges. Two modes:

  smoke  three sessions forced onto the bare-Claude fallback (question 4 on every row), in a fresh folder each time:
         the Claude arm's gate, since the canary replays through Hermes only. Writes SMOKE_PASSED, with the hashes of
         the code and Claude build it tested, only when every session completed, had its row's skill in the index, no
         unmatched shim call, no leak and an egress log.
  run    the full run; refuses to start unless SMOKE_PASSED matches the current code. Restartable: status.csv skips
         sessions already done; judged sheets are kept; judge.py exits 2 while GPT verdicts are missing.
         --codex-only: no Claude fallback and no smoke needed; a 429 backs off (300 s, 900 s) and then stops the run,
         which the same command resumes. --wave 1|2|all: the first 20 questions in key order, the other 59, or all;
         each wave's judging covers that wave's questions only. All waves share one run folder.

  setsid nohup $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I go_full.py run \
    >> $WCAT_REAL_R1_DIR/go-full.out 2>&1 < /dev/null &

Prints the log path at start; every step's output goes to LOG; sessions print one line each (pilot.py, status.csv).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
PY = str(ROOT / "wcatbench/.venv/bin/python")
PILOT = str(HERE / "pilot.py")
JUDGE = str(HERE / "judge.py")
KEYS = ROOT / "keys.json"
UNANS = ROOT / "unans.json"
LOG = ROOT / "go-full.log"
RUNS = ROOT / "runs/full"
FULL_RUN = "full-run"
SMOKE_RUN = "claude-smoke"  # each smoke gets a fresh folder claude-smoke-<time>: no session is reused
SMOKE_PASSED = ROOT / "runs/full/smoke-passed.json"
# The marker is valid only for the code and Claude build it tested (review 5 FIND-2).
SMOKE_INPUTS = (
  HERE / "fallback.py",
  HERE / "pilot.py",
  HERE / "go_full.py",
  Path(os.environ["WCAT_CLAUDE_BIN"]),
  # The judge is not exercised by the smoke, but `run` calls it: a change after the smoke needs a new one too.
  HERE / "judge.py",
  HERE / "judge.md",
  ROOT / "wcatbench/src/wcatbench/pipeline/memory_r2_judge.py",
)


def inputs_digest() -> dict[str, str]:
  out = {}
  for path in SMOKE_INPUTS:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
      for block in iter(lambda: handle.read(1 << 20), b""):
        digest.update(block)
    out[str(path)] = digest.hexdigest()
  return out
ROWS = ("wcat-b", "qmd-md", "ceiling")
WAVE_ONE = 20  # owner's "go" 2026-12-09: two waves, the first 20 questions in key order
MIN_MEMORY_GB = 12  # 5 sessions × ~2 GB + spare (owner's rule)
MIN_DISK_GB = 10
DISKS = (Path("/"), Path("/home"), Path("/var/tmp"))  # runs under /home; jails, egress and scratch under /var/tmp


def free_memory_gb() -> float:
  for line in Path("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):
      return int(line.split()[1]) / 1024 / 1024
  return 0.0


def step(log, argv: list[str], env: dict[str, str] | None = None) -> int:
  log.write(f"{datetime.now():%H:%M:%S} $ {' '.join(a for a in argv[2:])[:160]}\n")
  log.flush()
  code = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env, check=False).returncode  # noqa: S603
  log.write(f"{datetime.now():%H:%M:%S} exit {code}\n")
  log.flush()
  return code


def smoke_problems(run: Path) -> list[str]:
  problems = []
  for row in ROWS:
    file = run / "trials" / row / "4" / "result.json"
    if not file.exists():
      problems.append(f"{row}: no result")
      continue
    r = json.loads(file.read_text())
    # The gate refuses every host but the model's; refusals are the gate working (Hermes asks for its own update and
    # catalog hosts every session), so the log must exist and its refused hosts are printed for a look.
    egress = run / "trials" / row / "4" / "out" / "egress.jsonl"
    if egress.exists():
      refused = sorted({json.loads(l)["host"] for l in egress.read_text().splitlines() if not json.loads(l)["allowed"]})
      print(f"{row}: refused hosts {refused}", flush=True)
    checks = {
      "provider": r.get("provider") == "claude-subscription", "completed": r.get("outcome") == "completed",
      "skill": r.get("skill_in_index") or row == "ceiling", "unmatched shim": r["calls"].get("unmatched_shim") == 0,
      "leaks": not r.get("leaks"), "egress log": egress.exists(),
    }
    problems += [f"{row}: {name}" for name, ok in checks.items() if not ok]
  return problems


def wave_qids(wave: str) -> list[str]:
  """All 79 in key order (keys.json, then unans.json); wave 1 the first WAVE_ONE, wave 2 the rest, `all` every one."""
  every = [*json.loads(KEYS.read_text()), *json.loads(UNANS.read_text())]
  return {"1": every[:WAVE_ONE], "2": every[WAVE_ONE:], "all": every}[wave]


def main() -> None:
  mode = sys.argv[1] if len(sys.argv) > 1 else ""
  flags = sys.argv[2:]
  codex_only = "--codex-only" in flags
  wave = flags[flags.index("--wave") + 1] if "--wave" in flags else "all"
  # One-off lower floor for a single invocation (lead, NEED-30 B, 2026-12-09: the last 10 sessions of wave 2 at 5 GB,
  # with disk_watch.py pausing the run below it); the default stays MIN_DISK_GB.
  min_disk = float(flags[flags.index("--min-disk-gb") + 1]) if "--min-disk-gb" in flags else MIN_DISK_GB
  if mode not in ("smoke", "run") or wave not in ("1", "2", "all"):
    sys.exit("usage: go_full.py smoke | go_full.py run [--codex-only] [--wave 1|2|all]")
  if mode == "run" and not codex_only:
    passed = json.loads(SMOKE_PASSED.read_text()) if SMOKE_PASSED.exists() else {}
    if passed.get("inputs") != inputs_digest():
      sys.exit(f"stop: no Claude-arm smoke passed on the current code ({SMOKE_PASSED}): run `go_full.py smoke` first")
  print(f"log: {LOG}", flush=True)
  memory = free_memory_gb()
  disks = {str(d): shutil.disk_usage(d).free / 1024**3 for d in DISKS}
  if memory < MIN_MEMORY_GB or min(disks.values()) < min_disk:
    sys.exit(f"stop: {memory:.1f} GB memory available (need {MIN_MEMORY_GB}); free disk GB {disks} (need {min_disk})")
  with LOG.open("a") as log:
    log.write(f"{datetime.now():%H:%M:%S} {mode}: memory {memory:.1f} GB, disk {disks}\n")
    if mode == "smoke":
      SMOKE_PASSED.unlink(missing_ok=True)
      tested = inputs_digest()
      name = f"{SMOKE_RUN}-{datetime.now():%Y%m%d-%H%M%S}"
      run = RUNS / name
      run.mkdir(parents=True)
      (run / "fallback.json").write_text(json.dumps({"forced": "smoke test of the Claude arm",
                                                     "at": datetime.now().isoformat()}))
      code = step(log, [PY, "-I", PILOT, "full", name, "4", ",".join(ROWS)])
      if inputs_digest() != tested:
        code = code or 1
        log.write("smoke: code or Claude build changed during the smoke\n")
      problems = smoke_problems(run) if code == 0 else ["pilot.py failed"]
      log.write(f"smoke problems: {problems}\n")
      if problems:
        print(f"smoke failed: {problems}", flush=True)
        code = code or 1
      else:
        SMOKE_PASSED.write_text(json.dumps({"at": datetime.now().isoformat(), "run": str(run), "rows": list(ROWS),
                                            "inputs": tested}, indent=1))
    else:
      qids = ",".join(wave_qids(wave))
      log.write(f"run: wave {wave}, {len(qids.split(','))} questions, {'codex-only' if codex_only else 'fallback'}\n")
      env = {**os.environ, "WCAT_REAL_CODEX_ONLY": "1" if codex_only else "0"}
      code = step(log, [PY, "-I", PILOT, "full", FULL_RUN, qids, ",".join(ROWS)], env) or step(
        log, [PY, "-I", JUDGE, "full", FULL_RUN, qids, ",".join(ROWS)])
    log.write(f"{mode} {'done' if code == 0 else 'stopped'}\n")
  print(f"{mode} {'done' if code == 0 else 'stopped, see ' + str(LOG)}", flush=True)
  sys.exit(code)


main()
