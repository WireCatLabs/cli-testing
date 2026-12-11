# Drops the given files, and every file under the given folders, from the page cache, so the next process reads
# them from disk: posix_fadvise(DONTNEED), as ../ann-in-sqlite/run.py does.
#
#   python3 -I drop.py <file or folder> [...]
import os
import sys


def drop(path):
    if os.path.isdir(path):
        for root, _, names in os.walk(path):
            for name in names:
                drop(os.path.join(root, name))
        return
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)


for target in sys.argv[1:]:
    drop(target)
