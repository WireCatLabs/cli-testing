"""Skill-variant study (2026-12-13): the two prefixes it runs on, in build_fold_prefix's manifest format.

  python3 -I sv_build_prefix.py released   wcat 3.14.1 and cli-core 3.21.5 as npm ships them (the control's proof)
  python3 -I sv_build_prefix.py local      the bench branches: cli-core CORE and wirecat WIRECAT, wirecat built on
                                           that cli-core; every arm of the study runs on it, switched by environment

tg-cli is the reused 0.147.2 tarball every earlier prefix installed. fold_gate.check passes with
WCAT_FOLD_REPOS = sv_build_prefix.gate_repos(<mode>).
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_fold_prefix import CHECKED, NPM, PNPM, build_on_local_core, run  # noqa: E402
from fold_gate import MARKER, TOOLS, head_of, sha256_of  # noqa: E402

REPOS_DIR = Path(os.environ["WCAT_REPOS_DIR"])
CORE = REPOS_DIR / "cli-core-wt-skill-variants"
WIRECAT = REPOS_DIR / "wirecat-wt-skill-variants"
TG = TOOLS / "wcat-fold-f710a2c-c016a8d-reused-tarballs" / "wirecat-tg-cli-0.147.2.tgz"
RELEASED = {"cli-core": "@wirecat/cli-core@3.21.5", "wirecat": "@wirecat/wirecat@3.14.1"}
NOWHERE = "/nonexistent/sv"


def gate_repos(mode: str) -> dict:
  if mode == "local":
    return {"cli-core": str(CORE), "wirecat": str(WIRECAT), "tg-cli": f"{NOWHERE}/tg-cli"}
  return {name: f"{NOWHERE}/{name}" for name in ("cli-core", "wirecat", "tg-cli")}


def reused(packs: Path, source: Path) -> dict:
  tarball = packs / source.name
  if not tarball.exists():
    shutil.copy2(source, tarball)
  return {"reused": str(source), "tarball": tarball.name, "tarball_sha256": sha256_of(tarball)}


def main() -> None:
  mode = sys.argv[1]
  manifest = {"repos": {}}
  if mode == "released":
    prefix = TOOLS / "wcat-sv-released-3.14.1-3.21.5"
    packs = prefix.with_name(prefix.name + "-tarballs")
    packs.mkdir(parents=True, exist_ok=False)
    for name, spec in RELEASED.items():
      tarball = packs / run([NPM, "pack", spec, "--pack-destination", str(packs)], packs).strip().splitlines()[-1]
      manifest["repos"][name] = reused(packs, tarball) | {"npm": spec}
    core_version = "3.21.5"
    manifest["wirecat_built_on_core"] = "3.21.5 (npm)"
  elif mode == "local":
    heads = {"cli-core": head_of(CORE), "wirecat": head_of(WIRECAT)}
    if any(h["dirty"] for h in heads.values()):
      sys.exit("uncommitted changes in a worktree: commit locally first")
    prefix = TOOLS / f"wcat-sv-{heads['cli-core']['sha'][:7]}-{heads['wirecat']['sha'][:7]}"
    packs = prefix.with_name(prefix.name + "-tarballs")
    packs.mkdir(parents=True, exist_ok=False)
    run([PNPM, "build"], CORE)
    core = packs / run([NPM, "pack", "--pack-destination", str(packs)], CORE).strip().splitlines()[-1]
    manifest["repos"]["cli-core"] = heads["cli-core"] | {"tarball": core.name, "tarball_sha256": sha256_of(core)}
    build_on_local_core(WIRECAT, core)
    wc = packs / run([NPM, "pack", "--pack-destination", str(packs)], WIRECAT).strip().splitlines()[-1]
    manifest["repos"]["wirecat"] = heads["wirecat"] | {"tarball": wc.name, "tarball_sha256": sha256_of(wc)}
    core_version = heads["cli-core"]["version"]
    manifest["wirecat_built_on_core"] = f"{core_version} (local {heads['cli-core']['sha'][:9]})"
  else:
    sys.exit("mode: released | local")
  manifest["repos"]["tg-cli"] = reused(packs, TG)
  core_tgz = str(packs / manifest["repos"]["cli-core"]["tarball"])
  prefix.mkdir()
  (prefix / "package.json").write_text(json.dumps({
    "name": f"wcat-real-r1-sv-{mode}", "private": True,
    "dependencies": {
      "@wirecat/wirecat": f"file:{packs / manifest['repos']['wirecat']['tarball']}",
      "@wirecat/tg-cli": f"file:{packs / manifest['repos']['tg-cli']['tarball']}",
      "@wirecat/cli-core": f"file:{core_tgz}",
    },
    "pnpm": {"overrides": {"@wirecat/cli-core": f"file:{core_tgz}"}},
  }, indent=2))
  run([PNPM, "install", "--config.node-linker=isolated"], prefix)
  # npm's cli-core is bundled (dist/bundle), so the local-build marker exists only in the local mode; the released
  # prefix is for page passes, never for pilot.py.
  if mode == "local" and not (prefix / MARKER).exists():
    sys.exit(f"{prefix / MARKER} is missing")
  core_dir = prefix / "node_modules/@wirecat/cli-core"
  installed = json.loads((core_dir / "package.json").read_text())["version"]
  if installed != core_version:
    sys.exit(f"installed cli-core {installed}, expected {core_version}")
  if mode == "local" and sha256_of(core_dir / CHECKED) != sha256_of(CORE / CHECKED):
    sys.exit("the installed cli-core is not the worktree's build")
  manifest["installed_cores"] = sorted(
    p.name for p in (prefix / "node_modules" / ".pnpm").iterdir() if p.name.startswith("@wirecat+cli-core@"))
  (prefix / "manifest.json").write_text(json.dumps(manifest, indent=1))
  print(json.dumps({"prefix": str(prefix), "cores": manifest["installed_cores"]}))


if __name__ == "__main__":
  main()
