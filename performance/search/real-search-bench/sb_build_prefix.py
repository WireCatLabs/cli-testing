"""Search bench (NEED-90, 2026-12-16): a prefix of current main, cli-core and wirecat, wirecat built on that cli-core.

  python3 -I sb_build_prefix.py      → tools/wcat-sv-<core sha7>-<wirecat sha7>

sv_build_prefix.py's "local" mode on two fresh detached worktrees at origin/main (no bench switches). tg-cli is the
reused 0.147.2 tarball every earlier prefix installed; search reads the store only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sv_build_prefix  # noqa: E402

import os  # noqa: E402

# SB_CORE / SB_WIRECAT name other worktrees under the repos folder (the list-and-latest fix, 2026-12-16).
sv_build_prefix.CORE = sv_build_prefix.REPOS_DIR / os.environ.get("SB_CORE", "cli-core-wt-search-bench")
sv_build_prefix.WIRECAT = sv_build_prefix.REPOS_DIR / os.environ.get("SB_WIRECAT", "wirecat-wt-search-bench")

if __name__ == "__main__":
  sys.argv = [sys.argv[0], "local"]
  sv_build_prefix.main()
