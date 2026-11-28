"""Copy the wcatbench full-use results into this folder: per-check rows, blind verdicts and the recounted tables.

Run after the wcatbench commands in README.md as `python3 collect.py`, then `npx biome format --write results/`.
Synthetic data only, so every row is published. The tables are recounted by wcatbench's `trial full-use-tables`
from these same rows; this script copies, it computes nothing.
"""

import csv
import json
import shutil
import subprocess
from pathlib import Path

HOME = Path("/home/leemour/.cache/wcat-dapi-full/wcatbench-home")
RUNS = {name: HOME / "runs" / name for name in ("r1", "r1-claude2", "r1-claude", "r1-apicheck")}
BLIND = Path("/home/leemour/.cache/wcat-dapi-full/blind-1x")
WCATBENCH_REPO = Path("/home/leemour/Projects/AI/wcatbench")
ROUND_CONFIG_COMMIT = "897de29"
ROUND_CONFIG_PATH = "configs/rounds/full-use.yml"
OUT = Path(__file__).resolve().parent / "results"
SKIP = (".quota-", ".aborted-")


def results(size: str) -> list[dict]:
    rows = []
    for run, folder in RUNS.items():
        for path in sorted((folder / size / "trials").glob("*/*/result.json")):
            if any(mark in path.parent.name for mark in SKIP):
                continue
            row = json.loads(path.read_text())
            row["run"] = run
            row.setdefault("provider", "claude-subscription" if "claude" in run else "openai-codex")
            rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    done = results("1x")
    checks = []
    for row in done:
        extra = {e["check"]: e for e in row.get("extra", [])}
        for check in row.get("rows", []):
            checks.append(
                {
                    "run": row["run"],
                    "provider": row["provider"],
                    "contestant": row["contestant"],
                    "session": f"{row['unit']}.a{row['application']}",
                    **check,
                    **{k: v for k, v in extra.get(check["check"], {}).items() if k != "check"},
                }
            )
    write_csv(
        OUT / "1x-checks.csv",
        checks,
        ["run", "provider", "contestant", "session", "check", "kind", "rule", "status", "got", "outcome", "applied",
         "unknown_ok", "retrieved", "stale_used", "lookalike_used", "cited", "trap_used"],
    )
    sessions = [
        {
            "run": r["run"],
            "provider": r["provider"],
            "contestant": r["contestant"],
            "session": f"{r['unit']}.a{r['application']}",
            "outcome": r["outcome"],
            "valid": r["valid"],
            "seconds": r["seconds"],
            "input_tokens": r["usage"]["input_tokens"],
            "cache_read_tokens": r["usage"]["cache_read_tokens"],
            "output_tokens": r["usage"]["output_tokens"],
            "tool_calls": r["tool_calls"],
            "markers_seen": len(r["markers_seen"]),
            "leaks": len(r["leaks"]),
        }
        for r in done
    ]
    write_csv(OUT / "1x-sessions.csv", sessions, list(sessions[0]))
    answers = {(r["run"], r["contestant"], r["unit"]): r.get("answer", "") for r in done if "answer" in r}
    verdicts = json.loads((BLIND / "verdicts-unblinded.json").read_text())
    for verdict in verdicts:
        verdict["answer"] = answers.get((verdict["run"], verdict["contestant"], verdict["question"]), "")
    write_csv(
        OUT / "1x-questions.csv",
        verdicts,
        ["run", "contestant", "question", "letter", "verdict", "source_ok", "stale_used", "lookalike_used", "note",
         "answer"],
    )
    for name in ("tables.md", "rows.json"):
        shutil.copy(BLIND / "tables" / name, OUT / f"1x-{name}")
    shutil.copy(BLIND / "blind-map.json", OUT / "1x-blind-map.json")
    shutil.copy(BLIND / "precheck.json", OUT / "1x-precheck.json")
    shutil.copytree(BLIND / "sheets", OUT / "1x-blind-sheets", dirs_exist_ok=True)
    shutil.copy(RUNS["r1-apicheck"] / "homogeneity.json", OUT / "homogeneity.json")
    config = subprocess.run(
        ["git", "-C", str(WCATBENCH_REPO), "show", f"{ROUND_CONFIG_COMMIT}:{ROUND_CONFIG_PATH}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    (OUT / "round-config.yml").write_text(config)


if __name__ == "__main__":
    main()
