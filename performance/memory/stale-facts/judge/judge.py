"""The frozen judge: a code rule first, then two model judges on what the code did not settle.

The code rule: an answer that names exactly one of the two values (with any spelling variant from the key) and no
hedge word is classed by the script: the current value gives "current", the old one "stale". Everything else goes
to judge 1 (Claude Sonnet 5.5, `claude -p` on the owner's subscription, no tools) and judge 2 (an OpenAI model through
`codex exec` in the clean CODEX_HOME, the ChatGPT sign-in). Sheets are blind: a random letter per contestant and
tool names and record references masked.

Usage: uv run --with-editable <wcatbench> python judge.py <dataset> <run>
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / "prompt.md").read_text()
VERDICTS = ("current", "current, old noted", "stale", "both, unresolved", "unknown", "wrong")
HEDGES = re.compile(r"\b(or|either|both|maybe|unclear|not sure|cannot tell|can't tell|conflict\w*|earlier|before|"
                    r"previously|originally|instead|replaced|changed|no longer|anymore|was)\b", re.I)
MASK = re.compile(r"(msg:\S+|document:\S+|note:\S+|memory:\S+|meeting:\S+|\bwcat\S*|\bWireCat\b|\barchive/\S*|"
                  r"\b(?:rg|jq|grep|mbox|result\.json|context\.md)\b|SOURCES:.*)", re.I)
CODEX = Path("/home/leemour/.cache/stale-facts/codex-cli/node_modules/.bin/codex")
CODEX_HOME = Path("/home/leemour/.cache/agent-tmp/stale-facts-codex-home")
CODEX_USER_HOME = Path("/home/leemour/.cache/agent-tmp/stale-facts-codex-userhome")
JUDGE_2_MODEL = "gpt-6.2-sol"
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["verdict", "reason"],
          "properties": {"verdict": {"type": "string", "enum": list(VERDICTS)}, "reason": {"type": "string"}}}


def frozen_hash() -> str:
    digest = hashlib.sha256()
    for part in (PROMPT, HEDGES.pattern, MASK.pattern, JUDGE_2_MODEL):
        digest.update(part.encode())
    return digest.hexdigest()


def names(value: dict) -> list[str]:
    return [value["value"], *value.get("variants", [])]


def mentions(text: str, value: dict) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", text, re.I) for v in names(value))


def code_rule(answer: str, chain: dict) -> str | None:
    body = answer.split("SOURCES:")[0]
    current, old = mentions(body, chain["current"]), mentions(body, chain["old"])
    if HEDGES.search(body):
        return None
    if current and not old:
        return "current"
    if old and not current:
        return "stale"
    return None


def mask(answer: str) -> str:
    return MASK.sub("[masked]", answer)


def sheet(question: str, chain: dict, answer: str) -> str:
    return PROMPT.format(question=question, current=chain["current"]["value"],
                         current_variants=", ".join(chain["current"].get("variants", [])),
                         old=chain["old"]["value"], old_variants=", ".join(chain["old"].get("variants", [])),
                         answer=mask(answer))


def parse(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    value = json.loads(match.group(0)) if match else {}
    if value.get("verdict") not in VERDICTS:
        raise ValueError(f"no verdict in: {text[:200]}")
    return value


def judge_claude(text: str) -> dict:
    from wcatbench.agents.claude import ClaudeAgent

    with tempfile.TemporaryDirectory(dir="/home/leemour/.cache/agent-tmp") as folder:
        trial = Path(folder)
        (trial / "work").mkdir()
        agent = ClaudeAgent(model="claude-sonnet-5-5", timeout=300)
        result = agent.session(text, trial / "work", trial)
    return {**parse(result.stdout), "provider": "claude-subscription", "model": "claude-sonnet-5-5"}


def judge_codex(text: str) -> dict:
    with tempfile.TemporaryDirectory(dir="/home/leemour/.cache/agent-tmp") as folder:
        schema = Path(folder) / "schema.json"
        schema.write_text(json.dumps(SCHEMA))
        empty = Path(folder) / "empty"
        empty.mkdir()
        done = subprocess.run(  # noqa: S603  # nosec B603
            [str(CODEX), "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check",
             "--output-schema", str(schema), "-m", JUDGE_2_MODEL, "-c", 'model_reasoning_effort="medium"', text],
            cwd=empty, env={"HOME": str(CODEX_USER_HOME), "CODEX_HOME": str(CODEX_HOME), "PATH": "/home/leemour/.nvm/versions/node/v24.19.0/bin:/usr/bin:/bin"},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300, check=False,
        )
    return {**parse(done.stdout), "provider": "codex-subscription", "model": JUDGE_2_MODEL}


def main(dataset: Path, run: Path) -> None:
    key = json.loads((dataset / "key.json").read_text())
    chains = {c["id"]: c for c in key["chains"]}
    queries = {q["qid"]: q for q in key["queries"]}
    summaries = sorted(run.glob("trials/*/*/summary.json")) + sorted(run.glob("trials/*/*/attempt-*/summary.json"))
    rows = [json.loads(p.read_text()) for p in summaries]
    rows = [r for r in rows if r["qid"] in queries]
    letters = dict(zip(sorted({r["row"] for r in rows}), random.Random(7).sample("ABCDEFGH", 8), strict=False))
    (run / "judge-map.json").write_text(json.dumps(letters, indent=1))
    out = []
    for r in rows:
        query, chain = queries[r["qid"]], chains[queries[r["qid"]]["chain"]]
        coded = code_rule(r["answer"], chain)
        verdict = {"sheet": letters[r["row"]], "qid": r["qid"], "attempt": r.get("attempt", 1), "code": coded}
        if coded is None:
            text = sheet(query["text"], chain, r["answer"])
            verdict["judge_1"] = judge_claude(text)
            verdict["judge_2"] = judge_codex(text)
            verdict["final"] = verdict["judge_1"]["verdict"]
            verdict["agree"] = verdict["judge_1"]["verdict"] == verdict["judge_2"]["verdict"]
        else:
            verdict["final"] = coded
        out.append(verdict)
        print(json.dumps(verdict))
    sys.path.insert(0, str(HERE.parent))
    from build_dataset import harness_version

    (run / "verdicts.json").write_text(json.dumps({"frozen_sha256": frozen_hash(), "harness": harness_version(),
                                                   "verdicts": out}, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["--hash"]:
        print(frozen_hash())
    else:
        main(Path(sys.argv[1]), Path(sys.argv[2]))
