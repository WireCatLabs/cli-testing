"""Graphiti on the Codex subscription: a 150-record probe of the build's wall time, Codex calls and usage limit, then
the pilot queries against the graph it built.

Every model call is one `codex exec` in the clean CODEX_HOME (codex/README.md): our prompt only, no tools, an
ephemeral session. Embeddings are local (fastembed). No reranker. OPENAI_API_KEY is removed, so a default that would
reach the OpenAI API fails instead of billing a key.

Usage (FalkorDB in Docker on 127.0.0.1:16390):
  .venv/bin/python graphiti_probe.py build  <dataset> <run> [--records 150]
  .venv/bin/python graphiti_probe.py search <dataset> <run>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import re
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any

os.environ.pop("OPENAI_API_KEY", None)
os.environ["GRAPHITI_TELEMETRY_ENABLED"] = "false"
os.environ.setdefault("EMBEDDING_DIM", "384")
os.environ.setdefault("SEMAPHORE_LIMIT", "6")

from graphiti_core import Graphiti  # noqa: E402
from graphiti_core.cross_encoder.client import CrossEncoderClient  # noqa: E402
from graphiti_core.driver.falkordb_driver import FalkorDriver  # noqa: E402
from graphiti_core.embedder.client import EmbedderClient  # noqa: E402
from graphiti_core.llm_client.client import LLMClient  # noqa: E402
from graphiti_core.llm_client.config import LLMConfig, ModelSize  # noqa: E402
from graphiti_core.nodes import EpisodeType  # noqa: E402
from pydantic import BaseModel, ValidationError  # noqa: E402

CODEX = "/home/leemour/.cache/stale-facts/codex-cli/node_modules/.bin/codex"
CODEX_HOME = "/home/leemour/.cache/agent-tmp/stale-facts-codex-home"
CODEX_USER_HOME = "/home/leemour/.cache/agent-tmp/stale-facts-codex-userhome"
NODE = "/home/leemour/.nvm/versions/node/v24.19.0/bin"
TMP = "/home/leemour/.cache/agent-tmp"
MODEL = "gpt-6-luna"
EFFORT = "low"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
GROUP = "stale_facts_pilot"
SEED = 20261130
TRIES = 3


class CodexClient(LLMClient):
    """Graphiti's LLM client over `codex exec`. Graphiti already appends the response model's JSON schema to the
    last message; the reply is parsed and validated against that model, and a failed parse is asked again."""

    def __init__(self, log: Path) -> None:
        super().__init__(LLMConfig(model=MODEL, small_model=MODEL), cache=False)
        self.log = log
        self.calls = 0
        self.failures = 0

    async def codex(self, prompt: str) -> tuple[str, dict[str, Any], float]:
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(dir=TMP) as empty:
            process = await asyncio.create_subprocess_exec(
                CODEX, "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check", "--json",
                "-m", MODEL, "-c", f'model_reasoning_effort="{EFFORT}"', "-",
                cwd=empty, env={"HOME": CODEX_USER_HOME, "CODEX_HOME": CODEX_HOME, "PATH": f"{NODE}:/usr/bin:/bin"},
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            out, _ = await asyncio.wait_for(process.communicate(prompt.encode()), timeout=600)
        text, usage, error = "", {}, None
        for line in out.decode(errors="replace").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") == "item.completed" and (event.get("item") or {}).get("type") == "agent_message":
                text = event["item"].get("text", "")
            elif event.get("type") == "turn.completed":
                usage = event.get("usage") or {}
            elif event.get("type") in ("error", "turn.failed"):
                error = json.dumps(event)[:300]
        if error and "429" in error:
            raise RuntimeError(f"Codex usage limit (HTTP 429): stop, never fall back to a key: {error}")
        return text, usage, time.perf_counter() - started

    async def _generate_response(
        self,
        messages: list[Any],
        response_model: type[BaseModel] | None = None,
        max_tokens: int = 16384,
        model_size: ModelSize = ModelSize.medium,
        *,
        model: str | None = None,
    ) -> dict[str, Any]:
        prompt = "\n\n".join(f"[{m.role}]\n{m.content}" for m in messages)
        problem = ""
        for attempt in range(1, TRIES + 1):
            self.calls += 1
            text, usage, seconds = await self.codex(prompt + problem)
            ok, value = True, {}
            try:
                match = re.search(r"\{.*\}", text, re.S)
                value = json.loads(match.group(0)) if match else {}
                if response_model is not None:
                    response_model.model_validate(value)
                if not match:
                    raise ValueError("no JSON object in the reply")
            except (ValueError, ValidationError) as error:
                ok = False
                self.failures += 1
                problem = f"\n\nYour previous reply was not valid: {str(error)[:400]}. Reply with the JSON only."
            with self.log.open("a") as lines:
                lines.write(json.dumps({"at": time.time(), "seconds": round(seconds, 2), "attempt": attempt, "ok": ok,
                                        "size": model_size.value, "prompt_chars": len(prompt),
                                        "model": response_model.__name__ if response_model else None,
                                        "usage": usage}) + "\n")
            if ok:
                return value
        raise RuntimeError(f"codex gave no valid {response_model.__name__ if response_model else 'JSON'} reply")


class LocalEmbedder(EmbedderClient):
    def __init__(self) -> None:
        from fastembed import TextEmbedding

        self.model = TextEmbedding(EMBED_MODEL, cache_dir="/home/leemour/.cache/stale-facts/fastembed")

    async def create(self, input_data: Any) -> list[float]:
        text = input_data if isinstance(input_data, str) else str(input_data[0])
        return (await self.create_batch([text]))[0]

    async def create_batch(self, input_data_list: list[str]) -> list[list[float]]:
        vectors = await asyncio.to_thread(lambda: list(self.model.embed(input_data_list)))
        return [vector.tolist() for vector in vectors]


class NoReranker(CrossEncoderClient):
    """Graphiti's default search (RRF) never ranks with a cross-encoder; this keeps its OpenAI one out."""

    async def rank(self, query: str, passages: list[str]) -> list[tuple[str, float]]:
        return [(passage, 1.0 - n / max(len(passages), 1)) for n, passage in enumerate(passages)]


