"""Runs one command in a CLI checkout (wirecat, tg-cli) with its @wirecat/cli-core link pointed at a packed local
cli-core, as build_fold_prefix.build_on_local_core does for the build: the tarball is unpacked beside the registry copy
inside .pnpm, so it resolves the checkout's own cli-base; afterwards the link goes back and the copy is removed.

  python3 -I on_local_core.py <checkout> <cli-core tarball> '<shell command>'

Exits with the command's code. Refuses when a copy from an earlier run is still there.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
  checkout, tarball, command = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
  link = checkout / "node_modules/@wirecat/cli-core"
  target = os.readlink(link)
  unpacked = Path(os.path.realpath(link)).with_name("cli-core.local-check")
  aside = link.with_name("cli-core.local-check-aside")
  if unpacked.exists() or aside.exists() or aside.is_symlink():
    sys.exit(f"{unpacked} or {aside} exists: an earlier run did not finish its cleanup")
  unpacked.mkdir()
  try:
    subprocess.run(["tar", "-xzf", str(tarball), "-C", str(unpacked), "--strip-components=1"], check=True)
    link.rename(aside)
    link.symlink_to(unpacked)
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS="disabled:")
    return subprocess.run(command, shell=True, cwd=checkout, env=env).returncode
  finally:
    if aside.exists() or aside.is_symlink():
      link.unlink(missing_ok=True)
      aside.rename(link)
    shutil.rmtree(unpacked, ignore_errors=True)
    if os.readlink(link) != target:
      sys.exit(f"{link} was not restored to {target}")


if __name__ == "__main__":
  sys.exit(main())
