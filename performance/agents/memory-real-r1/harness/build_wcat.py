"""A wcat store from one slice's Telegram Desktop export, the way round 3 built wcat-b (memory_r3_stores.R3WcatBuild):
`tg personal store import` of the exporting account, `tg personal import result.json --yes`, conversations rebuild and
embed with the shipped local model, `wcat sync` until nothing is left. Every step runs in a jail with no network; only
`models download embeddinggemma` has it, and the model is hard-linked from the round-3 shared copy first, so that step
only checks it. Store under stores/<slice>/wcat/store.

  heavy --name real-r1-wcat-build "wcatbench/.venv/bin/python -I build_wcat.py pilot"
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
SRC = ROOT / "wcatbench" / "src"
PREFIX = ROOT / "tools" / "wcat-pilot"
WRAPPERS = ROOT / "tools" / "wcat-pilot-bin"
MODELS = Path(os.environ["WCAT_MODELS_DIR"])
PROFILE = "personal"

sys.path.insert(0, str(SRC))
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "disabled:"
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402
from wcatbench.pipeline import memory_r3_stores as stores_  # noqa: E402

name = sys.argv[1]
data = ROOT / "data" / name
native = data / "native"
if not native.exists():
  native.mkdir(mode=0o700)
  for rel in ("telegram/DataExport/result.json", "setup/telegram-account.json"):
    (native / rel).parent.mkdir(parents=True, exist_ok=True)
    os.link(data / rel, native / rel)
  records = [json.loads(line) for line in (data / "records.jsonl").open()]
  imports = [
    {"kind": "setup", "account": "telegram", "profile": PROFILE, "path": None, "records": [],
     "command": ["tg", "{profile}", "config", "set", "limit", "20"]},
    {"kind": "setup", "account": "telegram", "profile": PROFILE, "path": "setup/telegram-account.json", "records": [],
     "command": ["tg", "{profile}", "store", "import", "{path}", "--yes"]},
    {"kind": "telegram", "account": "telegram", "profile": PROFILE, "path": "telegram/DataExport/result.json",
     "records": [f"{r['chat']}:{r['id']}" for r in records], "command": ["tg", "{profile}", "import", "{path}", "--yes"]},
  ]
  (native / "imports.json").write_text(json.dumps(imports))
# The build runs in the owner's time zone, as his own machine would.
stores_.BUILD_ENV = stores_.BUILD_ENV | {"TZ": "Europe/Madrid"}
r3.relocated_bin(PREFIX, WRAPPERS)
store = ROOT / "stores" / name / "wcat" / "store"
store.parent.mkdir(parents=True, exist_ok=True)
build = stores_.R3WcatBuild(store, PREFIX, WRAPPERS, r2.NODE, None, MODELS)
export = json.loads((data / "export.json").read_text())
built = build.build(native, {"corpus": str(data / "telegram/DataExport/result.json"),
                             "md5": export["sha256"]["result.json"]})
r2.settle(store / "home" / ".local/share/WireCat" / "wirecat.db")
print(json.dumps({k: built.get(k) for k in ("entries", "records_expected", "seconds")}))
for step in built.get("steps", []):
  print(json.dumps(step)[:300])
