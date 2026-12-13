"""The wcat store as wirecat 3.10.48 / cli-core 3.17.5 ship it: build_wcat.py's steps with the default
`embeddinggemma-gpu` model (llama.cpp on the GPU through Vulkan) instead of the 4-bit ONNX file. The jail gets the GPU
device (/dev/dri) and the /sys paths the driver reads; nothing is hard-linked from the old ONNX model folder, so the
store holds the default model only and wcat picks it. Store under stores/<slice>/wcat-gpu/store.

  heavy --timeout <min> --name real-r1-wcat-gpu "wcatbench/.venv/bin/python -I build_wcat_gpu.py <slice>"
"""
import dataclasses
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
SRC = ROOT / "wcatbench" / "src"
PREFIX = ROOT / "tools" / "wcat-full"
WRAPPERS = ROOT / "tools" / "wcat-full-bin"
MODEL = "embeddinggemma-gpu"
GPU_DEVICES = ("/dev/dri",)
GPU_INFO = ("/sys/dev/char", "/sys/devices", "/sys/class/drm")

sys.path.insert(0, str(SRC))
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "disabled:"
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402
from wcatbench.pipeline import memory_r3_stores as stores_  # noqa: E402


class GpuBuild(stores_.R3WcatBuild):
  def jail(self, native, network=False):
    return dataclasses.replace(super().jail(native, network), devices=GPU_DEVICES, device_info=GPU_INFO)

  def run(self, native, args, network=False, timeout=7200):
    # The harness downloads the old default by name; the shipped default is the GPU model.
    if args == ["models", "download", "embeddinggemma"]:
      args = ["models", "download", MODEL]
    return super().run(native, args, network, timeout)


name = sys.argv[1]
data = ROOT / "data" / name
# native-split: split_export.py's parts under tg's 256 MB import cap (the full slice's result.json is 639 MB).
native = data / (sys.argv[2] if len(sys.argv) > 2 else "native")
PROFILE = "personal"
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
stores_.BUILD_ENV = stores_.BUILD_ENV | {"TZ": "Europe/Madrid"}
r3.relocated_bin(PREFIX, WRAPPERS)
store = ROOT / "stores" / name / "wcat-gpu" / "store"
store.parent.mkdir(parents=True, exist_ok=True)
build = GpuBuild(store, PREFIX, WRAPPERS, r2.NODE, None, None)
export = json.loads((data / "export.json").read_text())
built = build.build(native, {"corpus": str(data / "telegram/DataExport/result.json"),
                             "md5": export["sha256"]["result.json"]})
r2.settle(store / "home" / ".local/share/WireCat" / "wirecat.db")
print(json.dumps({k: built.get(k) for k in ("entries", "records_expected", "seconds")}))
for step in built.get("steps", []):
  print(json.dumps(step)[:300])
