"""Pair files for bench.mjs (2026-12-13): ab.py's `pairs` step on the off arm's message lists (reviews/idea6/rr0-msgs),
written to $WCAT_RR_OUT/pairs (private, 0700). The simulation's own out/ folder is gone.

  python3 -I make_pairs.py
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ab  # noqa: E402

ab.OUT.mkdir(mode=0o700, exist_ok=True)
source = Path(os.environ["WCAT_REAL_R1_DIR"]) / "reviews/idea6"
for name in ("questions.json", "keys-resolved.json"):
  shutil.copy2(source / name, ab.OUT / name)
target = ab.OUT / "p1-msgs"
if not target.exists():
  shutil.copytree(source / "rr0-msgs", target)
ab.pairs()
