"""Cold and warm `wcat search all <query> --compact` with the installed wcat, no profiler. Read-only on the store.

  python3 -I after.py <queries.json> [cold runs per query, default 3] [q1,q2,...]

<queries.json> maps ids to query texts and stays private ({"q1": "..."}). One discarded warm run first (a new
version starts its embed worker), then per query the cold runs and two warm runs. Cold drops the page cache of
wirecat.db* with posix_fadvise(DONTNEED); read is the peak of the process tree's read_bytes. Prints no query text.
WCAT="<command>" runs another build instead of the installed `wcat`.
"""
import glob, json, os, subprocess, sys, time

STORE = os.path.expanduser("~/.local/share/WireCat")


def drop():
  for f in glob.glob(STORE + "/wirecat.db*"):
    if os.path.isfile(f):
      fd = os.open(f, os.O_RDONLY)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
      os.close(fd)


def tree_read(pid):
  total = 0
  for p in [pid] + [int(c) for c in open(f"/proc/{pid}/task/{pid}/children").read().split()]:
    try:
      for line in open(f"/proc/{p}/io"):
        if line.startswith("read_bytes"):
          total += int(line.split()[1])
    except OSError:
      pass
  return total


def run(query, cold):
  if cold:
    drop()
  load = os.getloadavg()[0]
  t = time.time()
  p = subprocess.Popen(os.environ.get("WCAT", "wcat").split() + ["search", "all", query, "--compact"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  peak = 0
  while p.poll() is None:
    try:
      peak = max(peak, tree_read(p.pid))
    except OSError:
      pass
    time.sleep(0.2)
  return time.time() - t, peak, load, p.returncode


queries = json.load(open(sys.argv[1]))
cold_runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
only = sys.argv[3].split(",") if len(sys.argv) > 3 else sorted(queries)
size = sum(os.path.getsize(f) for f in glob.glob(STORE + "/wirecat.db") + glob.glob(STORE + "/wirecat.db-wal"))
print(f"store={size / 1e9:.2f}GB", flush=True)
dt, _, _, rc = run(queries[only[0]], False)
print(f"warmup\t{dt:.1f}s\texit={rc}", flush=True)
for qid in only:
  for mode in ["cold"] * cold_runs + ["warm", "warm"]:
    dt, rb, load, rc = run(queries[qid], mode == "cold")
    print(f"{qid}\t{mode}\t{dt:.1f}s\tread={rb / 1e6:.0f}MB\tload={load:.2f}\texit={rc}", flush=True)
