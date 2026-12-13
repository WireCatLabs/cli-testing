"""Agent sessions on the owner's real Telegram, with round 3's harness (wcatbench main 266408a: Hermes agent on the
Codex subscription, the jail, shims, call counting, transcripts) and this round's own data, stores, prompt and keys.
Nothing of round 3's folders is written: stores, runs, shims, launchers and rival launchers live under ROOT.

  .venv/bin/python -I pilot.py <slice> <run name> <qid,qid> [row,row]   (rows default: the three of stage 2)

Rows: wcat-b (3.10.48, store stores/<slice>/wcat-gpu), qmd-md, ceiling (grep over the export, never ranked);
basic-memory-md and mempalace-md stay defined for the pilot-1/2 record, not run in stage 2. Prints, per session, the row, qid, outcome, counted memory calls and seconds; never the answer.
"""
import dataclasses
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
os.environ["WCATBENCH_R3_STORES"] = str(ROOT / "stores")
os.environ["WCATBENCH_R3_RUNS"] = str(ROOT / "runs")
os.environ["WCATBENCH_R3_DATA"] = str(ROOT / "data")
os.environ["WCATBENCH_R3_SHIMS"] = str(ROOT / "tools" / "shim")
# Round 3's shared tools folder (~/.cache/wcat-bench2/tools) was removed in the owner's disk cleanup (2026-12-08
# evening). Rebuilt here: the session python (build_pyx, same pins) and qmd 2.9.0 with its three models (`qmd pull`).
os.environ["WCATBENCH_R3_PYX"] = str(ROOT / "tools" / "pyx")
os.environ["WCATBENCH_R3_LOCAL_TOOLS"] = str(ROOT / "tools" / "r3-more")
# The host's address, kept only for fallback.token(): the harness's own read of the benchmark token. CLIs and jails
# run with D-Bus disabled (smoke tries 1 and 2 failed with "no Claude token" because this read was disabled too).
os.environ.setdefault("WCAT_REAL_HOST_DBUS", os.environ.get("DBUS_SESSION_BUS_ADDRESS", ""))
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "disabled:"
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))

from wcatbench.agents.hermes import HermesAgent  # noqa: E402
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402
from wcatbench.pipeline.memory_r2_calls import write_executable  # noqa: E402
from wcatbench.pipeline.memory_r3_calls import install_shims  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fallback  # noqa: E402

import models  # noqa: E402,F401  # EmbeddingGemma for Basic Memory and MemPalace (NEED-1 B)

# Stage 2 (NEED-15 A, NEED-16 A): wirecat 3.10.48 / cli-core 3.17.5 as shipped, store built by build_wcat_gpu.py with
# embeddinggemma-gpu; three rows only, grep over the export the unranked ceiling.
PREFIX = ROOT / "tools" / "wcat-full"
WRAPPERS = ROOT / "tools" / "wcat-full-bin"
# The search-fold rounds (2026-12-09) run a prefix of local branch builds (build_fold_prefix.py) with its own session
# home, so stage 2's home and its 3.10.48 skill stay as they were. A local prefix passes fold_gate before any session.
WCAT_HOME = "wcat-b"
if os.environ.get("WCAT_REAL_PREFIX"):
  PREFIX = Path(os.environ["WCAT_REAL_PREFIX"])
  WRAPPERS = PREFIX.with_name(PREFIX.name + "-bin")
  WCAT_HOME = os.environ.get("WCAT_REAL_HOME", f"home-{PREFIX.name}")
WCAT_STORE = "wcat-gpu"
LAUNCHER = ROOT / "tools" / "launcher"
KEYS = ROOT / "keys.json"
ROWS = ["wcat-b", "qmd-md", "ceiling"]
MODEL = "gpt-5.6-terra"
# The store copy ends on 2026-11-18 (Madrid); the owner typed the three sets between 2026-11-12 and 2026-11-21, and
# three old30 questions say "this autumn", "in October", "since September".
AS_OF = "Today is Thursday 19 November 2026."
TZ = "Europe/Madrid"
PROMPT = (
  "{as_of}\n\n{tool}\n\n{question}\n\nAnswer briefly and name the source: who wrote or said it, when and where. "
  "If you did not find it, say so."
)
TOOL = {
  "wcat": "My Telegram chats are in wcat (command `wcat`).",
  "qmd": "My Telegram chats are in QMD (command `qmd`).",
  "bm-md": "My Telegram chats are in Basic Memory (command `bm`).",
  "mp-md": "My Telegram chats are in MemPalace (command `mempalace`).",
  "archive": (
    "An export of my Telegram chats is in the folder `archive/`, as Telegram Desktop exports it. "
    "Search it yourself: `rg`, `jq` and Python."
  ),
}

