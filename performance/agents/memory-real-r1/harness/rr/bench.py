"""NEED-64 latency (2026-12-13): bench.mjs in idea6's jail on the rerank prefix, the mMARCO model bound read-only and,
for the native arm, the native ONNX runtime. Reads the simulation's pair files (rr/out/pairs, private); prints timings
and memory only.

  python3 -I bench.py <native|wasm> [questions]
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402
from pages import ENGINES, MMARCO, PREFIX, RUNTIME  # noqa: E402

idea6.OUT = Path(os.environ["WCAT_RR_OUT"])
engine = sys.argv[1]
count = sys.argv[2] if len(sys.argv) > 2 else "20"
idea6.BUILDS["rrbench"] = {"prefix": PREFIX, "bin": Path(str(PREFIX) + "-bin"), "env": {}}
args = idea6.jail("rrbench", False, ["/opt/node/bin/node", "/opt/rr/bench.mjs", count])
extra = ["--ro-bind", str(HERE / "bench.mjs"), "/opt/rr/bench.mjs",
         "--ro-bind", str(MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
for name in ("@wirecat", "@huggingface"):
  extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
if engine == "native":
  extra += ["--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
i = args.index("--chdir")
sys.exit(subprocess.run([*args[:i], *extra, *args[i:]]).returncode)
