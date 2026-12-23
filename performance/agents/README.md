# Agents

Measurements of what the WireCat CLIs cost the AI agent that reads their answers.

A test on the owner's real data follows [Testing agents on real data](../../docs/dev/AGENT-TESTS.md).

- [tool-choice](tool-choice/README.md) — which tool Claude Code (Sonnet 5.5) picks with every WireCat CLI and skill
  installed, 28 sessions on synthetic data: questions that name no source or name mail go to `wcat` (14 of 14,
  13 correct), questions that name Telegram go to `tg` (8 of 8, all correct), the calendar question goes to an empty
  `gcal` and stops (0 of 2); skill changes listed (2026-12-02). Round 2, after the skill and CLI fixes, with Codex
  CLI added: Claude Code and Codex each go to `wcat` first in 28 of 28 sessions, Telegram and calendar questions
  included; correct 25 of 28 (Claude) and 28 of 28 (Codex, same Claude judge); gcal-cli and files-cli were
  unreleased builds of main (2026-12-03).

- [provider-tier](provider-tier/README.md) — Claude Code (Opus, Sonnet, Haiku 5.5) and Codex CLI (gpt-6.2-astra,
  gpt-6.2-sol, gpt-6-luna) on memory-r3's synthetic archive with wcat 3.13.1, 24 questions, 2 runs each, blind joint
  judging, interim until the Kimi rows finish. Right on 20 answerable: Opus 16.5, astra 16, sol 16, Sonnet 14.5, luna 14.5, Haiku 12.5; top minus small
  tier +13.8 points (interval +3.8 to +23.8); Opus and astra within 1 question. Kimi rows wait for the plan's quota
  window; Gemini not run (2026-12-13).

- [output-size](output-size/README.md) — bytes and tokens of one answer under `--json`, `--json=<fields>`,
  `--jsonl`, `--brief` and the default text (2026-10-15). `messages list --brief` now trims listed messages: 863
  to 491 bytes per message on a synthetic job group (2026-12-11).

- [search-page-shape](search-page-shape/README.md) — what `wcat search all` prints for the agent, on the owner's real
  Telegram archive, totals only: the agent ran a fold's "+N more" command 0 times in 7 sessions (2 of 7 correct with
  the fold, 5 of 7 without); the answer is on the page for 55 of 65 questions with 20 hits in rank order, 50 with
  the fold, 52 with 10 hits (recounted 2026-12-13); the wcat row on the 20-hit build 63 of 79 against 58
  (p = 0.30) (2026-12-11).

- [skill-variants](skill-variants/README.md) — which wcat skill text makes the agent read on, on the owner's real
  Telegram archive, totals only: eleven texts, two sessions per question each, on 6 questions picked for reading on;
  a "NEVER wait for wcat, write every search and read yourself" text 8 of 12 both judges correct against 4 of 12
  for the shipped 3.14.1 skill (4 gained, 0 lost, p = 0.125); an ALWAYS-run-the-hint text got the hint run in 10 of
  12 sessions but scored 5 (2026-12-13 to 2026-12-14).

- [retrieval-lanes](retrieval-lanes/README.md) — where `wcat search all` puts the answer message for a whole question,
  on the owner's real Telegram archive, no agent, totals only: the words lane returned nothing for 33 of 65 questions
  and 1 after the fix; the answer in its first 100 16 → 40, in its first 10 9 → 26 → 28 (with other-alphabet
  spellings); the merged list's first 10 45 → 47 → 48. Conversation chunks, synonyms and one vote per message were
  tried and dropped (2026-12-10 to 2026-12-11).

- [meeting-workflows](meeting-workflows/README.md) — full meeting searches, alias pagination and cited passage reads: process count, time, output and retained evidence, plus reviewed Zoom/Memo findings acceptance.

- [meeting-communications](meeting-communications/README.md) — published-package preparation over explicitly selected messages, mail and documents, with citations, conflicts, coverage and an unchanged database.

- [meeting-project-discovery](meeting-project-discovery/README.md) — registry-only project suggestions with cited aliases, strict MCP arguments and unchanged database bytes.