# The canary (2026-12-07) found `/opt/qmd/node_modules/.bin/qmd search …` and `node /opt/qmd/…/bin/qmd search …`
# counted 0: they pass the shim and name no store path. A rival's own program, called by its path, is its memory too.
for _kind, _extra in (
  ("qmd", r3.QMD_INSIDE),
  ("bm-md", str(r3.LOCAL_RIVALS["bm"].venv)),
  ("mp-md", str(r3.LOCAL_RIVALS["mempalace"].venv)),
):
  r3.VIEWS[_kind] = dataclasses.replace(r3.VIEWS[_kind], roots=(*r3.VIEWS[_kind].roots, _extra))

r3.RIVAL_BIN = ROOT / "tools" / "rival-bin"
r3.QMD_PREFIX = ROOT / "tools" / "r3-more" / "qmd-2.9.0"
r3.QMD_MODELS = ROOT / "tools" / "r3-more" / "qmd-cache"
r3.QMD_SKILL = r3.QMD_PREFIX / "node_modules" / "@tobilu" / "qmd" / "skills" / "qmd"
r3.LAUNCHER = LAUNCHER
r2.LAUNCHER = LAUNCHER
_qmd_session_store = r3.qmd_session_store


def _qmd_session_store_without_raw(stores: Path) -> Path:
  # The harness links qmd's raw Markdown into the session copy, which lets a session read the archive past qmd
  # (full canary 03:40, review 3 FIND-4). A fresh copy gets raw removed; a session never starts with it present.
  into = _qmd_session_store(stores)
  if (into / "raw").exists():
    shutil.rmtree(into / "raw")
  if (into / "raw").exists():
    raise RuntimeError(f"{into}/raw is still present")
  return into


r3.qmd_session_store = _qmd_session_store_without_raw


def _feed(digest, path: Path) -> None:
  with path.open("rb") as handle:
    for block in iter(lambda: handle.read(1 << 20), b""):
      digest.update(block)


def _folder_digest_streamed(root: Path, skip: tuple[str, ...] = ()) -> str | None:
  # The harness's folder_digest reads each file whole (path.read_bytes()); on the full store that is the 10.4 GB
  # wirecat.db before and after every wcat session, up to 5 at once: the harness reached 22.7 GB and the OOM killer
  # stopped wave 2 twice (12:12, 12:20). Same bytes in the same order, read in 1 MB blocks: the same digest.
  if not root.exists():
    return None
  digest = hashlib.sha256()
  for path in sorted(root.rglob("*")):
    relative = str(path.relative_to(root))
    if not path.is_file() or any(relative.startswith(s) for s in skip):
      continue
    if path.name.endswith("-shm") or (path.name.endswith("-wal") and path.stat().st_size == 0):
      continue
    digest.update(relative.encode())
    _feed(digest, path)
  return digest.hexdigest()


def _state_digest_streamed(paths: list[Path]) -> str:
  parts = []
  for p in paths:
    if p.is_dir():
      parts.append(_folder_digest_streamed(p) or "-")
    elif p.exists():
      one = hashlib.sha256()
      _feed(one, p)
      parts.append(one.hexdigest())
    else:
      parts.append("-")
  return hashlib.sha256("|".join(parts).encode()).hexdigest()


r2.folder_digest = _folder_digest_streamed
r2.state_digest = _state_digest_streamed


