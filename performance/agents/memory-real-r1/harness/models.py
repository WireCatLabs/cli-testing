"""Every rival at its best on Russian chats (lead ruling NEED-1 B, 2026-12-07): Basic Memory and MemPalace move from their
English defaults (bge-small-en-v1.5, all-MiniLM-L6-v2) to EmbeddingGemma 300M, the multilingual model wcat and qmd
already use. Each tool loads it through its own documented setting, so all four rows share one embedder.

The setting lives in the store's own config (Basic Memory: home/.basic-memory/config.json; MemPalace:
home/.config/mempalace/config.json), which the session mounts: a query is embedded with the model the build used.
Models were downloaded once with network (2026-12-07); builds and sessions run with HF_HUB_OFFLINE=1 and no network.

Imported by build_rivals.py and pilot.py; it patches round 3's tool and rival definitions in place.
"""
import dataclasses
import os
from pathlib import Path
from typing import Any

from wcatbench.pipeline import memory_r3 as r3
from wcatbench.pipeline import memory_r3_local as local_

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
# MemPalace fetches its EmbeddingGemma (onnx-community q8) through huggingface_hub into HF_HOME.
MP_HF = ROOT / "tools" / "mp-hf"
OFFLINE = {"HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "ORT_DISABLE_TELEMETRY": "1"}

BM_MODEL = "google/embeddinggemma-300m"
# fastembed adds no prefixes; these are the model card's, as fastembed's model list prints them.
BM_SETTINGS = {
  "semantic_embedding_model": BM_MODEL,
  "semantic_embedding_dimensions": "768",
  "semantic_embedding_document_prefix": "title: none | text: ",
  "semantic_embedding_query_prefix": "task: search result | query: ",
  # The 0.55 default fits bge-small's scale. EmbeddingGemma scores right matches around 0.2-0.35 (synthetic check,
  # 2026-12-07), so 0.55 dropped every semantic hit; 0.0 (documented: "disables filtering") keeps the ranked list, as
  # qmd and MemPalace return theirs.
  "semantic_min_similarity": "0.0",
}


def bm_build(root: Path, view: Path) -> dict[str, Any]:
  (root / "home").mkdir(parents=True, exist_ok=True)
  for key, value in BM_SETTINGS.items():
    local_.run(local_.BM_TOOL, root, str(local_.BM), "config", "set", key, value)
  return local_.bm_build(root, view)


def mp_build(root: Path, view: Path) -> dict[str, Any]:
  cache = root / "home" / ".cache"
  cache.mkdir(parents=True, exist_ok=True)
  if not (cache / "chroma").exists():
    (cache / "chroma").symlink_to(local_.MP_CHROMA, target_is_directory=True)
  if not (view / "mempalace.yaml").exists():
    local_.run(
      local_.MP_TOOL, root, str(local_.MEMPALACE), "init", str(view), "--yes", "--no-llm",
      "--embedding-model", "embeddinggemma",
    )
  return local_.mp_build(root, view)


def bm_env(root: Path) -> dict[str, str]:
  return local_.bm_env(root) | OFFLINE


def mp_env(root: Path) -> dict[str, str]:
  return local_.mp_env(root) | OFFLINE | {"HF_HOME": str(MP_HF)}


local_.BM_TOOL = dataclasses.replace(
  local_.BM_TOOL,
  settings=local_.BM_TOOL.settings | {k: v for k, v in BM_SETTINGS.items()} | {"network": "HF_HUB_OFFLINE=1"},
  env=bm_env, build=bm_build,
)
local_.MP_TOOL = dataclasses.replace(
  local_.MP_TOOL,
  settings=local_.MP_TOOL.settings | {
    "embedding_model": "embeddinggemma (init --embedding-model; onnx-community/embeddinggemma-300m-ONNX q8, 384 dims)",
    "network": "HF_HUB_OFFLINE=1",
  },
  env=mp_env, build=mp_build,
)
local_.LOCAL_TOOLS.update({t.name: t for t in (local_.BM_TOOL, local_.MP_TOOL)})

r3.LOCAL_RIVALS["bm"] = dataclasses.replace(r3.LOCAL_RIVALS["bm"], env=(*r3.LOCAL_RIVALS["bm"].env, ("HF_HUB_OFFLINE", "1")))
r3.LOCAL_RIVALS["mempalace"] = dataclasses.replace(
  r3.LOCAL_RIVALS["mempalace"],
  caches=(*r3.LOCAL_RIVALS["mempalace"].caches, MP_HF),
  env=(*r3.LOCAL_RIVALS["mempalace"].env, ("HF_HOME", str(MP_HF)), ("HF_HUB_OFFLINE", "1")),
)
r3.RIVAL_OF_KIND.clear()
r3.RIVAL_OF_KIND.update({rival.kind: rival for rival in r3.LOCAL_RIVALS.values()})
