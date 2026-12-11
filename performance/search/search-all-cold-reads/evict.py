"""Drops the store, its WAL and the model files from the page cache (posix_fadvise DONTNEED, no root)."""
import os, sys
from pathlib import Path
STORE = Path.home() / ".local/share/WireCat"
paths = [STORE / "wirecat.db", STORE / "wirecat.db-wal", *sorted((STORE / "models").rglob("*"))]
for path in paths:
  if path.is_file():
    fd = os.open(path, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)
