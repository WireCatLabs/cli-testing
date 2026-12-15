"""NEED-86 question pick (written before any session; free, no model calls).

  python3 -I need86_pick.py      → need86-picks.json

Rule: from the keys-v3 main set, leaving out the 4 questions the audit opinions disagree on,
- "changed": every question where a key message is on fix A's page (as a hit or a `later:` record) and not on the
  pinned build's page. (A first rule, "a new `later:` record in a key chat", picked 44 of 57: fix A adds records under
  almost every page, so it did not separate anything.)
- "regression": a fixed-seed draw of the other questions, to bring the total to 20, to see that fix A costs nothing
  where it adds nothing.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402

DISAGREE = {"H6", "H17", "N6", "16"}
SEED = "need86-2026-12-15"
TOTAL = 20


def keys_on_page(label: str, q: str, keys: set) -> set:
  out = json.loads((idea6.OUT / label / f"{q}.json").read_text())["stdout"].splitlines()
  refs = {(m[1], m[2]) for line in out if (m := idea6.HIT.match(line) or idea6.LATER.match(line))}
  return refs & keys


def main() -> None:
  v3 = json.loads((ROOT / "keys-v3.json").read_text())
  resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
  pool = sorted(q for q, v in v3.items() if v["set"] != "underspecified" and q not in DISAGREE)
  changed = []
  for q in pool:
    keys = {(row["chat"], row["msg"]) for row in resolved[q]}
    if keys_on_page("fix65-page", q, keys) - keys_on_page("base65-page", q, keys):
      changed.append(q)
  rest = [q for q in pool if q not in changed]
  regression = sorted(random.Random(SEED).sample(rest, max(0, TOTAL - len(changed))))
  picks = {"rule": __doc__, "pool": len(pool), "changed": changed, "regression": regression}
  (ROOT / "need86-picks.json").write_text(json.dumps(picks, indent=1))
  print(f"pool {len(pool)}; changed {len(changed)}: {changed}; regression {len(regression)}")


if __name__ == "__main__":
  main()
