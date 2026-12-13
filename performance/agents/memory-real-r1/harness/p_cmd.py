"""Runs one wcat command of a build inside idea6's jail (store through a throwaway overlay, no network) and checks the
store copy is unchanged. For following a printed `# next:` step by hand (NEED-51, 2026-12-11).

  python3 -I p_cmd.py <build> <wcat args…>
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "retrieval-lanes"))
import idea6  # noqa: E402

stat = idea6.STORE_DB.stat()
before = (stat.st_size, stat.st_mtime_ns)
subprocess.run(idea6.jail(sys.argv[1], False, ["/opt/wcat-bin/wcat", *sys.argv[2:]]), timeout=300)
stat = idea6.STORE_DB.stat()
print("store unchanged" if (stat.st_size, stat.st_mtime_ns) == before else "STORE CHANGED", file=sys.stderr)
