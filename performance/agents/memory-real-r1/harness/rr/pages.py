"""NEED-64 free checks (2026-12-13): idea6's jail on the rerank prefix, with the mMARCO model, the meaning engines and,
for the native arm, the native ONNX runtime bound read-only inside. Network stays unshared. idea6.py and builds.json
are not edited: the builds are registered in memory here.

  python3 -I pages.py <label> <off|on> <native|wasm> <page|pjson|msgs> [qid,qid…]

Writes idea6's OUT/<label>/<qid>.json (private, as every idea6 label).
"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402

PREFIX = ROOT / "tools/wcat-fold-9183193-c016a8d-reused"
STATE = Path(os.environ["WCAT_AUDIT_STORE"]) / "wirecat-state"
MMARCO = STATE / "models/text/mmarco"
ENGINES = STATE / "engines"
RUNTIME = STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"
COMMANDS = {
  "page": idea6.PAGE,
  "pjson": [*idea6.PAGE[:-1], "--json"],
  "msgs": idea6.MSGS,
  # Peak memory of one call: GNU time's report is the end of the stderr idea6_inner keeps.
  "timed": ["/usr/bin/time", "-v", *idea6.PAGE],
}


def main() -> None:
  label, switch, engine, command = sys.argv[1:5]
  only = sys.argv[5] if len(sys.argv) > 5 else None
  env = {"WIRECAT_EXPERIMENT_RERANK": "1"} if switch == "on" else {}
  idea6.BUILDS[label] = {"prefix": PREFIX, "bin": Path(str(PREFIX) + "-bin"), "env": env}
  idea6.LABELS[label] = (label, False, COMMANDS[command])
  plain = idea6.jail

  def jail(build: str, mask: bool, inner: list[str]) -> list[str]:
    args = plain(build, mask, inner)
    extra = ["--ro-bind", str(MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
    for name in ("@wirecat", "@huggingface"):
      extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
    if engine == "native":
      extra += ["--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
    i = args.index("--chdir")
    return [*args[:i], *extra, *args[i:]]

  idea6.jail = jail
  idea6.run(label, only)


if __name__ == "__main__":
  main()
