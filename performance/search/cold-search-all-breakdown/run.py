"""One profiled `wcat search all <query> --compact` run, cold (store pages dropped) or warm. Read-only on the store.

  python3 -I run.py <queries.json> <qid> <cold|warm|coldall> <outdir> [extra env k=v ...]

<queries.json> maps ids to query texts and stays private ({"q1": "..."}). coldall also drops the model, runtime and
installed package files. Prints wall seconds and the process tree's read_bytes; hook.mjs writes the per-statement
profile to <outdir> and the command's output beside it (`.out`, private: it holds hits). PROF_EMULATE=1 replays
cli-core #3974 at the SQL level, PROF_EMULATE2=1 (with PROF_ACCOUNTS=<accounts.json>) cli-core #3977 (see hook.mjs).
"""
import glob, json, os, subprocess, sys, time

STORE = os.path.expanduser("~/.local/share/WireCat")
PACKAGES = os.path.expanduser("~/.local/share/pnpm/global/5/.pnpm")
HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook.mjs")


def drop(paths):
  for f in paths:
    if not os.path.isfile(f):
      continue
    fd = os.open(f, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)


def tree_read(pid):
  total = 0
  try:
    kids = [int(c) for c in open(f"/proc/{pid}/task/{pid}/children").read().split()]
  except OSError:
    kids = []
  for p in [pid] + kids:
    try:
      for line in open(f"/proc/{p}/io"):
        if line.startswith("read_bytes"):
          total += int(line.split()[1])
    except OSError:
      pass
  return total


queries, qid, mode, outdir = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3], sys.argv[4]
extra = dict(kv.split("=", 1) for kv in sys.argv[5:])
os.makedirs(outdir, exist_ok=True)
prof = os.path.join(outdir, f"{qid}-{mode}-{int(time.time())}.jsonl")
env = dict(os.environ, PROF_OUT=prof, NODE_OPTIONS=f"--import={HOOK}", **extra)
if mode in ("cold", "coldall"):
  drop(glob.glob(STORE + "/wirecat.db*"))
if mode == "coldall":
  drop([f for pat in (STORE + "/models/text/embeddinggemma/**/*", STORE + "/models/text/mmarco/**/*",
                      STORE + "/models/runtime/**/*", PACKAGES + "/@wirecat+*/**/*")
        for f in glob.glob(pat, recursive=True)])
load = os.getloadavg()[0]
t = time.time()
p = subprocess.Popen(["wcat", "search", "all", queries[qid], "--compact"], env=env,
                     stdout=open(prof + ".out", "w"), stderr=open(prof + ".err", "w"))
peak = 0
while p.poll() is None:
  peak = max(peak, tree_read(p.pid))
  time.sleep(0.05)
print(f"{qid}\t{mode}\t{time.time() - t:.2f}s\ttree_read={peak / 1e6:.0f}MB\tload={load:.1f}\t{prof}", flush=True)
