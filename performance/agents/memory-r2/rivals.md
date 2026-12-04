# Memory round 2: the rivals at 1x, how each was set up and why it scored as it did

**Correction, 2026-12-04.** Independent audits found that two rows did not measure the tool:

- **memory-bank-b is withdrawn.** It failed the build check: 0 of 31 answer values were stored. Memory Bank is built
  for coding repositories, not for recall from a chat and mail archive. The fair test of it is
  [agent-memory-trials](../agent-memory-trials/README.md), 78 of 78 known checks applied.
- **zep-a is withdrawn.** It measured learning zepctl, Zep's admin CLI, under the 10-call stop, not Zep's memory.
- The 31 questions are wcat's dev set: wcat was fixed on their misses during the round and the rivals were not. So
  the joint table cannot show a wcat lead on its own. Some counting rules also cost verbose rivals more than wcat:
  [round page](README.md#scoring-rules-that-cost-rivals-more-than-wcat).

Run 2026-12-02 to 2026-12-03 on the round's synthetic 1x set (1,500 records, 773 conversation units). The scores are
on the [round page](README.md#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet), on one blind sheet per
question with wcat 3.10.11. This page holds the setup of each rival, how its agent behaved, and what explains its
score. The harness is [wcatbench#43](https://github.com/WireCatLabs/wcatbench/pull/43) (round `memory-r2`,
amendments AM-11, AM-12, AM-14 to AM-16, AM-18 and AM-19).

## Why it was run

The owner asked why the round compares so few memory tools, and not the ones in the benchmarks we studied
([docs/research/memory-benchmarks/](../../../docs/research/memory-benchmarks/)). The question it answers: does wcat
still lead when more of the tools people use run next to it, each set up the way its own docs say? The decision it
feeds is which rivals the public comparison names, and which claims hold for them.

## Which tools, and why not the others

A rival must cost $0 (a subscription or a local model), use no Chinese servers, send no telemetry while it runs, take
dated records, and be callable by an agent (a CLI or an MCP server). Hosted rivals see synthetic data only and stay on
their free plans.

| Tool | Verdict | Why |
|---|---|---|
| Mem0 (hosted) | Run, 1x and 10x | Raw adds (`infer=False`). Its extraction (`infer=True`) was tried in two paid pilots and not built (below). |
| OpenViking | Run | Local, Codex for summaries. |
| Memory Bank | Run, then withdrawn (2026-12-04) | Asked for by the owner. Failed the build check: 0 of 31 answer values stored. Built for coding repositories, not archive recall. |
| MemPalace 3.12 | Run | No LLM; a multilingual embedder (embeddinggemma). |
| Basic Memory 1.0 | Run | Markdown and SQLite, no LLM; a multilingual MiniLM embedder. |
| Zep Cloud | Run, then withdrawn (2026-12-04) | Free plan, through its own CLI `zepctl`. zepctl is an admin CLI, so the row measured learning it, not Zep's memory. |
| Supermemory (hosted) | Run | Free plan, through its own CLI `supermemory`, telemetry off. Its self-hosted engine is closed. |
| Hindsight 1.3 | Run, 1x (2026-12-04) | Local, with a native Codex provider. Scores and setup: [round page](README.md#hindsight-on-the-rounds-31-questions-2026-12-04). |
| Graphiti 0.32 | Not finished | Through the Codex subscription and a local proxy. The proxy answered "overloaded" for most of the build. |
| Cognee | Not started | Its default graph extraction needs an LLM API. |
| Letta / MemGPT | Out | An agent harness that would replace the agent under test. |
| MemOS | Out | Its plugin sends telemetry to an Alibaba Cloud endpoint by default. |
| Memobase, Memori, Honcho | Out | Need an LLM API key for every add or query. |
| claude-mem | Out | Its import keeps only the last 30 days. |
| LangMem | Out | A library with no CLI or MCP server. |

Each tool's verdict comes from its own repository, docs or pricing page, read 2026-12-02 and 2026-12-03.

## Setup

Every row gets the same conversation units (a chat day, a mail thread or one record, with its date), the same agent
(Hermes on gpt-5.6-terra, Codex subscription), the same 3-line prompt plus one sentence naming the row's tool, the
same time zone (Europe/Moscow), a closed network and the same stop at 10 memory calls. A row ending in `-b` runs with
the vendor's own agent skill, `-a` with none (the vendor ships none for its CLI). A hosted tool or one with a key is
reached through a read-only relay on the host: the agent never sees the key, and any command that writes is refused.

| Row | Tool | Store | Build |
|---|---|---|---|
| mempalace-b | MemPalace 3.12.0, `init --no-llm --lang ru,en`, embeddinggemma, its projects mode | 773 files, 39 MB | 786 s, local |
| basic-memory-b | Basic Memory 1.0.0, hybrid search, multilingual MiniLM, reranker off (its only local one is English) | 773 notes, 30 MB | 299 s, local |
| zep-a | Zep Cloud through zepctl 0.3.3, one user graph, Zep's own extraction and search | 773 episodes, all processed | 27 s to send; 6,678 of 10,000 free credits |
| supermemory-a | Supermemory through its CLI 5.1.2, its default memory pipeline and hybrid search | 773 documents, 706 memories | 550 s to send; within the free plan |
| mem0-b | Mem0 hosted, raw adds (`infer=False`) | 773 adds | see the [first run](README.md#setup) |

Deviations, named:

- **The CLI, not the vendor's preferred path.** MemPalace and Basic Memory prefer their MCP server or their Hermes
  plugin. The round reaches every rival through its CLI behind the relay, so MemPalace's diary and Basic Memory's
  per-turn capture are not used.
- **Supermemory's dates.** Its CLI's batch command drops each document's date, which its own backfill guide says to
  set. The build calls the same batch endpoint directly, with the date.
- **Basic Memory's project list.** Its top-level `bm project list` is refused by the relay and counted as a memory
  call. `bm tool project list` is allowed and counts as orientation. An agent reached for the refused form once in the
  pilot.

## How each agent behaved

Medians per session, 93 sessions per row; ranges are over the 3 runs.

| Row | Memory calls (P90) | Orientation calls | Input / output tokens | Seconds | Calls over 12,000 characters |
|---|---|---:|---|---:|---:|
| mempalace-b | 6–7 (10) | 3 | 49K–54K / 0.55K | 66–130 | 5–9% |
| basic-memory-b | 10 (11–13) | 5 | 244K–263K / 0.87K | 156–204 | 32–35% |
| zep-a | 10 (11–12) | 9–10 | 77K–88K / 1.1K | 73–84 | 10–13% |
| supermemory-a | 3 (6–8) | 2 | 54K–63K / 0.42K | 52–56 | 52–57% |

The rival sessions ran 5 at a time on a busy machine, so the seconds are not those of a quiet one.

## Why each scored as it did

Scores are out of 31, Claude's verdicts, mean of 3 runs (min–max), from the round page's joint table. Pass@5 counts
an answer that is right with its source within 5 memory calls; in the big-output form a call that printed over
12,000 characters counts as several. Acc@10 allows 10.

- **mempalace-b: 12.7 (10–15) at Pass@5, 26.3 (25–29) at Acc@10.** Its outputs are short, so the two forms are
  nearly equal. It needs a median 6–7 calls, so many right answers land after the fifth call.
- **supermemory-a: 6.7 (6–8) in the big-output form, 21.0 (19–24) in the plain form.** In the plain form it is close
  to mem0-b (22.0). More than half of its calls print over 12,000 characters, and the big-output form charges for that.
  Note, 2026-12-04: key k20 is wrong, and supermemory-a was scored wrong on it in all 3 runs for an answer the archive holds
  ([round page](README.md#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet)).
- **basic-memory-b: 0.0 at Pass@5, 22.0 (20–24) at Acc@10.** It finds answers, but late: its median session uses all
  10 memory calls. Its `--json` output escapes Cyrillic (`\u0441…` for `с`), which makes every result longer, and it reads
  about 250K input tokens per session, 5 times mempalace-b.
- **zep-a: 0.0 at Pass@5, 10.0 (7–12) at Acc@10.** Most sessions spend 9–10 calls learning the CLI (help pages; Zep's
  agent skill covers its SDK, not zepctl), and zepctl's default search fails with "--limit is not supported with
  scope auto". This is how the tool ships; the prompt was not tuned for it. Correction, 2026-12-04: withdrawn.
  zepctl describes itself as a CLI for administering Zep projects. It is not how agents reach Zep's memory (its SDK or
  an MCP server). The stop refused a read in 89 of 93 sessions, zepctl rejected its own default search 162 times in
  60 sessions, and each failed or refused call was counted. So 0.0 is a score for the admin CLI under this harness, not
  for Zep.
- **memory-bank-b (withdrawn 2026-12-04): 1.3 (0–2) at Pass@5, 4.7 (4–5) at Acc@10.** Its curated bank held 0 of the
  31 answer values. Following its own install rules, it pointed to the archive instead of copying facts, and the
  harness then removed the archive. Every point was a correct "not found" on a question with no answer, which the
  no-memory control also scores. This says Memory Bank does not fit this task. It says nothing about its retrieval.
- **Mem0 at its best was not built.** Two pilots of 20 units with its fact extraction (`infer=True`), on the model
  `deepseek/deepseek-v4.1-flash` through OpenRouter with synthetic data only. That model is an exception to the
  round's no-Chinese-servers rule, approved by the owner for synthetic data in this round. The first kept 1 memory from 20 units, the second, with Mem0's documented `custom_instructions` asking for
  every name and date, kept 4 memories in 2 units. The bar set before the pilot was 15 of 20 units. The two pilots
  cost $0.27 in all. Interpretation: Mem0's extraction is made for facts about a user in a conversation, not for an
  archive of other people's messages.

## A finding about secrets

`supermemory --help` prints the first 30 characters of the API key it was given. The relay masked only the whole
key, so in the first pilot the prefix reached the agent's transcript and, through it, the model provider. The relay now masks any run of 8 or more
characters that starts a key, and the canary checks every rival CLI's help output for one. The sessions on this page
ran after the fix.

## Not measured

- Graphiti, whose store had not finished building. Hindsight ran later, at 1x only: see the
  [round page](README.md#hindsight-on-the-rounds-31-questions-2026-12-04).
- Cognee, and any rival through its MCP server or Hermes plugin instead of its CLI.
- The rivals at 10x, except mem0-b (on the round page).
- Timing on a quiet machine.
- Any rival on real data. This is a synthetic set; real-data results stay private.
