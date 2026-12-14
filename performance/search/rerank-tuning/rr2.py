"""Reranker tuning (2026-12-13): Core's own reranker code scores the 65 keyed questions' top-50 message pairs in
idea6's jail (network unshared, models bound read-only), then fusion variants are computed from the saved scores.

  python3 -I rr2.py prep                                 copy the pair files and keys into OUT (private, 0700)
  python3 -I rr2.py score <label> <pairs> <model> [threads] [wasm]
                                                          model: a key of MODELS
  python3 -I rr2.py sim <label> [<label>…]               variant table for those score labels (totals only)
  python3 -I rr2.py breakdown <prefix> <threads> <none|save|use|nospin> <seq|batch<N>|par<N>> <pair files…>
                                                          one fresh process: load and scoring times (breakdown.mjs)

Per-question files stay in OUT; the tables print totals and the ids of questions that lost a key.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402

HERE = Path("/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr2")
OUT = HERE / "out"
OLD = Path("/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr/out")
PREFIX = ROOT / "tools/wcat-fold-f710a2c-c016a8d-reused"
STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
ENGINES = STATE / "engines"
RUNTIME = STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"
MODELS = {
  "mmarco": (STATE / "models/text/mmarco", "onnx/model_quint8_avx2.onnx", 512),
}
EXTRA_MODELS = HERE / "models.json"
if EXTRA_MODELS.exists():
  for key, (folder, onnx, max_tokens) in json.loads(EXTRA_MODELS.read_text()).items():
    MODELS[key] = (Path(folder), onnx, max_tokens)
idea6.OUT = OUT


def prep() -> None:
  OUT.mkdir(mode=0o700, exist_ok=True)
  for name in ("questions.json", "keys-resolved.json"):
    shutil.copy2(OLD / name, OUT / name)
  if not (OUT / "pairs-base").exists():
    shutil.copytree(OLD / "pairs", OUT / "pairs-base")
  print("prepared", len(list((OUT / "pairs-base").iterdir())), "pair files")


def score(label: str, pairs: str, model: str, threads: str | None, wasm: bool) -> int:
  folder, onnx, max_tokens = MODELS[model]
  idea6.BUILDS["rr2"] = {"prefix": PREFIX, "bin": Path(str(PREFIX) + "-bin"), "env": {}}
  spec = json.dumps({"id": model, "onnx": onnx, "maxTokens": max_tokens})
  inner = ["/opt/node/bin/node", "/opt/rr2/score.mjs", label, pairs, spec, *([threads] if threads else [])]
  args = idea6.jail("rr2", False, inner)
  extra = ["--ro-bind", str(HERE / "score.mjs"), "/opt/rr2/score.mjs",
           "--ro-bind", str(folder), f"{idea6.INSIDE_MODELS}/text/{model}"]
  for name in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  if not wasm:
    extra += ["--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
  i = args.index("--chdir")
  return subprocess.run([*args[:i], *extra, *args[i:]]).returncode


def breakdown(prefix: str, rest: list[str]) -> int:
  root = ROOT / "tools" / prefix
  idea6.BUILDS["rr2"] = {"prefix": root, "bin": root / "node_modules/.bin", "env": {}}
  inner = ["/opt/node/bin/node", "/opt/rr2/breakdown.mjs", *rest]
  args = idea6.jail("rr2", False, inner)
  folder = MODELS["mmarco"][0]
  extra = ["--ro-bind", str(HERE / "breakdown.mjs"), "/opt/rr2/breakdown.mjs",
           "--ro-bind", str(folder), "/opt/models/text/mmarco",
           "--ro-bind", str(RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{RUNTIME.name}"]
  for name in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  i = args.index("--chdir")
  return subprocess.run([*args[:i], *extra, *args[i:]]).returncode


if __name__ == "__main__":
  command = sys.argv[1]
  if command == "breakdown":
    sys.exit(breakdown(sys.argv[2], sys.argv[3:]))
  if command == "prep":
    prep()
  elif command == "score":
    rest = sys.argv[2:]
    wasm = "wasm" in rest
    rest = [r for r in rest if r != "wasm"]
    sys.exit(score(rest[0], rest[1], rest[2], rest[3] if len(rest) > 3 else None, wasm))
  elif command == "sim":
    import sim
    sim.main(sys.argv[2:])
