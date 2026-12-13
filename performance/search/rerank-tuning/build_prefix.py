"""NEED-64 prefix (2026-12-13): the rerank cli-core worktree packed and installed with adoptA's wirecat (c016a8d) and
tg-cli tarballs, so the only difference from adoptA is the cli-core commit. Writes a manifest in build_fold_prefix's
format (wirecat and tg-cli as reused), so fold_gate.check passes with
WCAT_FOLD_REPOS='{"cli-core": CORE, "wirecat": "/nonexistent/wirecat", "tg-cli": "/nonexistent/tg-cli"}'.

  python3 -I build_prefix.py
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
sys.path.insert(0, str(ROOT))
from build_fold_prefix import CHECKED, NPM, PNPM, run  # noqa: E402
from fold_gate import MARKER, TOOLS, head_of, sha256_of  # noqa: E402

CORE = Path("/home/leemour/Projects/AI/cli-core-wt-rerank")
# adoptA's own tarball folder is gone; the f710a2c prefix holds byte copies of the same two tarballs.
ADOPT_A = TOOLS / "wcat-fold-f710a2c-c016a8d-reused-tarballs"
CLI_BASE = "3.7.1"
REUSED = {"wirecat": ADOPT_A / "wirecat-wirecat-3.13.1.tgz", "tg-cli": ADOPT_A / "wirecat-tg-cli-0.147.2.tgz"}


def main() -> None:
  head = head_of(CORE)
  if head["dirty"]:
    sys.exit("uncommitted changes in the cli-core worktree: commit locally first")
  prefix = TOOLS / f"wcat-fold-{head['sha'][:7]}-c016a8d-reused"
  if prefix.exists():
    sys.exit(f"{prefix} exists already")
  packs = prefix.with_name(prefix.name + "-tarballs")
  packs.mkdir(parents=True)
  run([PNPM, "build"], CORE)
  core = packs / run([NPM, "pack", "--pack-destination", str(packs)], CORE).strip().splitlines()[-1]
  manifest = {"repos": {"cli-core": head | {"tarball": core.name, "tarball_sha256": sha256_of(core)}}}
  for name, source in REUSED.items():
    tarball = packs / source.name
    shutil.copy2(source, tarball)
    manifest["repos"][name] = {"reused": str(source), "tarball": tarball.name, "tarball_sha256": sha256_of(tarball)}
  manifest["wirecat_built_on_core"] = "3.21.1-dev (adoptA's wirecat tarball)"
  prefix.mkdir()
  (prefix / "package.json").write_text(json.dumps({
    "name": "wcat-real-r1-rerank", "private": True,
    "dependencies": {
      "@wirecat/wirecat": f"file:{packs / REUSED['wirecat'].name}",
      "@wirecat/tg-cli": f"file:{packs / REUSED['tg-cli'].name}",
      "@wirecat/cli-core": f"file:{core}",
    },
    # cli-core 3.21.5+ takes cli-base ^3.7.1 as a peer; wirecat 3.13.1's tarball would give it 3.6.1.
    "pnpm": {"overrides": {"@wirecat/cli-core": f"file:{core}", "@wirecat/cli-base": CLI_BASE}},
  }, indent=2))
  run([PNPM, "install", "--config.node-linker=isolated"], prefix)
  if not (prefix / MARKER).exists():
    sys.exit(f"{prefix / MARKER} is missing")
  core_dir = prefix / "node_modules/@wirecat/cli-core"
  installed = json.loads((core_dir / "package.json").read_text())["version"]
  if installed != head["version"] or sha256_of(core_dir / CHECKED) != sha256_of(CORE / CHECKED):
    sys.exit(f"the installed cli-core ({installed}) is not the worktree's build")
  if not (core_dir / "dist/services/search-all-rerank.js").exists():
    sys.exit("the installed cli-core has no search-all-rerank.js")
  manifest["installed_cores"] = sorted(
    p.name for p in (prefix / "node_modules" / ".pnpm").iterdir() if p.name.startswith("@wirecat+cli-core@"))
  (prefix / "manifest.json").write_text(json.dumps(manifest, indent=1))
  print(json.dumps({"prefix": str(prefix), "cores": manifest["installed_cores"], "core": head["sha"][:9]}))


if __name__ == "__main__":
  main()
