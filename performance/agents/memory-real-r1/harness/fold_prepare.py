"""Checks a fold prefix with the version gate and writes its relocated wrappers (as RealRound.install does), so the
free checks can run it before any session.

  wcatbench/.venv/bin/python -I fold_prepare.py <prefix>
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
sys.path.insert(0, str(HERE))
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402

import fold_gate  # noqa: E402

prefix = Path(sys.argv[1])
print(json.dumps(fold_gate.check(prefix)))
r3.relocated_bin(prefix, prefix.with_name(prefix.name + "-bin"))
print("wrappers:", sorted(p.name for p in prefix.with_name(prefix.name + "-bin").iterdir()))