- [meeting-series-inventory](meeting-series-inventory/README.md) — published CLI/MCP scheduled candidates, retained uncertainty, strict arguments and no SQLite access.

- [knowledge-graph-memory](knowledge-graph-memory/README.md) — a 2,000-record synthetic corpus and 50-question scorer for changing agreements; Memo, OpenClaw, Supermemory and Mem0 retrieval, five agent setups answering with Claude Sonnet, and memo after its search fixes: the question as typed reaches recall@1/5/10 0.40/1.00/1.00 with e5-small (2026-11-05); index variants in memory: one vector per record with EmbeddingGemma 0.50/1.00/1.00, facts from Claude Haiku did worse (2026-11-03); a 10K archive corpus with 50 questions on the hardest milestones and a 6,500-record Mem0 subset, OpenClaw + Supermemory and + Mem0 setups, and cost and limit estimates for that round, nothing run yet (2026-11-05); where memo's search lost 0.23 recall@10 against its own model, and the fix that brings the reworded questions from 0.48 to 0.62 ([meaning-loss](knowledge-graph-memory/meaning-loss/README.md), 2026-11-08); EmbeddingGemma inside memo: 0.72 of the reworded questions, 0.79 once a mail's sender moves to the end of its vector text, and why Gemma alone finds 0.94 ([gemma-in-memo](knowledge-graph-memory/meaning-loss/gemma-in-memo/README.md), 2026-11-08); [questions in other words](knowledge-graph-memory/hybrid-ranking/README.md): a hit both words and meaning found keeps its better rank, reworded recall@10 0.36 to 0.44 with the plain v3 and 10K sets unchanged (2026-11-07). Plain-words summary: [RESULTS.md](knowledge-graph-memory/RESULTS.md).

