"""How much of the store one run read: total pread bytes and distinct 4 KB pages, from `strace -f -e pread64,openat`.

Usage: strace -f -qq -e trace=pread64,openat -o run.txt node <wcat-wirecat.js> search all ok --limit 10 --compact
       python3 reads.py run.txt [more.txt...]
"""
import re
import sys

for path in sys.argv[1:]:
    fd, total, pages = None, 0, set()
    for line in open(path, errors="replace"):
        opened = re.search(r'openat\(AT_FDCWD, "([^"]+)".*= (\d+)$', line)
        if opened and opened.group(1).endswith("/wirecat.db"):
            fd = opened.group(2)
            continue
        read = re.search(r"pread64\((\d+), .*?, (\d+), (\d+)\) = (\d+)", line)
        if read and read.group(1) == fd:
            total += int(read.group(4))
            pages.add(int(read.group(3)) // 4096)
    print(f"{path.rsplit('/', 1)[-1]}: {total / 2**20:.0f} MB read, {len(pages) * 4096 / 2**20:.0f} MB distinct")
