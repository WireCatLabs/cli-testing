"""IDEA-9 (2026-12-10): a tools prefix with cli-core from the synonyms worktree and wirecat and tg-cli reused from the
79f5cae prefix's tarballs (both import @wirecat/cli-core at run time, so only cli-core differs from that baseline).
Does not touch the search-fold worktrees that fold_gate.py names. Writes manifest.json beside the install.

  python3 -I build_syn_prefix.py          then: wcatbench/.venv/bin/python -I fold_wrappers.py <prefix>
  python3 -I build_syn_prefix.py fold     IDEA-10 (2026-12-11): cli-core from the search-fold worktree, wirecat and
                                          tg-cli reused from the 2799366 prefix's tarballs; for idea6 passes only
                                          (pilot.py's gate wants build_fold_prefix.py)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fold_gate import MARKER, TOOLS, head_of, sha256_of  # noqa: E402

PNPM = os.environ["WCAT_PNPM"]
NPM = os.environ["WCAT_NPM"]
FOLD = sys.argv[1:] == ["fold"]
CORE = Path(os.environ["WCAT_REPOS_DIR"]) / f"cli-core-wt-search-{'fold' if FOLD else 'synonyms'}"
BASE = TOOLS / f"wcat-fold-{'2799366' if FOLD else '79f5cae'}-5130eb5-reused-tarballs"
REUSED = {"wirecat": BASE / "wirecat-wirecat-3.12.5.tgz", "tg-cli": BASE / "wirecat-tg-cli-0.147.2.tgz"}
CHECKED = Path("dist/services/search-all.js")


def run(argv: list[str], cwd: Path) -> str:
  env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS="disabled:")
  done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
  if done.returncode:
    sys.exit(f"{' '.join(argv)} in {cwd} failed:\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")
  return done.stdout


def main() -> None:
  head = head_of(CORE)
  if head["dirty"]:
    sys.exit(f"uncommitted changes in {CORE}: commit locally first")
  prefix = TOOLS / f"wcat-fold-{head['sha'][:7]}-5130eb5-reused"
  if prefix.exists():
    sys.exit(f"{prefix} exists already")
  packs = prefix.with_name(prefix.name + "-tarballs")
  packs.mkdir(parents=True)
  run([PNPM, "build"], CORE)
  core = packs / run([NPM, "pack", "--pack-destination", str(packs)], CORE).strip().splitlines()[-1]
  manifest = {"repos": {"cli-core": head | {"tarball": core.name, "tarball_sha256": sha256_of(core)}}}
  for name, tarball in REUSED.items():
    manifest["repos"][name] = {"reused": str(tarball), "tarball": tarball.name, "tarball_sha256": sha256_of(tarball)}
  prefix.mkdir()
  (prefix / "package.json").write_text(json.dumps({
    "name": "wcat-real-r1-fold", "private": True,
    "dependencies": {
      "@wirecat/wirecat": f"file:{REUSED['wirecat']}",
      "@wirecat/tg-cli": f"file:{REUSED['tg-cli']}",
      "@wirecat/cli-core": f"file:{core}",
    },
    "pnpm": {"overrides": {"@wirecat/cli-core": f"file:{core}"}},
  }, indent=2))
  run([PNPM, "install", "--config.node-linker=isolated"], prefix)
  if not (prefix / MARKER).exists():
    sys.exit(f"{prefix / MARKER} is missing: the prefix did not get the local cli-core")
  core_dir = prefix / "node_modules/@wirecat/cli-core"
  if sha256_of(core_dir / CHECKED) != sha256_of(CORE / CHECKED) or not (FOLD or (
      core_dir / "dist/search/dictionaries/russian-synonyms/synsets.txt.gz").exists()):
    sys.exit(f"the installed cli-core is not the worktree's build: {CHECKED} or the synonym file differs")
  cores = sorted({p.name for p in (prefix / "node_modules/.pnpm").iterdir() if p.name.startswith("@wirecat+cli-core@")})
  if len(cores) != 1:
    sys.exit(f"more than one cli-core installed: {cores}")
  manifest["installed_cores"] = cores
  (prefix / "manifest.json").write_text(json.dumps(manifest, indent=1))
  print(json.dumps({"prefix": str(prefix), "cores": cores, "core": head["sha"][:9]}))


if __name__ == "__main__":
  main()
