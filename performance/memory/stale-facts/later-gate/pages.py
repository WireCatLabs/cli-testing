"""Save one `wcat search all '<question>' --compact` page per question, for gate.py.

  python3 pages.py <wcat prefix> <store copy> <questions.json> <out dir> [--workers 4]

`<wcat prefix>` holds `node_modules/.bin/wcat-wirecat`; `<store copy>` holds `home/.local/share/WireCat` and is a
copy, never the original. Each run has the copy as HOME, no network (`bwrap --unshare-net`) and no D-Bus, so it reaches no
keyring and no service. Writes `<qid>.json` as `{"exit", "seconds", "stdout", "stderr"}`; a page already saved is kept.
"""

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def main() -> None:
  prefix, store, questions, out = map(Path, sys.argv[1:5])
  workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
  out.mkdir(parents=True, exist_ok=True)
  home = store / "home"
  env = {"PATH": f"{prefix}/node_modules/.bin:/usr/local/bin:/usr/bin:/bin", "HOME": str(home),
         "XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
         "XDG_STATE_HOME": str(home / ".local/state"), "XDG_CACHE_HOME": str(home / ".cache"),
         "DBUS_SESSION_BUS_ADDRESS": "disabled:", "LANG": "C.UTF-8", "TZ": "UTC"}
  node = subprocess.run(["sh", "-c", "command -v node"], capture_output=True, text=True, check=True).stdout.strip()
  env["PATH"] = f"{Path(node).parent}:{env['PATH']}"
  todo = [q for q in json.loads(questions.read_text()) if not (out / f"{q['qid']}.json").exists()]

  def one(q: dict) -> None:
    started = time.monotonic()
    done = subprocess.run(  # noqa: S603
      ["bwrap", "--die-with-parent", "--dev-bind", "/", "/", "--unshare-net", "--",
       str(prefix / "node_modules/.bin/wcat-wirecat"), "--wcat-dispatch", "search", "all", q["query"], "--compact"],
      env=env, cwd=store, capture_output=True, text=True, timeout=300, check=False)
    page = {"exit": done.returncode, "seconds": round(time.monotonic() - started, 2), "stdout": done.stdout,
            "stderr": done.stderr[-2000:]}
    (out / f"{q['qid']}.json").write_text(json.dumps(page))

  with ThreadPoolExecutor(workers) as pool:
    for n, _ in enumerate(pool.map(one, todo), 1):
      if n % 10 == 0:
        print(f"{n}/{len(todo)} pages", flush=True)
  print(f"done: {len(todo)} pages in {out}")


if __name__ == "__main__":
  main()