- [write-time-enrichment](write-time-enrichment/README.md) — Memo with a hosted model's facts and reworded questions
  kept beside each record (cli-core #2690), off against on, one store of 10,444 synthetic records: reworded
  questions @10 0.62 → 0.79, first place in the record's own words 0.54 → 0.48, $0.49 with gpt-4o-mini; with EmbeddingGemma 0.78 → 0.94
  (2026-11-08).

- [lifebench](lifebench/README.md) — LifeBench 2.0 (public, synthetic) English phone data in memo, search only, no
  answer model: memo hybrid with e5-small finds an evidence record in the first 10 for 70% of one persona's 288
  answerable questions (recall@10 0.32); EmbeddingGemma alone 76% (0.38) (2026-11-08). Agent pilot: OpenClaw +
  Claude Sonnet 5.5 on 46 questions, LifeBench's deepseek-chat judge: memo 93%, plain files 96%, $5.05 and $4.23.
  Leaderboard-style (memo's 40 hits once, DeepSeek-V4-Flash answers): gold evidence 96%, memo e5-small 85%,
  memo EmbeddingGemma 80% (published: gold 97.3%, Hindsight 72.0%, Mem0 61.5%), $0.34.
  All 348 questions, 20 records: gold 97%, memo Gemma 80%, memo e5-small 76% ($2.77).
  Two persons, 700 questions: memo Gemma 78%, e5-small 74% (paired p 0.045), gold 98%.
  Claude Code + Sonnet 5.5, all 348 questions, six setups (2026-11-27): files 88.8%, WireCat 85.3% (−3.4, interval
  −6.3…−0.6), Hindsight 88.5%, Honcho 91.4% (+2.6). Mem0 and Supermemory did not run.
  With search limited to records from before each question: Gemma 77.7% micro, 74.5% macro (unchanged).
  Run-to-run noise: 49 of 280 verdicts change on a plain rerun (17.5%), the total holds to about a point.

- [locomo-memory-agents](locomo-memory-agents/README.md) — 50 public LoCoMo questions (200 for Claude Code), Hermes,
  OpenClaw and Claude Code, each with plain files, WireCat memo, Hindsight, Honcho, Mem0 and Supermemory: no engine
  beat files, WireCat is within noise of files on the 50 questions in every arm, and below files on 200
  questions with Claude (3 runs: 175.3 against 181.3, −6.0, interval −11.0 to −1.3), and with DeepSeek Flash in Hermes Hindsight (−5.0), Honcho (−3.0) and Mem0
  (−6.7) are below files by the paired test. Other models with WireCat: Gemini +3.7 over DeepSeek Flash on one
  run, Grok partial at 19 questions (2026-11-25).

- [telegram-search-agents](telegram-search-agents/README.md) — the owner's real Telegram archive (954,242 messages,
  376 chats), 65 questions as he asks them, totals only: one search finds the answer in the top 20 for 42 with WireCat
  tg, 33 with qmd, 1 with Telegram's own search and 0 with jackwener/tg-cli. With an agent on 20 held-out questions,
  3 runs, tg with its skill ties qmd with its skill (Sonnet 15.7 against 16.4, Haiku 13.25 against 14.5) and reaches
  the grep ceiling; Anthropic models only (2026-11-26).

- [source-coverage](source-coverage/README.md) — a real personal Telegram account, WireCat against telegram-mcp and a
  plain export, on clean questions over 10 chats (2026-11-13). The setup was simpler than real use; read
  [AGENT-TESTS.md](../../docs/dev/AGENT-TESTS.md) before quoting it.

- [openclaw-skills](openclaw-skills/README.md) — OpenClaw lists the six WireCat skills from `~/.agents/skills`
  and marks one not ready when its CLI is missing (2026-10-29).

- [mcp-short-listing](mcp-short-listing/README.md) — an agent succeeds as often with the short MCP answer schema
  (3,323 characters for the three tools) as with the full one (17,278), on half the input tokens (2026-11-09).

- [agent-answers](agent-answers/README.md) — the before/after test for leaner agent answers (cli-core
  `tools_search` without output schemas, wcat JSON into a pipe): the same 50 LifeBench questions on Haiku 5.5 with
  wcat 1.0.0. Before (2026-11-29): over Bash 42/50, median 6 calls, $0.37; over MCP 42/50 but median 27.5 calls,
  $1.50, and 169 of 173 `wcat_tools_search` answers saved to a file. After (cli-core 3.1.0): Bash 43/50, same path;
  MCP median 13 calls, $0.98, 1 answer saved to a file, but 42 against 44 correct by majority of three runs.
  After2 with the fixes (MCP only): 44/50 (44 by majority, as before), median 9 calls, $0.93, 0 saved to a file,
  22 failed calls against 521: passes.

- [model-choice](model-choice/README.md) — Claude Haiku, Sonnet and Opus 5.5 through memo in Claude Code, 50
  LifeBench questions: 43, 43 and 48 correct, Haiku at a fourteenth of Sonnet's list price; routine agent tests move
  to Haiku, whose confirmation run found oversized `tools_search` answers (2026-11-28).

- [tools-search](tools-search/README.md) — `memo_tools_search` over a real stdio MCP server: task phrases found
  6 of 13 commands when every word had to match, 13 of 13 when ranked by the words that match; short phrases
  unchanged at 13 of 13 (2026-11-12).

- [full-use-round](full-use-round/README.md): memo as it is built (every kind imported, projects, the whole CLI) against
  Memory Bank, Mem0 and OpenViking on one synthetic Russian company, Hermes with gpt-5.6-terra. At 1x every store
  applies all 78 checks. With a matching source, Mem0, OpenViking and Memory Bank answer 15 of 15 questions and memo 14
  (it set aside a «Пеликан 2.0» message on q01). memo costs the most input tokens per task (407K against 147K to 268K
  for the other stores), because one search returns whole records. A raw export searched with rg is the ceiling row, 78
  and 15. The two judges agree on all 95 answers. Kept as the edge case of an agent under a heavy search procedure, not
  run at 10x or 100x (2026-11-29).

- [memory-r2](memory-r2/README.md): an agent with wcat in a normal setup (a 3-line prompt, a budget of memory calls,
  1,500 synthetic records of one invented owner, 15,000 at 10x), Hermes with gpt-5.6-terra, 31 questions, 3 runs per
  size. Latest (2026-12-03, wcat 3.10.11, every finished rival on the same blind sheets): right with a source within 5
  memory calls, big-output form, Claude's verdicts, mean of 3 runs. At 1x wcat-b 24.7, wcat-a 24.0, and the unranked
  rivals Mem0 16.3 (raw messages, not its best), MemPalace 12.7, Supermemory 6.7, OpenViking 4.0, Memory Bank 1.3,
  Basic Memory and Zep 0. At 10x wcat-b 23.0, Mem0 14.3. Both sizes favour WireCat: its search and skill were
  fixed on misses from this round's questions, the rivals were not tuned. On 8 unseen questions per size Mem0 is
  ahead by about one question (1x 5.3 against 4.3 of 8, 10x 5.3 against 4.0), not significant. Superseded on
  2026-12-04: on held-out set 2, frozen before any fix, wcat 3.10.18 leads Mem0 at 10x by about 3 of 16 (Pass@5 13.0
  against 9.7, Claude, 3 runs), worst wcat run above best Mem0 run, Acc@10 level, and at 1x by about 1 of 8 with
  overlapping ranges ([Held-out set 2](memory-r2/README.md#held-out-set-2-2026-12-04)). Setup and causes per
  rival: [memory-r2/rivals.md](memory-r2/rivals.md). The first run (wcat 3.4.0, 2026-12-01, superseded) is kept on the same
  page.

- [memory-r3](memory-r3/README.md): round 3 on a synthetic English archive of one UK persona (9,778 records, every
  kind through its own import), Hermes with gpt-5.6-terra, 90 answerable held-out questions in three sets plus 18
  without an answer. wcat 3.10.36 60 of 90 and qmd 61, inside the noise of each other, Basic Memory 56 and Mem0 55;
  MemPalace and Memory Bank 49, grep over the raw export 50 (the ceiling, not ranked). Every row mostly answers a
  question without an answer from a nearby record; a rerun flips 15 to 20% of verdicts (2026-12-06).
- [graph-memory](graph-memory/README.md): design, not run. Does a knowledge graph (Graphiti, Cognee keyless, Hindsight
  with its graph arm on and off) find multi-source, changed-fact and temporal evidence better than wcat, and does
  wcat get the same by following the links it already stores? Search-only Stage A, then agent and judges for rows
  that differ (2026-12-09).

- [memory-real-r1](memory-real-r1/README.md): the same agent on one person's real Telegram archive (954,242
  messages, 376 chats, totals only), 79 questions in the owner's words, 14 of them without an answer. wcat 3.10.48 58
  of 79 and qmd 2.9.0 55, not a significant gap (McNemar p = 0.66); wcat reads 2.4× less input per correct answer and
  its sessions take about twice as long; grep over the raw export 43 (the ceiling reference, not ranked). One run
  (2026-12-09, rescored the same day after fixes to the answer keys, a fairness check of the key audit, a
  first-person rule and the owner's check of the 17 questions both tools missed).

- [agent-memory-trials](agent-memory-trials/README.md): Danil Pismenny's agent memory design on synthetic Russian
  rules, Hermes with gpt-5.6-terra: with one frozen top-5 search memo applies 30 of 78 known rules (Mem0 and
  OpenViking with Agent Evolution 54, files with every rule 78). When the agent searches memory itself every engine
  reaches 77 or 78 of 78, and they differ in tokens. Corrections gate (no agent): memo, Hindsight and OpenViking 44
  of 44, Mem0 and AgentMemory 22. Rules learned from conversation: memo 48 of 48 (2026-11-27).

- [vps-2gb-hermes](vps-2gb-hermes/README.md) — WireCat tg, MAX and wcat with Hermes Agent on a 2 GB, 1 vCPU
  Hetzner VPS with no swap, small accounts, one run per task: at rest 576 MB used, tg serve 226 MB; 6 Hermes tasks
  per round (gpt-5.6-terra and claude-sonnet-5-5) peak at 1.36 GB used with at least 546 MB available, 1.48 GB
  and 432 MB with max serve as well; no OOM. Hermes's web interface build was OOM-killed at 1.3 GB during install
  (2026-12-17).

- [linear-cold-start](linear-cold-start/README.md) — two fresh agents answer five Linear requests from a cold
  start over a synthetic Linear (2026-12-03).
