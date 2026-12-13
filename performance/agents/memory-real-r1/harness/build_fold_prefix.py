"""A tools prefix from the local branch builds (search-fold work, 2026-12-09): cli-core, wirecat and tg-cli packed from
their worktrees, installed together on that one cli-core (pnpm override to the local tarball). Writes manifest.json
beside the install: each repository's branch, HEAD and the sha256 of the tarball packed from it. pilot.py refuses to
run on a prefix whose manifest is not the worktrees' HEAD (fold_gate.py).

  python3 -I build_fold_prefix.py        prints the new prefix and wrappers folders

Refuses a worktree with uncommitted changes: commit locally first, so the manifest names what was packed.

A repository whose worktree is gone (tg-cli's, after its branch merged) is taken from REUSED: the tarball an earlier
prefix installed, recorded in the manifest as reused. The installed cli-core must carry the worktree's version and the
same dist/services/search-all.js bytes, so a stale tarball cannot pass for the local build (IDEA-7, 2026-12-10).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fold_gate import MARKER, REPOS, TOOLS, head_of, sha256_of  # noqa: E402

PNPM = os.environ["WCAT_PNPM"]
NPM = os.environ["WCAT_NPM"]
OLD = TOOLS / "wcat-fold-8e3f524-08191f8-fc43019"
REUSED = {"tg-cli": OLD.with_name(OLD.name + "-tarballs") / "wirecat-tg-cli-0.147.2.tgz"}
CHECKED = Path("dist/services/search-all.js")


def run(argv: list[str], cwd: Path) -> str:
  env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS="disabled:")
  done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
  if done.returncode:
    sys.exit(f"{' '.join(argv)} in {cwd} failed:\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")
  return done.stdout


def build_on_local_core(path: Path, core_tarball: Path) -> None:
  """wirecat's branch uses exports only the local cli-core has (STRETCH_HITS, RowColumn.keep), and its node_modules
  holds the registry 3.20.6-dev. For the build its cli-core link points at the packed local cli-core, unpacked beside
  the registry one inside .pnpm, so it resolves wirecat's own cli-base (the cli-core worktree's 3.3.0 fails the
  types); then the link goes back and the unpacked copy is removed."""
  link = path / "node_modules/@wirecat/cli-core"
  target = os.readlink(link)
  unpacked = Path(os.path.realpath(link)).with_name("cli-core.idea7")
  if unpacked.exists():
    sys.exit(f"{unpacked} exists: a build before this one did not finish its cleanup")
  unpacked.mkdir()
  aside = link.with_name("cli-core.idea7-aside")
  try:
    run(["tar", "-xzf", str(core_tarball), "-C", str(unpacked), "--strip-components=1"], path)
    link.rename(aside)
    link.symlink_to(unpacked)
    run([PNPM, "build"], path)
  finally:
    if aside.exists() or aside.is_symlink():
      link.unlink(missing_ok=True)
      aside.rename(link)
    shutil.rmtree(unpacked)
    if os.readlink(link) != target:
      sys.exit(f"{link} was not restored to {target}")


def main() -> None:
  heads = {name: head_of(path) for name, path in REPOS.items() if path.exists()}
  missing = [name for name in REPOS if name not in heads]
  if any(name not in REUSED for name in missing):
    sys.exit(f"no worktree and no reused tarball for {missing}")
  dirty = [name for name, head in heads.items() if head["dirty"]]
  if dirty:
    sys.exit(f"uncommitted changes in {dirty}: commit locally first")
  stamp = "-".join(heads[name]["sha"][:7] if name in heads else "reused" for name in REPOS)
  prefix, wrappers = TOOLS / f"wcat-fold-{stamp}", TOOLS / f"wcat-fold-{stamp}-bin"
  if prefix.exists():
    sys.exit(f"{prefix} exists already: the same commits are installed there")
  packs = prefix.with_name(prefix.name + "-tarballs")
  packs.mkdir(parents=True)
  manifest = {"repos": {}}
  for name, path in REPOS.items():
    if name in missing:
      tarball = packs / REUSED[name].name
      shutil.copy2(REUSED[name], tarball)
      manifest["repos"][name] = {"reused": str(REUSED[name]), "tarball": tarball.name,
                                 "tarball_sha256": sha256_of(tarball)}
      continue
    if name == "wirecat":
      build_on_local_core(path, packs / manifest["repos"]["cli-core"]["tarball"])
    else:
      run([PNPM, "build"], path)
    tarball = packs / run([NPM, "pack", "--pack-destination", str(packs)], path).strip().splitlines()[-1]
    manifest["repos"][name] = heads[name] | {"tarball": tarball.name, "tarball_sha256": sha256_of(tarball)}
  installed_core = REPOS["wirecat"] / "node_modules" / "@wirecat" / "cli-core" / "package.json"
  manifest["wirecat_built_on_core"] = json.loads(installed_core.read_text())["version"]
  prefix.mkdir()
  core = str(packs / manifest["repos"]["cli-core"]["tarball"])
  (prefix / "package.json").write_text(json.dumps({
    "name": "wcat-real-r1-fold", "private": True,
    "dependencies": {
      "@wirecat/wirecat": f"file:{packs / manifest['repos']['wirecat']['tarball']}",
      "@wirecat/tg-cli": f"file:{packs / manifest['repos']['tg-cli']['tarball']}",
      "@wirecat/cli-core": f"file:{core}",
    },
    "pnpm": {"overrides": {"@wirecat/cli-core": f"file:{core}"}},
  }, indent=2))
  run([PNPM, "install", "--config.node-linker=isolated"], prefix)
  if not (prefix / MARKER).exists():
    sys.exit(f"{prefix / MARKER} is missing: the prefix did not get the local cli-core")
  core_dir = prefix / "node_modules/@wirecat/cli-core"
  installed = json.loads((core_dir / "package.json").read_text())["version"]
  if installed != heads["cli-core"]["version"] or sha256_of(core_dir / CHECKED) != sha256_of(
      REPOS["cli-core"] / CHECKED):
    sys.exit(f"the installed cli-core ({installed}) is not the worktree's build: version or {CHECKED} differs")
  cores = sorted({p.name for p in (prefix / "node_modules" / ".pnpm").iterdir() if p.name.startswith("@wirecat+cli-core@")})
  manifest["installed_cores"] = cores
  (prefix / "manifest.json").write_text(json.dumps(manifest, indent=1))
  print(json.dumps({"prefix": str(prefix), "wrappers": str(wrappers), "cores": cores,
                    "heads": {n: h["sha"][:9] for n, h in heads.items()}}))


if __name__ == "__main__":
  main()
