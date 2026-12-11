"""Search time of two wcat builds, paired per question: base, C, C, base back to back, so load drift cancels.

  python3 paired_time.py <base prefix> <C prefix> <store copy> <questions.json> [--count 10]

A prefix holds `node_modules/.bin/wcat-wirecat`; the store copy holds `home/.local/share/WireCat` and is a copy, never
the original. Each run has no network (`bwrap --unshare-net`) and no D-Bus. Runs with `later` on, then with
`--no-later`. Prints totals only; pages are not kept.
"""

import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path


def main() -> None:
  base, gated, store, questions = map(Path, sys.argv[1:5])
  count = int(sys.argv[sys.argv.index("--count") + 1]) if "--count" in sys.argv else 10
  home = store / "home"
  node = shutil.which("node")
  if not node:
    sys.exit("node is not on PATH")
  env = {"PATH": f"{os.path.dirname(node)}:/usr/bin:/bin", "HOME": str(home),
         "XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
         "XDG_STATE_HOME": str(home / ".local/state"), "XDG_CACHE_HOME": str(home / ".cache"),
         "DBUS_SESSION_BUS_ADDRESS": "disabled:", "LANG": "C.UTF-8", "TZ": "UTC"}

  def once(prefix: Path, query: str, extra: list[str]) -> float:
    started = time.monotonic()
    subprocess.run(  # noqa: S603
      ["bwrap", "--die-with-parent", "--dev-bind", "/", "/", "--unshare-net", "--",
       str(prefix / "node_modules/.bin/wcat-wirecat"), "--wcat-dispatch", "search", "all", query, "--compact", *extra],
      env=env, cwd=store, capture_output=True, timeout=300, check=True)
    return time.monotonic() - started

  for extra in ([], ["--no-later"]):
    diffs, noise = [], []
    for q in json.loads(questions.read_text())[:count]:
      b1, c1, c2, b2 = (once(p, q["query"], extra) for p in (base, gated, gated, base))
      diffs.append((c1 + c2 - b1 - b2) / 2)
      noise.append(b2 - b1)
    print(f"{' '.join(extra) or 'later on'}: C minus base median {statistics.median(diffs):+.3f} s, "
          f"mean {statistics.mean(diffs):+.3f} s; base twice median {statistics.median(noise):+.3f} s", flush=True)


if __name__ == "__main__":
  main()