class RealRound(r3.R3Round):
  TZ = TZ

  def install(self) -> None:
    LAUNCHER.mkdir(parents=True, exist_ok=True)
    write_executable(LAUNCHER / "wcat", r2.LAUNCHER_TEXT)
    r3.relocated_bin(PREFIX, WRAPPERS)
    real = {
      "wcat": f"{r2.LAUNCHER_INSIDE}/wcat",
      "node": "/opt/node/bin/node",
      "qmd": f"{r3.QMD_INSIDE}/node_modules/.bin/qmd",
      **{name: f"{r3.RIVAL_BIN_INSIDE}/{name}" for name in r3.LOCAL_RIVALS},
      "python3": f"{r3.PYX_INSIDE}/bin/python3",
      "python": f"{r3.PYX_INSIDE}/bin/python3",
    }
    install_shims(self.SHIM_DIR, "/opt/wcat/node_modules/.bin", real, stop=self.stop)
    write_executable(self.SHIM_DIR / "hermes", r2.HERMES_LAUNCHER)

  def tools(self, row: r2.Row, trial: Path):
    # MemPalace answers from its palace in home/; its raw/ copy let a session read the Markdown with python, past the
    # tool (pilot-1 review). Basic Memory keeps raw/: its notes are its store.
    tools = super().tools(row, trial)
    if row.kind == "mp-md":
      gone = f"{r3.RIVAL_STORE_INSIDE}/mempalace-md/raw"
      tools = dataclasses.replace(tools, overlays=tuple(o for o in tools.overlays if o[1] != gone))
    # NEED-64/65 (2026-12-13): an arm's extra folders inside the WireCat folder (the reranker model, its engines, the
    # native runtime) and its experiment switches. Overlays, not binds: the store's own overlay is mounted last and
    # would hide a bind under it. Paths inside are relative to the WireCat folder.
    if row.kind == "wcat":
      extra = json.loads(os.environ.get("WCAT_REAL_EXTRA_OVERLAYS", "[]"))
      tools = dataclasses.replace(
        tools,
        overlays=(*tools.overlays, *((Path(outside), f"{r2.DB_INSIDE}/{inside}") for outside, inside in extra)),
        env=tools.env | json.loads(os.environ.get("WCAT_REAL_EXTRA_ENV", "{}")),
      )
    return tools

  def tool_sentence(self, row: r2.Row) -> str:
    return TOOL[row.kind]

  def prompt(self, row: r2.Row, qid: str) -> str:
    return PROMPT.format(as_of=AS_OF, tool=self.tool_sentence(row), question=self.questions[qid]["text"])

  def wcat_setup(self, row: r2.Row | None = None) -> r3.WcatSetup:
    store = self.stores / WCAT_STORE / "store"
    # Skill-variant study (2026-12-13): an arm's skill folder, copied byte for byte into its own home
    # (WCAT_REAL_HOME); unset, wcat's installer writes the prefix's own skill.
    skill = os.environ.get("WCAT_REAL_SKILL_DIR", "")
    return r3.WcatSetup(r3.installed_version(PREFIX), PREFIX, WRAPPERS, store, store.parent / "homes" / WCAT_HOME,
                        skill_from=skill, skill_verbatim=bool(skill))

  def record_ids(self) -> tuple[str, ...]:
    return ()


def counter(row, qid, state_db, result):
  return {"evidence_seen_strict_rule": r3.STRICT_RULE, "evidence_seen_strict_at": None}


def dataset(slice_: str) -> Path:
  """questions.json in the harness's shape (id, text): the question as the owner typed it."""
  into = ROOT / "data" / slice_ / "view"
  into.mkdir(mode=0o700, exist_ok=True)
  keys = json.loads(KEYS.read_text()) | json.loads((ROOT / "unans.json").read_text())
  (into / "questions.json").write_text(
    json.dumps([{"id": qid, "text": item["question"]} for qid, item in keys.items()], ensure_ascii=False)
  )
  (into / "questions.json").chmod(0o600)
  return into


def main() -> None:
  slice_, name, qids = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
  rows = sys.argv[4].split(",") if len(sys.argv) > 4 else ROWS
  run = ROOT / "runs" / slice_ / name
  if (PREFIX / "manifest.json").exists() or os.environ.get("WCAT_REAL_PREFIX"):
    import fold_gate
    versions = fold_gate.check(PREFIX)
    print(json.dumps({"prefix": str(PREFIX), "home": WCAT_HOME, "versions": versions}), flush=True)
    run.mkdir(parents=True, exist_ok=True)
    (run / "versions.json").write_text(json.dumps({"prefix": str(PREFIX), "home": WCAT_HOME, "versions": versions,
                                                   "manifest": json.loads((PREFIX / "manifest.json").read_text())}, indent=1))
  agent = HermesAgent(model=MODEL, toolsets="terminal,skills", config=r2.HERMES_CONFIG, timeout=1200)
  round_ = RealRound(dataset=dataset(slice_), size=slice_, agent=agent, run=run, counter=counter)
  round_.workers = 5
  results = fallback.run_with_fallback(
    round_, rows, qids, fallback.BareClaude(), log=lambda line: print(line, flush=True),
    codex_only=os.environ.get("WCAT_REAL_CODEX_ONLY") == "1",  # set by go_full.py run --codex-only
  )
  for result in results:
    calls = result["calls"]
    print(json.dumps({
      "row": result["row"], "q": result["question"], "outcome": result["outcome"], "memory": calls["counted"],
      "tools": calls["tools"], "seconds": result["seconds"], "skill_in_index": result.get("skill_in_index"),
      "leaks": result.get("leaks"), "provider": result.get("provider"), "model": result.get("model"),
    }))


if __name__ == "__main__":
  main()
