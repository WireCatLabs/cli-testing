"""W4 batches (NEED-76): the free page pass on the W4 build, with the reranker model, its engines and the native ONNX
runtime bound read-only as the reranker study did (scratchpad rr2/pages.py). No model call.

  python3 -I w4_pages.py <label> '<env json>' <qid,qid,…>

  w4c-page  '{}'                                     the control's page (switch unset, reranking on by default)
  w4w-page  '{"WIRECAT_EXPERIMENT_HINTS": "off"}'    W4's page

Writes reviews/idea6/<label>/<qid>.json (private); compare with sv_compare.py.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

# W4_PREFIX names another prefix under tools/ (the replies-under-a-hit fix, 2026-12-15); unset, the pinned build.
PREFIX = ROOT / "tools" / os.environ.get("W4_PREFIX", "wcat-w4-2d8b113-6d25aa3")
STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
MMARCO = STATE / "models/text/mmarco"
ENGINES = STATE / "engines"
RUNTIME = STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"


def main() -> None:
  label, env_json, only = sys.argv[1:4]
  idea6.BUILDS[label] = {"prefix": PREFIX, "bin": PREFIX / "node_modules/.bin", "env": json.loads(env_json)}
  idea6.LABELS[label] = (label, False, idea6.PAGE)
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
