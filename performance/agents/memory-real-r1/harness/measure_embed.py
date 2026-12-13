"""How fast wcat embeds, measured apart from the build (coordinator, 2026-12-07: "why is the full build 40 h?").

On a copy of the pilot wcat store, the EmbeddingGemma vectors of N chunks of one kind are deleted, then
`tg personal conversations rebuild --max-chunks N` puts them back in the build jail (no network), timed. The copy is
removed at the end. Prints the load average before and after; never any text.

  wcatbench/.venv/bin/python -I measure_embed.py <message|conversation> <n>
"""
import json
import os
import shutil
import subprocess
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "disabled:"
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r3_stores as stores_  # noqa: E402

PREFIX = ROOT / "tools" / "wcat-pilot"
WRAPPERS = ROOT / "tools" / "wcat-pilot-bin"
SOURCE = ROOT / "stores" / "pilot" / "wcat" / "store"
COPY = ROOT / "stores" / "measure-embed"
MODEL = "local:embeddinggemma:768"

kind, n = sys.argv[1], int(sys.argv[2])
if COPY.exists():
  sys.exit(f"{COPY} exists: remove it first")
share = "home/.local/share/WireCat"
shutil.copytree(SOURCE / "home", COPY / "home", ignore=shutil.ignore_patterns("wirecat.db*"))
source = sqlite3.connect(f"file:{SOURCE / share / 'wirecat.db'}?mode=ro", uri=True)
copy = sqlite3.connect(COPY / share / "wirecat.db")
source.backup(copy)
source.close()
copy.close()
listed = COPY / "hashes.json"
deleted = json.loads(subprocess.run(  # noqa: S603
  ["/usr/bin/python3", "-I", str(Path(__file__).resolve().parent / "measure_embed_delete.py"), str(COPY / share / "wirecat.db"), kind, str(n),
   str(listed)], capture_output=True, text=True, check=True).stdout)
hashes = json.loads(listed.read_text())
chars = deleted["avg_chunk_chars"]
native = ROOT / "data" / "pilot" / "native"
build = stores_.R3WcatBuild(COPY, PREFIX, WRAPPERS, r2.NODE)
load_before = os.getloadavg()
code, reply, seconds = build.run(native, ["tg", "personal", "conversations", "rebuild", "--max-chunks", str(n)])
load_after = os.getloadavg()
check = sqlite3.connect(f"file:{COPY / share / 'wirecat.db'}?mode=ro", uri=True)
back = check.execute(
  f"SELECT count(DISTINCT content_hash) FROM embeddings WHERE model = ? AND content_hash IN "
  f"({','.join('?' * len(hashes))})", (MODEL, *hashes)).fetchone()[0]
check.close()
shutil.rmtree(COPY)
print(json.dumps({
  "kind": kind, "deleted": len(hashes), "embedded_back": back, "avg_chunk_chars": round(chars or 0),
  "exit": code, "seconds": seconds, "per_second": round(back / seconds, 1) if seconds else None,
  "load_before": [round(x, 1) for x in load_before], "load_after": [round(x, 1) for x in load_after],
  "cpus": os.cpu_count(),
}))
