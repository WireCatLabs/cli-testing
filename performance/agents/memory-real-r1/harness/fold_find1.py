"""Free check before any model call (search-fold, 2026-12-09): stage 2's 35 saved `search all` calls rerun with
--compact on the real store, through find1_measure's jail (overlay store, no network), under stage 2's build and a
fold prefix. Prints totals per label only: exits, timeouts, median and max seconds, characters, lines, folds.

  python3 -I fold_find1.py run <label> [prefix]     label "s2" is tools/wcat-full; any other needs the prefix
  python3 -I fold_find1.py summary <label> [<label>…]
"""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find1_measure as f1  # noqa: E402

OUT = f1.OUT


def run(label: str, prefix: str | None) -> None:
  f1.VERSIONS[label] = (
    {"prefix": f1.ROOT / "tools/wcat-full", "bin": f1.ROOT / "tools/wcat-full-bin"} if label == "s2"
    else {"prefix": Path(prefix), "bin": Path(prefix + "-bin")}
  )
  (OUT / f"c-{label}").mkdir(mode=0o700, exist_ok=True)
  f1.VERSIONS[f"c-{label}"] = f1.VERSIONS[label]
  argv = f1.jail(f"c-{label}")
  argv[argv.index("/out/inner.py")] = "/out/inner_compact.py"
  started = time.time()
  proc = subprocess.run(argv, capture_output=True, text=True)
  print(f"{label}: exit {proc.returncode} in {time.time() - started:.0f} s; {proc.stderr[-300:] if proc.returncode else ''}")


def summary(labels: list[str]) -> None:
  for label in labels:
    cells = [json.loads(p.read_text()) for p in sorted((OUT / f"c-{label}").glob("*.json"))]
    ok = [c for c in cells if c["exit"] == 0]
    if not ok:
      print(label, "no results")
      continue
    secs = sorted(c["seconds"] for c in ok)
    print(json.dumps({
      "label": label, "n": len(cells), "exit!=0": len(cells) - len(ok),
      "timeouts": sum(c["exit"] == "timeout" for c in cells), "median_s": statistics.median(secs), "max_s": secs[-1],
      "chars_total": sum(c["chars"] for c in ok), "chars_median": statistics.median(c["chars"] for c in ok),
      "lines_median": statistics.median(c["lines"] for c in ok), "pages_with_folds": sum(c["folds"] > 0 for c in ok),
    }))


if __name__ == "__main__":
  if sys.argv[1] == "run":
    run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
  else:
    summary(sys.argv[2:])
