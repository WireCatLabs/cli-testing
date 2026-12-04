"""Copy the memory-r2 1x results into this folder. The full run: the report and score tables of each of its 3 runs of
all 31 questions, the tables over the 3 runs, the 31 questions and one row per session with both judges' verdicts and
the counted calls. The pilot stages before it: the three stage reports and score tables, the 15 questions of stage 3,
one row per session of stage 3, the run-to-run noise tables and the report of the joint run with the rivals.

The 2026-12-03 update (wcat 3.10.11 and every rival on joint sheets) is copied on its own with
`WCATBENCH_R2_ROOT=<round folder> WCATBENCH_R2_JOINT_TABLES=<folder of joint-table-1x.md and -10x.md> python3 collect.py
joint`: the two joint tables, the 3.10.11 report and the rivals' summaries.

The unseen questions (8 per size that wcat was never tuned on, AM-20) are copied with `WCATBENCH_R2_ROOT=<round
folder> python3 collect.py unseen`: each run's report and one row per session, without the questions or keys (they
stay held out).

The retests of wcat 3.10.15 to 3.10.18 on the dev set and on held-out set 2 (AM-21) are copied with
`WCATBENCH_R2_ROOT=<round folder> python3 collect.py retest`: one table of totals per version, no questions or keys.

The Hindsight row (2026-12-04) is copied with `WCATBENCH_R2_ROOT=<round folder> WCATBENCH_R2_JOINT_TABLES=<folder of
joint-table-1x-mask2h.md> python3 collect.py hindsight`: the joint table of every 1x row with Hindsight's 3 runs
(tag mask2h) and the report of each Hindsight run.

Run as `WCATBENCH_R2_ROOT=<round folder> WCATBENCH_R2_FULL_TABLES=<full31-tables.md> python3 collect.py`, then `pnpm exec biome format --write
performance/agents/memory-r2/results` from the repository root. Synthetic data only. Not copied: the keys, the judge
sheets and verdict notes (the same question types run again at 10x and 100x), the transcripts, and anything from the
round folder's private/ subfolder.
"""

import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCATBENCH_R2_ROOT"])
RUN = ROOT / "runs" / "1x"
# The open-network stage 3 was set aside when the key picker changed k08, k09 and k28; its questions are the old ones.
STAGE_DIRS = {
    "stage-1": RUN / "stage-1",
    "stage-2": RUN / "stage-2",
    "stage-3": RUN / "aside-2026-12-01-before-key-picker" / "stage-3",
}
QUESTIONS = ROOT / "data" / "1x-before-2026-12-01-key-fix" / "questions.json"
EXTRA = {"noise-1x.md": RUN / "NOISE.md", "stage-3-joint-report.md": RUN / "stage-3-joint" / "REPORT.md"}
FULL_RUNS = {f"full31-run-{n}": RUN / f"full31-run-{n}" for n in (1, 2, 3)}
FULL_TABLES = Path(os.environ.get("WCATBENCH_R2_FULL_TABLES", ""))
JOINT_TABLES = Path(os.environ.get("WCATBENCH_R2_JOINT_TABLES", ""))
JOINT = {
    "joint-3111-1x-tables.md": JOINT_TABLES / "joint-table-1x.md",
    "joint-3111-10x-tables.md": JOINT_TABLES / "joint-table-10x.md",
    "wcat-3111-report.md": ROOT / "runs" / "FULL-31-wcat-3.10.11.md",
    "rivals-1x-report.md": RUN / "RIVALS-2.md",
    "rivals-mem0-10x-report.md": ROOT / "runs" / "10x" / "RIVALS-MEM0.md",
}
HINDSIGHT_RUNS = RUN / "rivals-hindsight"
HINDSIGHT = {
    "joint-3111-1x-mask2h-tables.md": JOINT_TABLES / "joint-table-1x-mask2h.md",
    **{
        f"rivals-hindsight-1x-run-{n + 1}-report.md": HINDSIGHT_RUNS / f"stage-2-hindsight-b-run-{n}" / "REPORT.md"
        for n in (0, 1, 2)
    },
}
RETESTS = ("3.10.15", "3.10.16", "3.10.17", "3.10.18", "3.10.20")
FULL_QUESTIONS = ROOT / "data" / "1x" / "questions.json"
OUT = Path(__file__).resolve().parent / "results"
ROWS = ("wcat-a", "wcat-b", "ceiling", "gate-key", "gate-none")
FULL_ROWS = (*ROWS, "mem0-b", "openviking-b")
SESSION_HEADER = [
    "question", "category", "row", "claude_verdict", "claude_source_ok", "gpt_verdict", "gpt_source_ok",
    "memory_calls", "memory_calls_big", "orientation_calls", "stopped_calls", "over_stop", "input_tokens",
    "output_tokens", "seconds", "provider",
]
JUDGES = ("claude", "gpt")


def scrub(text: str) -> str:
    text = text.replace(str(RUN), "<run>").replace(str(ROOT), "<round>")
    return text.replace(str(JOINT_TABLES), "<tables>") if str(JOINT_TABLES) != "." else text


def collect_joint() -> None:
    for name, source in JOINT.items():
        (OUT / name).write_text(scrub(source.read_text()))


