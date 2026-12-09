"""Times `wcat search all '<q>' --compact` on the shaped LifeBench copy: N rounds, each query once a round.

usage: python3 -I run.py <label> <wcat command, as one string> [rounds]
Writes out/<label>.csv (label, round, query id, kind, seconds, exit, bytes) and prints medians.
"""

import csv
import os
import shlex
import statistics
import subprocess
import sys
import time

HERE = "/var/tmp/claude/claude-1000/s/616923935944/scratchpad/m"
HOME = f"{HERE}/home"
RUNTIME = f"{HERE}/rt"
OUT = f"{HERE}/out"

SHORT = [
    "dentist appointment",
    "rent payment",
    "flight booking",
    "birthday party",
    "project deadline",
    "Katie Knight",
    "Kelvin dinner",
    "Hanna trip",
    "Masha Ivanov",
    "Sergey contract",
    "invoice",
    "weekend plans",
    "car repair",
    "gym membership",
    "doctor results",
    "wedding gift",
    "new laptop",
    "team offsite",
    "Victoria birthday",
    "Anna Smith",
]
LONG = [
    "what did Katie Knight say about the apartment and when are we supposed to sign the lease",
    "when did Kelvin Dawson last mention the dinner reservation for the weekend with his parents",
    "what time is Hanna Patel arriving at the airport and does she need a ride from the station",
    "did Masha Ivanov send the photos from the trip to the mountains in the summer",
    "how much did we agree to pay for the car repair and who recommended the garage",
    "what was decided about the team offsite location and the budget for the hotel rooms",
]


def env():
    os.makedirs(RUNTIME, mode=0o700, exist_ok=True)
    os.chmod(RUNTIME, 0o700)
    return {
        "PATH": os.environ["PATH"],
        "HOME": HOME,
        "LANG": "C.UTF-8",
        "DBUS_SESSION_BUS_ADDRESS": "disabled:",
        "ORT_DISABLE_TELEMETRY": "1",
        "XDG_RUNTIME_DIR": RUNTIME,
        **({"WIRECAT_EMBED_WORKER": os.environ["WIRECAT_EMBED_WORKER"]} if "WIRECAT_EMBED_WORKER" in os.environ else {}),
    }


def main():
    label, command = sys.argv[1], shlex.split(sys.argv[2])
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{label}.csv"
    print(f"status csv: {path}", flush=True)
    queries = [("s", i, q) for i, q in enumerate(SHORT)] + [("l", i, q) for i, q in enumerate(LONG)]
    times = {"s": [], "l": []}
    with open(path, "w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["label", "round", "query", "kind", "seconds", "exit", "bytes"])
        # A first call warms the disk cache and starts the worker where one may start.
        subprocess.run(command + ["search", "all", "warm up", "--compact"], env=env(), capture_output=True)
        for round_ in range(rounds):
            for kind, i, query in queries:
                started = time.monotonic()
                done = subprocess.run(command + ["search", "all", query, "--compact"], env=env(), capture_output=True)
                seconds = time.monotonic() - started
                if round_ == 0:
                    os.makedirs(f"{OUT}/{label}", exist_ok=True)
                    with open(f"{OUT}/{label}/{kind}{i}.out", "wb") as page:
                        page.write(done.stdout)
                out.writerow([label, round_, f"{kind}{i}", kind, f"{seconds:.3f}", done.returncode, len(done.stdout)])
                handle.flush()
                if done.returncode == 0:
                    times[kind].append(seconds)
                else:
                    print(f"{kind}{i} exit {done.returncode}: {done.stderr[-300:]!r}", flush=True)
            print(f"round {round_} done", flush=True)
    for kind, name in (("s", "short"), ("l", "long")):
        values = times[kind]
        if values:
            print(f"{label} {name}: median {statistics.median(values):.2f} s, n={len(values)}")


main()