def episode(record: dict) -> tuple[str, EpisodeType, str]:
    kind = record["kind"]
    if kind == "message":
        return f"{record['author']}: {record['text']}", EpisodeType.message, f"chat {record['thread']}"
    if kind == "mail":
        meta = record.get("metadata") or {}
        body = f"From: {record['author']}\nSubject: {meta.get('subject', '')}\n\n{record['text']}"
        return body, EpisodeType.text, "email"
    return f"{record.get('author') or ''} wrote: {record['text']}".strip(), EpisodeType.text, kind


def slice_records(dataset: Path, size: int) -> list[dict]:
    """Every chain and look-alike record of the pilot, then background records to the size, in date order."""
    key = json.loads((dataset / "key.json").read_text())
    owned = {info["id"] for c in key["chains"] for info in c["records"].values()}
    owned |= {i for c in key["chains"] for i in c["lookalikes"].values()}
    records = [json.loads(line) for line in (dataset / "records.jsonl").open()]
    mine = [r for r in records if r["id"] in owned]
    rest = [r for r in records if r["id"] not in owned]
    picked = mine + random.Random(SEED).sample(rest, size - len(mine))
    return sorted(picked, key=lambda r: r["timestamp"])


def graphiti(llm: LLMClient) -> Graphiti:
    driver = FalkorDriver(host="127.0.0.1", port=16390, database=GROUP)
    return Graphiti(graph_driver=driver, llm_client=llm, embedder=LocalEmbedder(), cross_encoder=NoReranker())