def collect_hindsight() -> None:
    for name, source in HINDSIGHT.items():
        (OUT / name).write_text(scrub(source.read_text()))


def collect_retest() -> None:
    for version in RETESTS:
        (OUT / f"retest-{version}-report.md").write_text(scrub((ROOT / "runs" / f"RETEST-{version}.md").read_text()))


def collect_unseen() -> None:
    with (OUT / "unseen-sessions.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["size", "run", *SESSION_HEADER])
        for size in ("1x", "10x"):
            types = {k["id"]: k["type"] for k in json.loads((ROOT / "data" / "unseen" / size / "keys.json").read_text())}
            for n, folder in enumerate(("stage-2-unseen", "stage-2-unseen-run-1", "stage-2-unseen-run-2"), 1):
                run = ROOT / "runs" / size / "unseen" / folder
                (OUT / f"unseen-{size}-run-{n}-report.md").write_text(scrub((run / "REPORT.md").read_text()))
                judged = verdicts(run)
                for line in (run / "results.jsonl").read_text().splitlines():
                    if line:
                        s = json.loads(line)
                        row = session_row(s, types[s["question"]], judged[(s["row"], s["question"])])
                        writer.writerow([size, n, *row])


def session_row(s: dict, category: str, judged: dict[str, tuple[str, bool]]) -> list:
    calls = s["calls"]
    claude, gpt = judged["claude"], judged["gpt"]
    return [
        s["question"], category, s["row"], claude[0], claude[1], gpt[0], gpt[1], calls["counted"],
        calls["counted_big"], calls["orientation"], calls["stopped"], calls["over_stop"], s["usage"]["input_tokens"],
        s["usage"]["output_tokens"], s["seconds"], s["provider"],
    ]


def collect_full() -> None:
    (OUT / "full31-tables.md").write_text(scrub(FULL_TABLES.read_text()))
    bank = {q["id"]: q for q in json.loads(FULL_QUESTIONS.read_text())}
    first = next(iter(FULL_RUNS.values()))
    # The asked text comes from the judge sheets: it is what every row was asked.
    asked = {sheet["question"]: sheet["asked"] for sheet in json.loads((first / "sheets.json").read_text())}
    questions = [{"id": q, "category": bank[q]["category"], "text": asked[q]} for q in sorted(asked)]
    (OUT / "full31-questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n")
    with (OUT / "full31-sessions.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["run", *SESSION_HEADER])
        for name, run in FULL_RUNS.items():
            (OUT / f"{name}-report.md").write_text(scrub((run / "REPORT.md").read_text()))
            (OUT / f"{name}-tables.json").write_text(scrub((run / "tables.json").read_text()))
            judged = verdicts(run)
            sessions = {}
            for line in (run / "results.jsonl").read_text().splitlines():
                if line:
                    s = json.loads(line)
                    sessions[(s["row"], s["question"])] = s
            for (row, question), s in sorted(sessions.items(), key=lambda item: (item[0][1], item[0][0])):
                if row in FULL_ROWS:
                    writer.writerow([name, *session_row(s, bank[question]["category"], judged[(row, question)])])


def verdicts(stage: Path) -> dict[tuple[str, str], dict[str, tuple[str, bool]]]:
    letters = json.loads((stage / "blind-map.json").read_text())
    out: dict[tuple[str, str], dict[str, tuple[str, bool]]] = {}
    for judge in JUDGES:
        for path in sorted((stage / "verdicts" / judge).glob("*.json")):
            sheet = json.loads(path.read_text())
            question = sheet["question"]
            for item in sheet["verdicts"]:
                row = letters[question][item["letter"]]
                out.setdefault((row, question), {})[judge] = (item["verdict"], item["source_ok"])
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, stage in STAGE_DIRS.items():
        (OUT / f"{name}-report.md").write_text(scrub((stage / "REPORT.md").read_text()))
        (OUT / f"{name}-tables.json").write_text(scrub((stage / "tables.json").read_text()))
    for name, source in EXTRA.items():
        (OUT / name).write_text(scrub(source.read_text()))

    stage = STAGE_DIRS["stage-3"]
    sessions = [json.loads(line) for line in (stage / "results.jsonl").read_text().splitlines() if line]
    order = list(dict.fromkeys(s["question"] for s in sessions))
    bank = {q["id"]: q for q in json.loads(QUESTIONS.read_text())}
    # k28 was rerun with a fixed date after the bank was set aside, so the asked text comes from the judge sheets.
    asked = {sheet["question"]: sheet["asked"] for sheet in json.loads((stage / "sheets.json").read_text())}
    questions = [{"id": q, "category": bank[q]["category"], "text": asked[q]} for q in order]
    (OUT / "stage-3-questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n")

    judged = verdicts(stage)
    with (OUT / "stage-3-sessions.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(SESSION_HEADER)
        by_key = {(s["row"], s["question"]): s for s in sessions}
        for question in order:
            for row in ROWS:
                writer.writerow(session_row(by_key[(row, question)], bank[question]["category"], judged[(row, question)]))
    collect_full()


if __name__ == "__main__":
    {"joint": collect_joint, "unseen": collect_unseen, "retest": collect_retest, "hindsight": collect_hindsight}.get(sys.argv[1] if sys.argv[1:] else "", main)()
