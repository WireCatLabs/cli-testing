"""qmd 2.9.0, Basic Memory 1.0.0 and MemPalace 3.12.0 over one slice's chat-day Markdown (export.py's md/), each on its
own copy, with round 3's pinned installs and build steps (memory_r3_local: QMD_TOOL, BM_TOOL, MP_TOOL, defaults as
shipped). Run it in a bwrap with no network (`unshare -rn` is refused on this machine). Writes
stores/<slice>/<row>/build.json with how many Markdown files each tool holds text for.

  heavy --name real-r1-rivals "bwrap --unshare-net --bind / / --dev /dev --proc /proc \
    wcatbench/.venv/bin/python -I build_rivals.py pilot [qmd basic-memory mempalace]"
"""
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402
from wcatbench.pipeline import memory_r3_local as local_  # noqa: E402

sys.path.insert(0, str(HERE))
import models  # noqa: E402,F401  # EmbeddingGemma for Basic Memory and MemPalace (NEED-1 B)

name, *wanted = sys.argv[1:]
data = ROOT / "data" / name
source = data / "md"
manifest = json.loads((data / "md.manifest.json").read_text())
before = r3.native_digest(source)
for tool_name in wanted or list(local_.LOCAL_TOOLS):
  tool = local_.LOCAL_TOOLS[tool_name]
  root = ROOT / "stores" / name / tool.row
  if (root / "build.json").exists():
    print(json.dumps({"tool": tool.name, "skipped": "built"}))
    continue
  root.mkdir(parents=True, exist_ok=True)
  view = root / local_.VIEW
  given = local_.copy_view(source, view)
  started = time.monotonic()
  result = tool.build(root, view)
  seconds = round(time.monotonic() - started)
  held = tool.export(root, view)
  indexed = sum(1 for f in manifest if held.get(f, "").strip())
  built = {
    "tool": tool.name, "row": tool.row, "version": tool.version, "settings": tool.settings, "source": str(source),
    "source_sha256": before, "given_by_extension": given, "md_files": len(manifest), "md_files_indexed": indexed,
    "indexed_characters": sum(len(t) for t in held.values()), "seconds": seconds, "load_end": os.getloadavg(),
    "at": datetime.now(UTC).isoformat(), "network": "none (bwrap --unshare-net)",
  } | result
  (root / "build.json").write_text(json.dumps(built, ensure_ascii=False, indent=1))
  print(json.dumps({k: built[k] for k in ("tool", "md_files", "md_files_indexed", "indexed_characters", "seconds")}))
if r3.native_digest(source) != before:
  sys.exit("a tool changed the shared Markdown folder")