async def build(dataset: Path, run: Path, size: int) -> None:
    run.mkdir(parents=True, exist_ok=True)
    llm = CodexClient(run / "codex-calls.jsonl")
    graph = graphiti(llm)
    await graph.build_indices_and_constraints()
    records = slice_records(dataset, size)
    done = {json.loads(line)["id"] for line in (run / "episodes.jsonl").open()} if (run / "episodes.jsonl").exists() else set()
    started = time.perf_counter()
    print(f"status: {run / 'episodes.jsonl'}  ({len(done)} done of {len(records)})", flush=True)
    for n, record in enumerate(records, 1):
        if record["id"] in done:
            continue
        body, source, description = episode(record)
        t0, calls0 = time.perf_counter(), llm.calls
        status, detail = "done", ""
        try:
            result = await graph.add_episode(
                name=record["id"], episode_body=body, source_description=description,
                reference_time=datetime.fromisoformat(record["timestamp"]), source=source, group_id=GROUP,
            )
            detail = f"{len(result.edges)} edges"
        except Exception as error:  # noqa: BLE001  # one record's failure is written down, the build goes on
            status, detail = "failed", str(error)[:300]
            if "429" in detail:
                raise
        row = {"id": record["id"], "status": status, "detail": detail, "seconds": round(time.perf_counter() - t0, 1),
               "calls": llm.calls - calls0, "at": datetime.now().isoformat(timespec="seconds")}
        with (run / "episodes.jsonl").open("a") as lines:
            lines.write(json.dumps(row) + "\n")
        if os.environ.get("PROBE_STOP_AFTER") and n >= int(os.environ["PROBE_STOP_AFTER"]):
            break
        if n % 10 == 0 or status == "failed":
            elapsed = time.perf_counter() - started
            print(f"{n}/{len(records)}  {elapsed:.0f}s  calls {llm.calls}  failed parses {llm.failures}  last {row}",
                  flush=True)
    await graph.close()


async def search(dataset: Path, run: Path) -> None:
    """The pilot's message queries on the graph: each fact edge mapped to records through the episodes it cites."""
    key = json.loads((dataset / "key.json").read_text())
    graph = graphiti(CodexClient(run / "codex-search-calls.jsonl"))
    names: dict[str, str] = {}
    rows = await graph.driver.execute_query("MATCH (e:Episodic) WHERE e.group_id = $g RETURN e.uuid AS u, e.name AS n",
                                            g=GROUP)
    for item in rows[0] if isinstance(rows, tuple) else rows:
        names[item["u"]] = item["n"]
    out = []
    for query in key["queries"]:
        chain = next(c for c in key["chains"] if c["id"] == query["chain"])
        old = {i["id"] for i in chain["records"].values() if i["states"] == "old" and i["kind"] != "memory"}
        new = {i["id"] for i in chain["records"].values() if i["states"] == "current" and i["kind"] != "memory"}
        edges = await graph.search(query["text"], group_ids=[GROUP], num_results=20)
        hits = []
        for rank, edge in enumerate(edges, 1):
            sources = {names.get(u) for u in edge.episodes}
            hits.append({"rank": rank, "fact": edge.fact, "old": bool(sources & old), "new": bool(sources & new),
                         "valid_at": str(edge.valid_at), "invalid_at": str(edge.invalid_at),
                         "expired_at": str(edge.expired_at)})
        old_hits = [h for h in hits if h["old"]]
        new_hits = [h for h in hits if h["new"] and not h["old"]]
        marked = any(h["invalid_at"] != "None" or h["expired_at"] != "None" for h in old_hits)
        label = ("both, marked" if marked else "both, unmarked") if old_hits and new_hits else (
            "new only" if new_hits else ("old only, marked" if marked else "old only") if old_hits else "neither")
        out.append({"qid": query["qid"], "class": label, "old_rank": old_hits[0]["rank"] if old_hits else None,
                    "new_rank": new_hits[0]["rank"] if new_hits else None, "hits": hits})
        print(f"{query['qid']:9} {label:16} old@{out[-1]['old_rank']} new@{out[-1]['new_rank']}")
    (run / "search.json").write_text(json.dumps(out, indent=1))
    await graph.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("build", "search"))
    parser.add_argument("dataset", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--records", type=int, default=150)
    args = parser.parse_args()
    if args.command == "build":
        asyncio.run(build(args.dataset, args.run, args.records))
    else:
        asyncio.run(search(args.dataset, args.run))
