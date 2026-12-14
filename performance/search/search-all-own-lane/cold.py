"""Cold `search all` end to end: drops the store from the page cache, runs each wcat build, prints wall time and the
bytes its process tree read from disk.

  python3 -I cold.py <query> <reps> <label>=<wcat binary> [<label>=<wcat binary> ...]
"""
import glob, os, subprocess, sys, time

STORE_DIR = os.path.expanduser("~/.local/share/WireCat")


def drop():
  for f in glob.glob(STORE_DIR + "/wirecat.db*"):
    fd = os.open(f, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)


def tree_read(pid):
  total = 0
  kids = open(f"/proc/{pid}/task/{pid}/children").read().split()
  for p in [pid] + [int(c) for c in kids]:
    try:
      total += int(next(l for l in open(f"/proc/{p}/io") if l.startswith("read_bytes")).split()[1])
    except OSError:
      pass
  return total


query, reps = sys.argv[1], int(sys.argv[2])
builds = [arg.split("=", 1) for arg in sys.argv[3:]]
for i in range(reps):
  for label, binary in builds:
    drop()
    load = os.getloadavg()[0]
    started = time.time()
    p = subprocess.Popen([binary, "search", "all", query, "--compact"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    peak = 0
    while p.poll() is None:
      try:
        peak = max(peak, tree_read(p.pid))
      except OSError:
        pass
      time.sleep(0.1)
    print(f"{label}\tcold\t{time.time() - started:.1f}s\tread={peak / 1e6:.0f}MB\tload={load:.1f}", flush=True)
