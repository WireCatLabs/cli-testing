"""Time a read-only `search all` with chosen file groups pushed out of the OS file cache first.

Prints timings and how many MB of the store were cached before and after each run, never a hit.
Usage: python3 cold.py <rounds> <mode>[,<mode>...] -- <command...>
Modes: warm (nothing evicted), db (the store), models (text model, runtime, engines), code (installed packages), all.
WIRECAT_DATA is the data folder (default ~/.local/share/WireCat); PNPM_GLOBAL the pnpm global packages folder.
"""
import os
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DATA = os.environ.get("WIRECAT_DATA", os.path.join(HOME, ".local/share/WireCat"))
PNPM_GLOBAL = os.environ.get("PNPM_GLOBAL", os.path.join(HOME, ".local/share/pnpm/global/5/.pnpm"))
GROUPS = {
    "db": [os.path.join(DATA, name) for name in ("wirecat.db", "wirecat.db-wal", "wirecat.db-shm")],
    "models": [os.path.join(DATA, "models/text/e5-small"), os.path.join(DATA, "models/runtime"),
               os.path.join(DATA, "engines")],
    "code": [PNPM_GLOBAL],
}


def files(paths):
    for path in paths:
        if os.path.isfile(path):
            yield path
        elif os.path.isdir(path):
            for root, _, names in os.walk(path):
                for name in names:
                    full = os.path.join(root, name)
                    if os.path.isfile(full) and not os.path.islink(full):
                        yield full


def evict(paths):
    # POSIX_FADV_DONTNEED drops clean cached pages of a file without root and without changing it.
    for path in files(paths):
        try:
            fd = os.open(path, os.O_RDONLY)
        except OSError:
            continue
        try:
            os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
        finally:
            os.close(fd)


def cached_mb(group):
    paths = list(files(GROUPS[group]))
    total = 0
    for at in range(0, len(paths), 200):
        out = subprocess.run(["fincore", "-b", "-n", "-o", "RES", *paths[at:at + 200]], capture_output=True, text=True)
        total += sum(int(x) for x in out.stdout.split() if x.isdigit())
    return total / 2**20


def main():
    rounds, modes = int(sys.argv[1]), sys.argv[2].split(",")
    command = sys.argv[sys.argv.index("--") + 1:]
    print("mode,round,seconds,store_mb_cached_before,store_mb_cached_after")
    for mode in modes:
        for n in range(rounds):
            for group in (GROUPS if mode == "all" else [] if mode == "warm" else [mode]):
                evict(GROUPS[group])
            before = cached_mb("db")
            start = time.monotonic()
            subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            took = time.monotonic() - start
            print(f"{mode},{n + 1},{took:.2f},{before:.0f},{cached_mb('db'):.0f}", flush=True)


main()
