"""Writes a fold prefix's relocated wrappers (as fold_prepare.py does) without fold_gate's check, which needs every
worktree: tg-cli's is gone and build_fold_prefix.py reuses its tarball and checks the installed cli-core itself.

  wcatbench/.venv/bin/python -I fold_wrappers.py <prefix>
"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402

prefix = Path(sys.argv[1])
r3.relocated_bin(prefix, prefix.with_name(prefix.name + "-bin"))
print("wrappers:", sorted(p.name for p in prefix.with_name(prefix.name + "-bin").iterdir()))
