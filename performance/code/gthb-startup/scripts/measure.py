"""gthb's start-up: CPU time, wall time and peak memory of short commands, before and after, interleaved.

usage: python3 measure.py --build before=/abs/a/dist/bin/gthb.js --build after=/abs/b/dist/bin/gthb.js \
         [--runs 5] [--warmup 2] [--live-profile <profile>] [--live-repo owner/name] [--out runs.csv]

Each round runs every scenario once with every build, in turn (A B A B …), so load from other work on the machine
falls on both. Offline scenarios run on a throwaway profile in moved folders with the keyring out of reach. The live
scenarios (`--live-profile`) read GitHub with that profile: one GraphQL query and one summary command, nothing written.
Only times, exit codes and peak memory are kept, never an answer.
"""

import argparse
import csv
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

TIME = "/usr/bin/time"
QUERY = "query { viewer { login } }"


def scenarios(live_profile, live_repo):
  offline = [
    ("help", ["perf", "--help"]),
    ("doctor", ["perf", "doctor"]),
    ("commands-json", ["commands", "--json"]),
    # A command of gthb's own that answers offline from an empty store in the throwaway folders.
    ("status-offline", ["perf", "status", "--json"]),
    # No sign-in in the throwaway profile: the call stops at the token, which is where its first request would go.
    ("api-call-offline", ["perf", "api", "repos", "get", "--owner", "octo-org", "--repo", "app", "--json"]),
  ]
  live = []
  if live_profile:
    live = [
      ("graphql-live", [live_profile, "api", "graphql", QUERY, "--json"]),
      ("summary-live", [live_profile, "repos", "branches", live_repo, "--json"]),
    ]
  return [(name, args, False) for name, args in offline] + [(name, args, True) for name, args in live]


def run_once(gthb, args, env):
  with tempfile.NamedTemporaryFile(mode="r", suffix=".time") as timing:
    start = time.monotonic()
    done = subprocess.run(
      [TIME, "-o", timing.name, "-f", "%U %S %M", "node", gthb, *args],
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL,
      stdin=subprocess.DEVNULL,
      env=env,
    )
    wall = time.monotonic() - start
    user, system, rss = timing.read().strip().splitlines()[-1].split()
  return {"wall_s": round(wall, 3), "cpu_s": round(float(user) + float(system), 3), "rss_mb": round(int(rss) / 1024),
          "exit": done.returncode}


def load_average():
  return Path("/proc/loadavg").read_text().split()[0]


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("--build", action="append", required=True, help="label=/abs/path/to/dist/bin/gthb.js")
  parser.add_argument("--runs", type=int, default=5)
  parser.add_argument("--warmup", type=int, default=2)
  parser.add_argument("--live-profile")
  parser.add_argument("--live-repo", default="leemour/brazecli")
  parser.add_argument("--out", default="runs.csv")
  options = parser.parse_args()
  builds = [tuple(one.split("=", 1)) for one in options.build]

  home = tempfile.mkdtemp(prefix="gthb-start-")
  offline_env = dict(
    os.environ,
    NO_COLOR="1",
    GTHB_NO_UPDATE_CHECK="1",
    GTHB_CONFIG_DIR=f"{home}/config",
    GTHB_STATE_DIR=f"{home}/state",
    MESSAGING_STORE=f"{home}/store.db",
    WIRECAT_STATE_DIR=f"{home}/wirecat",
    DBUS_SESSION_BUS_ADDRESS="disabled:",
  )
  live_env = dict(os.environ, NO_COLOR="1", GTHB_NO_UPDATE_CHECK="1")
  plan = scenarios(options.live_profile, options.live_repo)
  print(f"writing {options.out}; load average {load_average()}", flush=True)

  rows = []
  with open(options.out, "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=["round", "build", "scenario", "wall_s", "cpu_s", "rss_mb", "exit",
                                                "load"])
    writer.writeheader()
    for round_number in range(-options.warmup + 1, options.runs + 1):
      for scenario, args, live in plan:
        for label, gthb in builds:
          result = run_once(gthb, args, live_env if live else offline_env)
          if round_number < 1:
            continue
          row = {"round": round_number, "build": label, "scenario": scenario, **result, "load": load_average()}
          rows.append(row)
          writer.writerow(row)
          handle.flush()
      print(f"round {round_number} done, load {load_average()}", flush=True)

  print("\nmedian of", options.runs, "runs")
  print(f"{'scenario':<18} {'build':<8} {'cpu s':>7} {'wall s':>7} {'MB':>5} exit")
  for scenario, _, _ in plan:
    for label, _ in builds:
      mine = [row for row in rows if row["scenario"] == scenario and row["build"] == label]
      print(f"{scenario:<18} {label:<8} {statistics.median(r['cpu_s'] for r in mine):>7.2f} "
            f"{statistics.median(r['wall_s'] for r in mine):>7.2f} {statistics.median(r['rss_mb'] for r in mine):>5.0f} "
            f"{sorted({r['exit'] for r in mine})}")


if __name__ == "__main__":
  main()
