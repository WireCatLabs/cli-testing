"""The version gate for sessions on a locally built prefix (build_fold_prefix.py): the prefix's manifest must name each
worktree's current HEAD, the worktree must be clean, each tarball must still have the recorded sha256, and the
installed cli-core must hold the local build's marker file. pilot.py calls check() before any session and prints
what it returns: repository, branch, HEAD and package version.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
TOOLS = ROOT / "tools"
REPOS_DIR = Path(os.environ["WCAT_REPOS_DIR"])
REPOS = {
  "cli-core": REPOS_DIR / "cli-core-wt-search-fold",
  "wirecat": REPOS_DIR / "wirecat-wt-search-fold",
  "tg-cli": REPOS_DIR / "tg-cli-wt-search-fold",
}
# Another session's worktrees (hint adoption, 2026-12-13): {"cli-core": "<path>", …}; the default stays as above.
if os.environ.get("WCAT_FOLD_REPOS"):
  REPOS = {name: Path(path) for name, path in json.loads(os.environ["WCAT_FOLD_REPOS"]).items()}
CORE_TARBALL = Path(os.environ["WCAT_REAL_R1_SCRATCH"]) / "fold-pack/wirecat-cli-core-3.20.6.tgz"
# A file only the search-fold cli-core has: a registry 3.20.6 resolved by mistake lacks it.
MARKER = Path("node_modules/@wirecat/cli-core/dist/services/search-all-page.js")


def sha256_of(path: Path) -> str:
  digest = hashlib.sha256()
  with path.open("rb") as handle:
    for block in iter(lambda: handle.read(1 << 20), b""):
      digest.update(block)
  return digest.hexdigest()


def head_of(path: Path) -> dict:
  git = lambda *args: subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
  version = json.loads((path / "package.json").read_text())["version"]
  return {"branch": git("rev-parse", "--abbrev-ref", "HEAD"), "sha": git("rev-parse", "HEAD"),
          "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "version": version}


def check(prefix: Path) -> dict:
  manifest_file = prefix / "manifest.json"
  if not manifest_file.exists():
    raise SystemExit(f"version gate: {prefix} has no manifest.json; build it with build_fold_prefix.py")
  manifest = json.loads(manifest_file.read_text())
  problems, seen = [], {}
  for name, path in REPOS.items():
    built = manifest["repos"].get(name, {})
    # A repository whose worktree is gone was packed from an earlier prefix's tarball (build_fold_prefix.py REUSED):
    # only that tarball's hash can be checked.
    if "reused" in built and not path.exists():
      tarball = prefix.with_name(prefix.name + "-tarballs") / str(built.get("tarball"))
      seen[name] = {"reused": built["reused"], "tarball_sha256": str(built.get("tarball_sha256"))[:12]}
      if not tarball.exists() or sha256_of(tarball) != built.get("tarball_sha256"):
        problems.append(f"{name}: reused tarball {tarball.name} missing or changed")
      continue
    now = head_of(path)
    seen[name] = {"branch": now["branch"], "sha": now["sha"][:9], "version": now["version"]}
    if now["dirty"]:
      problems.append(f"{name}: uncommitted changes in {path}")
    if built.get("sha") != now["sha"]:
      problems.append(f"{name}: prefix built from {str(built.get('sha'))[:9]}, worktree HEAD is {now['sha'][:9]}")
    tarball = prefix.with_name(prefix.name + "-tarballs") / str(built.get("tarball"))
    if not tarball.exists() or sha256_of(tarball) != built.get("tarball_sha256"):
      problems.append(f"{name}: tarball {tarball.name} missing or changed")
  if not (prefix / MARKER).exists():
    problems.append("the installed cli-core is not the local build")
  # wirecat and tg-cli can pin different cli-base versions, so pnpm installs the one local tarball once per cli-base
  # (2026-12-11, full-r2). Several copies pass only when each is that tarball and holds the same search code.
  cores = manifest.get("installed_cores", [])
  local = f"@wirecat+cli-core@file+..+{prefix.name}-tarballs+"
  store = prefix / "node_modules" / ".pnpm"
  shas = {sha256_of(store / c / "node_modules/@wirecat/cli-core/dist/services/search-all.js")
          for c in cores if (store / c).exists()}
  if not cores or any(not c.startswith(local) for c in cores) or len(shas) != 1:
    problems.append(f"cli-core copies not all the local tarball's one build: {cores}")
  if problems:
    raise SystemExit("version gate refused:\n  " + "\n  ".join(problems))
  return seen
