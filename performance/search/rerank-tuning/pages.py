"""Reranker study, real CLI passes (2026-12-13): idea6's jail (network unshared, store through a throwaway overlay) on
the knobs build, with mMARCO, the meaning engines and the native ONNX runtime bound read-only. idea6.py and
builds.json are not edited: the build is registered in memory here.

  python3 -I pages.py <label> <page|msgs> '<env json>' [qid,qid…]

env json: {} = switch off; {"WIRECAT_EXPERIMENT_RERANK": "1", "WIRECAT_EXPERIMENT_RERANK_DEPTH": "30", …}.
A msgs pass with the switch on also dumps the reranker's pairs to OUT/dump-<label>/ (private).
Writes OUT/<label>/<qid>.json (private).
"""
import json
import sys
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402

HERE = Path("/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr2")
PREFIX = ROOT / "tools/wcat-fold-ac1bbba-c016a8d-reused"
STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
MMARCO = STATE / "models/text/mmarco"
ENGINES = STATE / "engines"
RUNTIME = STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"
COMMANDS = {"page": idea6.PAGE, "msgs": idea6.MSGS}
idea6.OUT = HERE / "out"


def main() -> None:
  label, command, env_json = sys.argv[1:4]
  only = sys.argv[4] if len(sys.argv) > 4 else None
  env = json.loads(env_json)
  if command == "msgs" and env.get("WIRECAT_EXPERIMENT_RERANK") == "1":
    env["WIRECAT_EXPERIMENT_RERANK_DUMP"] = f"/out/dump-{label}"
  idea6.BUILDS[label] = {"prefix": PREFIX, "bin": PREFIX / "node_modules/.bin", "env": env}
  idea6.LABELS[label] = (label, False, COMMANDS[command])
  plain = idea6.jail

  def jail(build: str, mask: bool, inner: list[str]) -> list[str]:
    args = plain(build, mask, inner)
    extra = ["--ro-bind", str(MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
    for name in ("@wirecat", "@huggingface"):
      extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
    extra += ["--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
    i = args.index("--chdir")
    return [*args[:i], *extra, *args[i:]]

  idea6.jail = jail
  idea6.run(label, only)


if __name__ == "__main__":
  main()
