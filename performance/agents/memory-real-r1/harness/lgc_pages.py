"""Ruling C of the `later:` gate (2026-12-11): the 65 owner questions' `--compact` pages with #3918's head (8f4d9fa)
and with the C build (the same install, cli-core's dist from feat/later-gate), in idea6's jail (store through a
throwaway overlay, no network). Passes run A B B A, one question at a time, so drift on the shared machine cancels.
Writes pages under reviews/idea6/lgc-*-page (private); idea6 prints the run lines.

  python3 -I lgc_pages.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "retrieval-lanes"))
import idea6  # noqa: E402

BASE = ROOT / "tools/wcat-fold-8f4d9fa-862bfb5-reused"
GATED = ROOT / "tools/wcat-lgc-c"
PASSES = (("lgc-base1-page", "lgcbase"), ("lgc-c1-page", "lgcc"), ("lgc-c2-page", "lgcc"), ("lgc-base2-page", "lgcbase"))


def main() -> None:
  idea6.BUILDS["lgcbase"] = {"prefix": BASE, "bin": Path(f"{BASE}-bin")}
  idea6.BUILDS["lgcc"] = {"prefix": GATED, "bin": Path(f"{GATED}-bin")}
  for label, build in PASSES:
    idea6.LABELS[label] = (build, False, idea6.PAGE)
    idea6.run(label, None)


if __name__ == "__main__":
  main()
