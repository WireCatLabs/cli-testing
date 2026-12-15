"""keys-v3 (2026-12-15): keys-v2 with the owner's NEED-85 rulings and the agreed results of the question audit.

  python3 -I keys_v3.py          → keys-v3.json (refuses to overwrite it)

- H8 and 4: widened by a `key_override` Scoring line (the owner: the agents' answer is correct).
- Moved to set `underspecified` (the original set kept in `from_set`): H4 (owner's ruling) and every question both
  audit opinions flagged (audit/audit.json, state "agree", verdict "flag"). Questions the opinions disagree on stay.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# The widened Scoring lines quote the key, so they stay in the private run folder.
WIDEN = json.loads((ROOT / "audit" / "widen.json").read_text())


def main() -> None:
  out = ROOT / "keys-v3.json"
  if out.exists():
    raise SystemExit(f"{out} exists")
  keys = json.loads((ROOT / "keys-v2.json").read_text())
  audit = json.loads((ROOT / "audit" / "audit.json").read_text())
  moved = {"H4"} | {q for q, v in audit.items() if v["state"] == "agree" and v["mine"] == "flag"}
  for q, scoring in WIDEN.items():
    keys[q]["key_override"] = (keys[q].get("key_override") or {}) | {"Scoring": scoring}
  for q in sorted(moved):
    keys[q]["from_set"] = keys[q]["set"]
    keys[q]["set"] = "underspecified"
  out.write_text(json.dumps(keys, ensure_ascii=False, indent=1))
  print(f"keys-v3: widened {sorted(WIDEN)}, moved to underspecified {sorted(moved)}")


if __name__ == "__main__":
  main()
