"""Ruling C of the `later:` gate (2026-12-11): search time on the owner's store, paired per question. Each question runs
base, C, C, base back to back, each in its own idea6 jail (store through a throwaway overlay, no network), so load drift
cancels per question. Prints totals only; pages are not kept.

  python3 -I lgc_paired.py [count]
"""
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "retrieval-lanes"))
import idea6  # noqa: E402

BASE = ROOT / "tools/wcat-fold-8f4d9fa-862bfb5-reused"
GATED = ROOT / "tools/wcat-lgc-c"


def once(build: str, query: str) -> float:
  started = time.monotonic()
  subprocess.run(idea6.jail(build, False, ["/opt/wcat-bin/wcat", "search", "all", query, "--compact"]),
                 capture_output=True, timeout=300, check=True)
  return time.monotonic() - started


def main() -> None:
  idea6.BUILDS["lgcbase"] = {"prefix": BASE, "bin": Path(f"{BASE}-bin")}
  idea6.BUILDS["lgcc"] = {"prefix": GATED, "bin": Path(f"{GATED}-bin")}
  count = int(sys.argv[1]) if len(sys.argv) > 1 else 20
  diffs, noise, base_all = [], [], []
  for n, q in enumerate(json.loads((idea6.OUT / "questions.json").read_text())[:count], 1):
    b1, c1, c2, b2 = (once(b, q["query"]) for b in ("lgcbase", "lgcc", "lgcc", "lgcbase"))
    diffs.append((c1 + c2 - b1 - b2) / 2)
    noise.append(b2 - b1)
    base_all.append((b1 + b2) / 2)
    if n % 5 == 0:
      print(f"{n}/{count}", flush=True)
  print(f"{count} questions: base median {statistics.median(base_all):.2f} s; C minus base median "
        f"{statistics.median(diffs):+.3f} s, mean {statistics.mean(diffs):+.3f} s; base twice median "
        f"{statistics.median(noise):+.3f} s, mean {statistics.mean(noise):+.3f} s")


if __name__ == "__main__":
  main()
