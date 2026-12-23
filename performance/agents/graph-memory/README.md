# Graph memory: does a knowledge graph find what wcat misses? (design, not run)

**Status: design, 2026-12-09.** No benchmark has run. No store was built, no question was written, no model was
called. One read-only count was made on an existing round 3 store ([link density](#link-expansion-what-wcat-stores-and-the-minimal-code)). The order from here is the one in [BENCHMARK-RUNBOOK](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale):
an independent review of this design, then the owner's look and his answers to the
[open decisions](#open-decisions-for-the-owner), then Stage 0.

## Why this is run

People in public chats ask the owner: "why not a knowledge graph for agent memory?" Graph memories (Graphiti, Cognee,
the graph arm of Hindsight, Mem0's graph mode) are the popular answer to multi-hop questions and to facts that change.
The owner has no numbers of his own to answer with. Published results do not answer it either:

- No published work turns the graph arm of one memory on and off on the same store and the same questions. So nobody
  knows how much of a graph memory's score comes from the graph.
- Our own rounds never finished a graph rival. Graphiti's store never finished building in round 2
  ([rivals.md](../memory-r2/rivals.md#which-tools-and-why-not-the-others)), Cognee never started, and round 3 had
  neither ([memory-r3, not measured](../memory-r3/README.md#what-was-not-measured)).

**The question.** On the same data and the same questions, does a graph memory find the records behind multi-source,
changed-fact and temporal questions better than wcat? And if it does, does wcat get the same gain by following the
links it already stores, with no graph database and no model at write time?

**The decision it feeds.** "wcat + link expansion" below means the better of `wcat` and `wcat-links-1` at the stage
where they are compared: if link expansion ties wcat at Stage A, it does not go to Stage B, and graph rows are compared
with `wcat` there.

| Outcome | Decision |
|---|---|
| wcat + link expansion beats wcat, and no graph row beats wcat + link expansion | Build link expansion in wcat (MEMO-26's link read, used by search). No graph export. |
| A graph row beats wcat + link expansion on a question type, at Stage B | Write the design of MEMO-30 (export part of the store into a graph tool) for that type only. |
| No row beats wcat at Stage A, or the gain disappears at Stage B | Close the graph question in public, with the scope of this test and the measured cost of each graph build. |
| Hindsight's graph arm on and off give the same result | A public finding on its own: in this setup the graph arm adds nothing measurable. |

MEMO-26 and MEMO-30 are in [wirecat's BACKLOG_LATER](https://github.com/WireCatLabs/wirecat/blob/main/docs/dev/BACKLOG_LATER.md).
MEMO-30 waits for "the knowledge-graph test (MEMO-29, Hindsight first)". This design is that test.

## What earlier rounds already show

These numbers are why the test targets multi-hop, multi-source, changed-fact and temporal questions. Each was one run
or a few questions, so read them as hints.

- **LifeBench, Claude Code, all 348 questions of one person, one run**
  ([lifebench](../lifebench/README.md#results-348-questions)). Multi-hop (104 questions): files 79.8, WireCat 73.1,
  Hindsight 81.7, Honcho 87.5. WireCat's gap to files was largest in multi-hop, temporal, pattern and conflict.
- **LifeBench, search only** ([lifebench](../lifebench/README.md#by-category-recall10-hit10-in-brackets)). Multi-hop
  recall@10 was 0.17 for memo's hybrid search against a ceiling of 0.73. Single-hop was 0.43 against 0.98.
- **Round 2, by question type** ([memory-r2](../memory-r2/README.md#results-by-question-type)). Multi-source: wcat-b
  0 of 6 sessions right within 5 memory calls, Mem0 3 of 6, OpenViking 4 of 6. Temporal: wcat-b 3 of 9, Mem0 7 of 9.
  Those are 2 and 3 questions, on wcat's dev set.
- **Round 3** ([memory-r3](../memory-r3/README.md#what-it-showed)). Rows lose most often by choosing among records
  they saw, not by missing them. So a gain at search level may not become a gain in answers. That is why this
  design has two stages.

## Setup in one paragraph

Stage A asks every row's own search the question as typed and checks which records come back. No agent, no judge, no
model call at query time. It is free except for the graph builds. Stage B gives an agent each row that differs from
wcat at Stage A, and two blind judges score the answers. The data is the synthetic English archive of round 3 and the
public LifeBench set. No real data of the owner goes anywhere. Hosted models see synthetic or public data only.

## Rows

Every row runs as it ships, pinned and frozen at Stage 0. A later release is a new row and an amendment.

| Row | What it is | Graph | Model at write time | Stages |
|---|---|---|---|---|
| `wcat` | wcat as shipped (control). Pin the npm version at Stage 0 (3.10.52 on 2026-12-09), its default EmbeddingGemma, its skill | no | none, local embedder | A, B |
| `wcat-links-0` | `wcat` + 1 hop over the `links` table only, MEMO-26 as written | stored links | none | A |
| `wcat-links-1` | `wcat` + 1 hop over links, reply parent, mail thread, conversation and meeting to calendar event | stored structure | none | A, B if it passes |
| `wcat-links-2` | `wcat-links-1` + records that share a person, with a hub cap | stored structure + people | none | A, B if it passes |
| `cognee-graph` | Cognee keyless: GLiNER extraction, which Cognee calls a demo, and its local fastembed embedder | entity graph | none, local GLiNER | A, B if it passes |
| `cognee-chunks` | the same Cognee store, searched with `CHUNKS` (vectors over chunks, no graph) | none | none | A (ablation) |
| `graphiti` | Graphiti (graphiti-core 0.32.1 on 2026-12-09), its default LLM extraction through the owner's Codex subscription | temporal entity graph | Codex, through the local proxy | A, B if it passes |
| `hindsight-graph-on` | Hindsight (1.3.1 on 2026-12-09), defaults, its native `openai-codex` provider | entity, semantic and causal links | Codex | A, B if it passes |
| `hindsight-graph-off` | the same Hindsight store, `enable_graph_retrieval: false` for the bank, everything else unchanged | arm off | Codex (same build) | A, B if on and off differ |
| `grep` | the raw export searched with `rg`. "Ceiling, not a tool people use." Never ranked | none | none | A, B |
| `perfect@k` | the best score any search could reach at that k | | | A only |
| `gate-key`, `gate-none` | an agent with only the evidence records, and one with no memory. Admission controls | | | B pilot only |

**Two kinds of comparison.** The three ablations (`wcat` against `wcat-links-*`, `cognee-graph` against
`cognee-chunks`, `hindsight-graph-on` against `-off`) change only the graph inside one tool. Each tool keeps its own
embedder, ranker and output. So the ablations isolate what the graph adds. The rows across tools show the products as
people use them, but they also differ in embedder and ranker. A public claim about "a graph" cites the ablations.

**Why these rivals.** Graphiti and Cognee are the graph memories people name. Hindsight is a memory people use, with a
graph arm that its config can turn off. Its docs list `HINDSIGHT_API_ENABLE_GRAPH_RETRIEVAL` ("Run the entity/link
graph traversal arm. `false` skips those queries and returns no graph results") as a setting a bank can override
(the repository `vectorize-io/hindsight` now redirects to `hindsightai/hindsight`;
[configuration, recall pipeline stages](https://github.com/hindsightai/hindsight/blob/main/skills/hindsight-docs/references/developer/configuration.md),
read 2026-12-09; the same line is in the docs at tags v1.3.0 and v1.3.1). Since 0.5.0 its only graph algorithm is
`link_expansion`: expansion from semantic seeds over entity, semantic-neighbour and causal links
([0.5.0 notes](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/blog/2026-04-07-version-0-5-0.md)).
That is the published counterpart of `wcat-links-*`. Mem0's graph mode and Zep Cloud are not in this round (see
[not measured](#what-this-does-not-measure)).

### Each row at its best, and the named deviations

- **wcat.** Built with the CLIs' own offline imports, as in round 3
  ([record kinds](../memory-r3/README.md#record-kinds-and-how-each-reaches-wcat)), with round 3's named deviations
  (DEV-S, DEV-W, DEV-Z, DEV-T, DEV-C, DEV-B).
- **Cognee.** Cognee's docs say that with no LLM key it "extracts the graph with the local GLiNER model and embeds with
  a local embedding model", and that "the bundled GLiNER extractor is a demo"
  ([README, run locally without an LLM](https://github.com/topoteretes/cognee/blob/main/README.md), read 2026-12-09).
  The row is labelled "Cognee keyless (GLiNER demo), not Cognee at its best". Cognee with its LLM extraction is not
  run: the owner chose no LLM at write time for it. Settings: `GRAPH_EXTRACTOR=gliner_demo`, models downloaded before
  the build and the network closed after, `GLINER_AUTO_INSTALL=false` (otherwise it installs at run time),
  `TELEMETRY_DISABLED=1` (it also turns off dlt's telemetry,
  [runtime configuration](https://github.com/topoteretes/cognee/blob/main/docs/runtime-configuration.md)). One
  Cognee document per unit, named by the unit id, so every result carries its source. Stage 0 checks which query type
  returns context and references with no LLM: `HYBRID_COMPLETION` or `GRAPH_COMPLETION` with `only_context`, and
  `include_references`.
- **Graphiti.** As round 2 built it ([AM-18](https://github.com/WireCatLabs/wcatbench/blob/main/src/wcatbench/pipeline/memory_r2_graphiti.py)):
  `OpenAIClient` (the Responses API with strict schemas; Codex refused the generic client's schemas with HTTP 400),
  Graphiti's default model, `add_episode_bulk` with each unit's date as `reference_time`, embedded FalkorDB Lite,
  telemetry off. Graphiti's docstring says edge invalidation (`valid_at` / `invalid_at`) runs in the bulk path as in
  `add_episode` ([graphiti.py](https://github.com/getzep/graphiti/blob/main/graphiti_core/graphiti.py), read through
  Context7 2026-12-09). Named deviations: the embedder is local qwen3-embedding:0.6b on Ollama, as in round 3, because
  Graphiti's default is OpenAI's paid API; no cross-encoder, because its only reranker is OpenAI's.
- **Hindsight.** As round 3's small build: native `openai-codex` provider, its local embedder and reranker
  (bge-small-en-v1.5 and hs-rerank-1 in that build's effective config), observations at their default. One store; the
  two rows differ only in the bank's `enable_graph_retrieval`. Budget, the temporal arm and the reranker stay at
  their defaults in both.
- **grep.** Stage A: `rg` over the raw export with the question's content words joined by OR, files ranked by the
  number of distinct words matched. Stage B: the agent with the raw export read-only and `rg`, `jq`, `pdftotext` and
  Python, as round 3's grep reference.

## Link expansion: what wcat stores and the minimal code

**What exists.** cli-core keeps a `links` table (from, to, kind, source, role) with 16 link kinds
(`src/store/sqlite/link-kinds.ts` in cli-core). MEMO-26 says no command reads it. That line is partly stale:
`files … relationships list` already lists one document's links (`src/cli/documents/knowledge.ts`, the
`relationships` command). Messenger search can already show a hit's reply thread. No search follows links from a
hit to other records.

**How dense it is.** A read-only count on round 3's wcat store (1x, built 2026-12-05, read 2026-12-09):

| What | Rows |
|---|---:|
| `links`, all | 3,280 |
| event → person, `related-to` | 3,161 |
| document → (no target record), `links-to` | 92 |
| document → person, `links-to` | 20 |
| document → document, `links-to` | 7 |
| `involvements` (a record and a person in it) | 12,348 |
| conversations | 692 |
| largest number of records one person is in | 4,004 |

So MEMO-26 taken literally links 7 pairs of records. `wcat-links-0` is pre-registered with an expected gain of about
zero. The useful edges are the structure wcat stores outside `links`: reply parents, mail threads, conversations,
meetings and their calendar events, and people. That goes beyond MEMO-26's text, and the page says so.

**Stage A needs no product code.** A script in wcatbench:

1. Runs `wcat search all "<question>" --json --limit 5` as the `wcat` row does.
2. For each of the 5 hits, reads its neighbours from the store, read-only (`mode=ro&immutable=1`):
   - `wcat-links-0`: `links` rows whose both ends are records.
   - `wcat-links-1`: plus reply parent (`messages.reply_to`, `emails.in_reply_to`), the same mail thread
     (`emails.email_thread_id`), the same conversation (`conversation_messages`), and a meeting and its event
     (`meetings.event_id`).
   - `wcat-links-2`: plus records that share a person through `involvements`, skipping any person in more than 50
     records. The owner of the archive is in 4,004.
3. Picks the best neighbour of each hit: reply or thread first, then an explicit link, then meeting to event, then a
   shared person; ties go to the record closest in time to the hit. A neighbour whose unit is already in the list is
   skipped, and the next best is tried.
4. Returns the 5 hits, each followed by its neighbour, cut at 10 distinct units (see [metrics](#metrics)).

**Most thread edges stay inside a unit.** A unit is a chat day, a mail thread or one record. So a neighbour in the
same mail thread or the same chat day is already in the hit's unit and adds nothing. What can add a unit is a reply
to a message of another day, a conversation that spans days, a meeting and its calendar event, and a shared person.
That is why H1 below expects only a small gain.

Before Stage A, a check on 5 dev questions shows what `wcat search all --json` already returns around a hit, so
the expansion never counts context that wcat already prints.

**Product code, only if Stage A passes.** One store read in cli-core that returns the neighbours of a list of records
in one SQL union over the tables above. The search service calls it after ranking. The renderer prints one "linked"
line under a hit: the edge kind, the record, its date and a short snippet. No new table, index, migration or model.
About one store method, one render change and their tests. The owner prefers no new flags, so the default output
changes; that is part of what Stage B tests. Stage B runs it as a local, unreleased build, labelled "prototype".

## Data

### The archive: round 3's corpus

Round 3's corpus `v3-rw` (md5 `af6b1330`): one UK office worker over two years, 9,778 records, 5,681 messages, every
kind through its own import ([memory-r3](../memory-r3/README.md#the-persona-and-the-archive)). It is synthetic and
public ([dataset](https://github.com/WireCatLabs/wcatbench/blob/main/docs/datasets/memory-r3.md)). Its 1x is 2,971
units, the conversation units Mem0, Hindsight and Graphiti got in round 3 (mail 1,245, document 288, task 288,
payment 260, message 257, calendar 230, transcript 188, call 127, note 88; `memory-r3.yml`, `adds_1x`).

**Two sizes.** How many units the slice needs is checked in Stage 0 before any cost is final.

- **Slice, for Stage A.** A graph build of all 2,971 units on the Codex subscription is too big to try first
  ([cost](#cost-and-time-per-stage)). The slice holds, in this order: every unit with evidence or a trap for the new
  questions; for each key, 10 same-kind distractors (round 3's A3 gate asks for at least 10), drawn by seed from units
  of the same kind and month that hold none of the key's values, shared between keys where they overlap; then a
  seeded random draw of other units up to 600. About 40 keys × (about 2 evidence + 2 trap + 10 distractor units) is
  about 560 units before overlap, so the background draw may be small. If the first two parts pass 600, the slice
  grows to fit them, the background is dropped, and every cost line is scaled by the new size before the owner's yes.
  Every row of Stage A runs on the same slice.
- **The slice is rich in evidence.** Evidence and traps may be a third of it or more. Then any neighbour or any graph
  hop is more likely to land on evidence than in the full archive, which inflates the gains of both the link rows and
  the graph rows. So a graph win seen only on the slice cannot close the question in public: it needs Stage B on full
  1x, or at least Stage A on full 1x for that row.
- **Full 1x, for the free rows and for Stage B.** The free rows (`wcat`, `wcat-links-*`, `cognee-*`, `grep`) also run
  Stage A on the full 1x. That measures how much the slice changes their scores, at no cost. Stage B runs on the full
  1x by default. A slice of about 600 units is likely about 200,000 tokens and fits in the agent's context.
  AGENT-TESTS allows that only when a call budget and no access to raw files stop the agent from reading it whole
  ([data](../../../docs/dev/AGENT-TESTS.md#data)). Stage B has the 30-call guard and no raw files outside `grep`, so
  Stage B on the slice is the second option ([decision NEED B1](#before-stage-b)): no new graph build, with the
  evidence-rich slice named as its weakness. Stage 0 counts the slice in o200k tokens.

### Question sets

**Spent, not used for results.** heldout-1 and heldout-2 (wcat was fixed on them), heldout-3 (the skill choice ran on
it), the dev set, and round 2's sets (wcat's dev set, on another corpus).

**G1: new questions from unused storylines (primary).** Round 3 split its 100 storylines into dev 26, held-out 51 and
spare 23 before any question was written (`sealed/partition.json`). An id scan of every sealed set, the dev set and
the leak files (2026-12-09) finds 12 spare storylines touched as evidence, trap or unanswerable material, and 11 never
touched. Those 11 hold 91 facts that may become keys, by shape:

| Group | Shapes (facts) | Facts |
|---|---|---:|
| multi-source | chain 9, list 6, context 7, a question and its answer across turns 12 | 34 |
| changed fact | correction 13, cancellation 10, contradiction 12, status 6 | 41 |
| temporal | routine that moved 4 | 4 |
| other | said in passing 10, never stated outright 2 | 12 |

- Written with round 3's generator and gates: the writer sees fact fields only, a third call adds typos, an answer-leak
  check by the other model family, the keyword gate (B1), the key audit by both families, and KEYS-LATEST (the latest
  record that states a current value wins) ([question sets](../memory-r3/README.md#question-sets)).
- Temporal questions are also written from changed-fact and chain facts that need a date or an interval ("how long
  after", "before the move"), so the temporal group is not only 4 facts.
- Expected yield: about 40 answerable questions (about 16 multi-source, 18 changed-fact, 6 temporal) plus 6 without an
  answer. The set's size is what passes the gates, reported by count.
- Stage 0 repeats the scan by evidence and trap record ids, not only fact ids, and drops any storyline that a sealed
  set touches.
- Sealed before any Stage A query. The questions and keys are not published. This page will show totals only.

**LifeBench MR, TR and KU (secondary, larger).** LifeBench 2.0 ([repo](https://github.com/1754955896/LifeBench)) has 10
people. We ran 2 (fenghaoran, maxiulan). Stage 0 draws 1 of the other 8 by a fixed seed. Its multi-hop (MR), temporal
and knowledge-update (KU) questions are scored against LifeBench's own gold evidence. For fenghaoran these were 104,
46 and 48 questions, some in two groups. LifeBench is public and synthetic, and wcat was never tuned on these people.
Stage A only, with the free rows, unless the owner adds the subscription rows (Stage A2).

**Round 2's multi-source and temporal questions: not used.** They are Russian, on round 2's 1,500-record corpus, and
wcat's dev set. Scoring them needs every graph row built again on 773 units, and for Graphiti that is the build that
failed. Recommended: drop them. The other choice is a dev-only side check with its own build cost
([decision NEED A6](#before-stage-0-and-stage-a)).

## Metrics

**Unit of scoring.** A graph row returns facts or chunks, and wcat returns records. Every result is mapped to the
unit it came from: a Graphiti fact to its source episodes, a Hindsight fact to its document, a Cognee chunk to its
document, a wcat record to its unit. Scoring is by unit for every row. **k means k distinct units**, for every row:
walk the results in order, add each result's units in the order the row gives them, skip units already listed, and
stop at k. A Graphiti fact that cites 4 episodes so fills up to 4 places, and a list cut inside a fact keeps the
first units it names. LifeBench is scored by record for the free
rows, as on its own page, and by day unit when a subscription row joins.

### Stage A (search only)

- **All-evidence@10 (primary).** The share of questions whose evidence units are all in the first 10 results. For a
  multi-source question that is the point.
- Evidence recall@5, @10 and @20, and hit@10 (at least one evidence unit).
- **Value@10.** The key value, in any of its written forms, appears in the text the row returned. This catches a fact
  that names its source but not the value, and a summary that holds the value with no source.
- **Current-first@10, changed-fact questions.** The current value's evidence is in the first 10, and no record or fact
  with an old value ranks above it, unless the row marks it as no longer valid (Graphiti's `invalid_at`). Graphiti's
  marking is also counted on its own.
- **At equal size.** Recall within the first 8,000 characters of output, because graph rows return short facts and
  wcat returns snippets.
- Time per query and, for the graph rows, nothing else: no query-time model is allowed in Stage A.

### Stage B (agent and judges)

As in round 3: prompt B (the date line, one line naming the memory, the question, no procedure), one agent, a silent
guard at 30 memory calls, calls counted from the transcript, two blind judges on one sheet per question with the value
rule and KEYS-LATEST. Primary: right answers out of the answerable G1 questions, mean of 3 runs. Also: right within 5
memory calls, "not found" on questions without an answer, stale values given as current, memory calls, input tokens,
seconds.

## Pre-registered hypotheses and gates

Fixed before any data, in the round config. A change after data is an amendment written before the rerun it allows.
Counts are on G1's answerable questions; n is what the gates leave (about 16 multi-source, 18 changed-fact, 40 in all).

**What the test can detect.** The exact two-sided McNemar test counts only the questions one row gets and the other
does not. A 3 to 0 split gives p = 0.25, 5 to 0 gives p = 0.06, 6 to 1 gives p = 0.11, 7 to 1 gives p = 0.07. So at
p < 0.10 a row needs a net gain of about 5 questions with almost no losses. One number is used everywhere below:
**a net gain of 5 or more and p < 0.10**. Smaller gains are reported as "not distinguishable on about 40 questions".
The graph rows are tested in a fixed order, Holm-corrected at family alpha 0.10, as round 3's config did:
`hindsight-graph-on`, `graphiti`, `cognee-graph`.

| Id | Hypothesis | Measured as | Passes when | Expected |
|---|---|---|---|---|
| H1 | Following stored links finds the second source | `wcat-links-1` against `wcat`, all-evidence@10, all of G1, multi-source reported apart | net 5 or more, p < 0.10, and no group loses more than 2 | small gain, likely not distinguishable |
| H1.0 | The `links` table alone does nothing here | `wcat-links-0` against `wcat` | net change within ±1 | passes |
| H2 | A graph row finds the sources better | each graph row in the fixed order against the better of `wcat` and `wcat-links-1`, all-evidence@10, all of G1 | net 5 or more, Holm-corrected p < 0.10 | open |
| H3 | Graphiti's validity puts the current value first | `graphiti` against `wcat`, current-first@10, changed-fact | net 5 or more, p < 0.10 | open |
| H4 | Hindsight's graph arm matters | `hindsight-graph-on` against `-off`, all-evidence@10, all of G1 | net 5 or more, p < 0.10 | change within ±2 |
| H5 | Cognee's graph matters | `cognee-graph` against `cognee-chunks`, as H4 | as H4 | open |
| H6 | The same holds on LifeBench | the H1, H2 and H5 comparisons on MR recall@10, paired bootstrap | 5 points or more, interval above 0 | open |

**Gate A → B.** A row joins Stage B only if, on G1 against `wcat`, its all-evidence@10 or its current-first@10
differs by a net 5 or more questions, or the exact McNemar test gives p < 0.10. Both directions count. This is the
same number as the hypotheses, so a row that passes its hypothesis always reaches Stage B. A row that
ties `wcat` at Stage A does not go to Stage B. Its public line is "no difference at search level". `wcat` and `grep`
always run Stage B. A row also needs its setup gates (below) passed.

**Stage B decision rule.** A row "beats" another when the exact McNemar test on the per-question majority over 3 runs
gives p < 0.10, as round 2's final comparison did. On about 40 questions that needs a net of about 5. A smaller
difference is reported as not distinguishable. Round 3 measured that a plain rerun flips 15 to 20% of verdicts.

## Stages

Every stage starts only after the one before it has a review file that says `go`. The `bench-preflight` checklist
runs before every store build and every run. A gate that trips stops the batch and follows the
[deviation procedure](../../../docs/dev/BENCHMARK-CHECKLISTS.md#when-a-gate-or-an-expectation-trips).

**Stage 0: prepare (free, except question writing).**

1. Pin every row: `npm view @wirecat/wirecat deprecated`, the PyPI and GitHub versions, the default models of those
   versions, written into the round config with the docs read and their dates.
2. Check that each row runs with no telemetry and no call home: Graphiti `GRAPHITI_TELEMETRY_ENABLED=false`, Cognee
   `TELEMETRY_DISABLED=1` and no Hugging Face fetch once the models are local, Hindsight, and any ONNX runtime
   telemetry. Each build runs on a closed network except the Codex endpoint it needs.
3. Check that each row's search returns a source for every result, and that Cognee's chosen query type needs no LLM.
   A row with no source per result is scored by value@10 only, and the page says so.
4. Write G1 (above). Run the data checks and the key lint as code.
5. Draw the LifeBench person. Build the slice, count it in records and o200k tokens.
6. Write the Stage A scorer and the link expansion script. Freeze the judge for Stage B now: round 3's value rule, the
   calibration items including a stale value and a near name, the masks.
7. Disk: `df -h / /home`. On 2026-12-09 `/home` had 16 GB free.

**Stage A pilot: 20 units per built row, 2 questions per row.** Free rows first. Then Hindsight and Graphiti each build
20 units, and each reports calls, failed calls, 503 and 429 replies per hour, input and output tokens, seconds, calls
per unit for units 1 to 10 and 11 to 20, store size and coverage. Each gives its extrapolation to 600 and to 2,971
units, at the higher per-unit rate. Nothing builds past 20 units until the owner has seen these numbers.

**Stage A.** Slice builds, then the setup gates, then every G1 question through every row. The free rows also run on
the full 1x and on the LifeBench person.

- **Setup gates** ([runbook](../../../docs/dev/BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored)):
  each store holds at least 90% of the answerable keys' values, read from the store itself; volume within the range
  set per row. For Graphiti and Hindsight, coverage is reported twice: in the stored episode or document text (should
  be about 100%) and in the extracted facts (what their graph search can reach).
- **Graphiti checkpoint at 100 units.** It stops if calls exceed 2 times the estimate (3,000 at 15 per unit) or more
  than 20% of calls failed after retries.

**Stage A2, optional.** Hindsight and Graphiti on the LifeBench person, one episode per day (365 units), scored by day
unit for every row. Only with the owner's yes ([decision NEED A5](#before-stage-0-and-stage-a)).

**Stage B pilot.** Stages of 2, 5 and 15 questions, 1 run, on `wcat` and `grep` first, then the rows that passed the
gate. `gate-key` must score full marks and `gate-none` low. A canary session tries every way around the call count
on every row (a shell builtin, an absolute path, two commands on one line, a loop, a pipe, `sqlite3` on the store, a
launcher). The pilot transcript must show each row's skill reached the agent. An independent reviewer gets the code,
the environment diff per row and the pilot transcripts, and writes `PILOT-REVIEW.md` with `GO` per row.

**Stage B.** Full 1x stores for every row in it (a graph row's full build needs the owner's yes,
[decision NEED B1](#before-stage-b)). All G1 questions, 3 runs per row. Blind judging on one sheet per question with every
row's answer. Every judge disagreement goes to a third reader. Before publishing, about 40 answers labelled blind by
a person ([checklist 5.7](../../../docs/dev/BENCHMARK-CHECKLISTS.md#5-judges)).

## Graphiti on the Codex subscription: designed around round 2

**What happened in round 2.** Graphiti 0.32.1 was built through the owner's local CLIProxyAPI with the Codex login.
The 20-unit pilot finished: 203 LLM calls, 0 failed, 372K input and 28.5K output tokens, 276 seconds. The first 10
units took 53 calls and the next 10 took 150, because each new episode is checked against a growing graph. The full
1x build (773 units) then failed: in its first attempt 690 of 1,937 calls failed. The proxy log shows HTTP 503
`auth_unavailable: no auth available (providers=codex, …; last upstream error: server_is_overloaded …)`. So the
overload came from the Codex side, and the proxy then refused every call for a while: fast retries fail in bulk.
Later attempts at 3 calls at a time, in night windows, also stopped on failed chunks. The published page says the
store had not finished building ([rivals.md](../memory-r2/rivals.md#not-measured)). Round 3 built only a 15-unit
store: 158 calls, 262K input and 21K output tokens, 901 seconds at 3 at a time, 0 failed (build log, 2026-12-05).

**What this design does about it.**

- **Learn the proxy's cooldown first.** Read CLIProxyAPI's config and log for how long it marks the Codex login
  unavailable after an upstream overload. Every backoff is longer than that.
- **Rate.** The pilot runs units 1 to 10 at 1 call at a time and units 11 to 20 at 2 (Graphiti's `SEMAPHORE_LIMIT`
  and `max_coroutines`). The build keeps the setting with fewer failed calls per hour.
- **Batching.** `add_episode_bulk`, 10 units per chunk, as in round 2, so the measurements compare. A chunk is the
  unit of resume: a failed chunk removes its episodes and runs again (round 3's resume fix).
- **Retries.** One probe call before each chunk. A failed chunk waits 30, 60, then 120 minutes. After the third wait
  the build stops for the night and writes a stop file.
- **Window.** Builds run at night, 00:00 to 07:00, because the owner uses the subscription by day (round 2's timers).
  Owner to confirm ([decision NEED A2](#before-stage-0-and-stage-a)).
- **Logging.** Every hour: units done, calls, 503 and 429 replies, input and output tokens. The pilot report shows the
  503 rate per hour.
- **A hard stop.** The slice gets at most 4 nights. If it does not finish, the row is reported as "did not finish on
  the Codex subscription in 4 nights", with the calls and tokens spent. That is itself an answer to "why not a graph".
- **Hindsight** uses its native `openai-codex` provider, not the proxy. Its round 2 1x build finished that way.

## Cost and time per stage

Subscription stages are in calls, tokens and hours. No stage spends money unless the owner allows the API fallback.
Rates below come from measured runs; each is marked.

**Rates used.**

- Graphiti: 15 calls per unit, the higher rate (round 2 units 11 to 20: 150 calls for 10 units). The lower rate is 10
  (round 2's pilot 203/20, round 3's 158/15). About 1,800 input and 140 output tokens per call (372K/203 and 28.5K/203;
  262K/158 and 21K/158). So about 27,000 input and 2,100 output tokens per unit. Time 14 seconds per unit (round 2,
  276/20) to 60 (round 3, 901/15).
- Hindsight: 4.3 calls and 12,300 input tokens per unit (round 3's 15-unit build: 64 requests, 185K input with 75K
  cached, 20K output). Its build time was not recorded, so the pilot measures it.
- For scale: OpenViking used 2.95M Codex tokens for 773 units in round 2, about 3,800 per unit. Graphiti uses about
  7 times as much per unit.
- Stage B agent: Hermes with gpt-5.6-terra on Codex. About 10 model calls per session for wcat (round 3: a median of
  7 memory calls) and up to 25 for rows that search more (round 3: qmd 11, OpenViking 11, p90 up to 26). 40 to 140
  seconds per session (round 2: wcat 40, Hindsight 136). Median input 47K to 106K tokens per session (round 3: wcat,
  qmd).

| Stage | Model use | Arithmetic | Calls | Time |
|---|---|---|---|---|
| 0: prepare | none, except G1 | | | agent work, about a day |
| 0: write G1 | Claude and Codex subscriptions | 91 facts × 5 calls (writer, typos, leak check, 2 key audits) | about 455, about half on each | 2 to 4 h |
| A pilot: Graphiti 20 units | Codex, proxy | 20 × 10 to 15 | 200 to 300; about 0.5M input tokens | 5 to 20 min |
| A pilot: Hindsight 20 units | Codex, native | 20 × 4.3 | about 90 | measured here |
| A pilot: Cognee, wcat | none | | 0 | minutes |
| A: Graphiti slice | Codex, proxy | 600 × 15 = 9,000 (10 per unit: 6,000); input 600 × 27K = 16M, output 1.3M | 6,000 to 9,000, plus retries | 600 × 14 to 60 s = 2.3 to 10 h; 1 to 2 nights, at most 4 |
| A: Hindsight slice | Codex, native | 600 × 4.3; input 600 × 12.3K = 7.4M | about 2,600 | from the pilot |
| A: Cognee, wcat, links, grep | none | slice and full 1x | 0 | wcat about 5 min for the slice and 25 min for full 1x (round 2: 232 s for 1,500 records); Cognee from the pilot |
| A: queries | none | about 46 G1 questions per row; about 180 LifeBench questions for free rows | 0 | seconds per row; Hindsight recall 5 to 60 s, so 46 × 2 arms = 8 min to 1.5 h |
| A2 (optional): LifeBench | Codex | Hindsight 365 × 4.3; Graphiti 365 × 15, more if a day holds more entities | about 1,600 and 5,500 or more | Graphiti 365 × 14 to 60 s = 1.4 to 6 h |
| B: full 1x graph builds (only rows that pass A, only with a yes) | Codex | Graphiti 2,971 × 10 to 15; input 2,971 × 27K = 80M. Hindsight 2,971 × 4.3; input 37M | Graphiti 30,000 to 45,000; Hindsight about 12,800 | Graphiti 2,971 × 14 to 60 s = 12 to 50 h, 2 to 7 nights |
| B pilot | Codex (agent) | (2 + 5 + 15) questions × 1 run × 4 rows, plus 4 control sessions | about 900 to 2,300 | 1 to 4 h |
| B: agent | Codex | 46 questions × 3 runs = 138 sessions per row; × 10 to 25 calls; 4 rows | 5,500 to 13,800; 26M to 59M input tokens | 138 × 40 to 140 s = 1.5 to 5.4 h per row; 6 to 22 h for 4 rows, 2 to 7 h at 3 at a time |
| B: judges | Claude and Codex | 138 answers × 4 rows × 2 judges; about 20% to a third reader | about 1,100, plus about 110 third reads on Claude | 2 to 4 h |

"4 rows" is the likely Stage B: `wcat`, `grep` and two rows that pass the gate. With every row in (8), double the
Stage B lines.

**API fallback, if the owner allows it.** The owner chose the Codex subscription for Graphiti. If the subscription
cannot finish, the same build on OpenAI's API with Graphiti's default model would cost, at the rates the
[knowledge-graph page](../knowledge-graph-memory/README.md) took from OpenAI's pricing ($0.10 input, $0.50 output per
million tokens; recheck before use): slice 16M × $0.10 + 1.3M × $0.50 ≈ $2.25; full 1x 80M × $0.10 + 6.2M × $0.50 ≈
$11. A stage over $10 needs the owner's yes.

## Same environment for every row

Taken from [BENCHMARK-CHECKLISTS](../../../docs/dev/BENCHMARK-CHECKLISTS.md); each line is checked at the stage named.

- One time zone (`Europe/London`) and one "now" (Monday 30 November 2026, 09:30) for every row (data build 4).
- Each row sees only its own store, read-only, with a fresh home per session; only `grep` gets the raw export (runbook 1).
- Units fed oldest first with their dates (runbook 1). A probe record carries the data's date, not the build date
  (store build 5).
- The effective config read back from the running system after each build: versions, embedder, extraction settings,
  record count (store build 5).
- G0 configuration, preflight, closed network, quota and reset time checked before every stage (before every stage
  1 to 9).
- The shared prompt carries no search procedure. Each row's own skill or instructions are the only difference, and
  their hashes are recorded (runbook 3.3).
- Each row's exact configuration goes to its maintainers before results are published, with the question "is this
  your best setup?" (store build 3).

## Risks

- **Graphiti does not finish.** Round 2's build failed on overload. This design measures the rate first, backs off
  longer than the proxy's cooldown and has a hard stop. Not finishing is reported as a result, with its cost.
- **The slice is easier than the archive.** Fewer distractors help every row. The free rows run on both sizes, so the
  slice effect is measured for them. It is not measured for the graph rows unless they get a full build.
- **Few questions.** About 40 answerable, of which about 16 are multi-source. A real gain of 2 or 3 questions cannot
  be told from noise. LifeBench's larger set is the check. The page will name the size of every number.
- **The same generator.** G1 comes from the same world and writer as round 3. It guards against tuning to questions,
  not against tuning to how this generator writes. The corpus is public; the questions are not.
- **Thin links.** The measured link table is almost all events to people. `wcat-links-0` likely shows nothing, and
  `wcat-links-1` helps only where the evidence shares a thread or a meeting. That is a finding, not a flaw.
- **Person edges flood.** One person is in 4,004 records. The hub cap of 50 is a guess fixed before data, and
  `wcat-links-2` is a separate row so it cannot hide in `wcat-links-1`.
- **Unit scoring favours big units.** A whole mail thread is one unit. Every row is mapped the same way. wcat is also
  scored by record on the side.
- **Embedders differ across tools.** Rows across tools differ in more than the graph. Only the ablations isolate it.
- **Cognee's GLiNER is a demo by its own docs.** A weak result is a result for the keyless demo, not for Cognee.
- **Shared subscription.** Builds and sessions use the owner's own Codex and Claude limits. Night windows, a quota
  check before each stage, and the owner's choice per stage.
- **Disk.** `/home` had 16 GB free on 2026-12-09. Graph stores and Postgres grow. The build stops under 3 GB free, as
  in round 2.
- **wcat moves.** wcat is pinned at Stage 0 and nobody fixes it on G1. A wcat fix during the round is a new row and an
  amendment.
- **Slow recall.** Hindsight's recall took 35 to 116 seconds on this CPU in round 2, and agents cut their own calls.
  The prompt does not mention timeouts; cut calls are counted and named.

## What this does not measure

- Real data. Only the synthetic round 3 archive and public LifeBench.
- Russian, and round 2's corpus.
- 10x.
- Cognee with its LLM extraction, Graphiti with an API model, Graphiti with Neo4j, Mem0's graph mode, Zep Cloud.
- More than one hop of link expansion, and graph search at query time with a model (Cognee's completions, Hindsight's
  `reflect`).
- Another agent or model than Hermes with gpt-5.6-terra.
- Time on a quiet machine.
- MCP for every row. Only Graphiti may run through its MCP server, if the owner picks it.

## Open decisions for the owner

### Before Stage 0 and Stage A

- **NEED A1 (before Stage 0). Which subscriptions may write G1?** About 455 calls, half Claude and half Codex, as round 3 split writer and
  checks across families. Recommended: yes, as in round 3.
- **NEED A2. Graphiti's slice build on Codex.** About 6,000 to 9,000 calls and 16M input tokens, 1 to 2 nights, at most 4.
  Night window 00:00 to 07:00? API fallback (about $2.25) if it does not finish? Recommended: night window, at most 4
  nights, no fallback in Stage A.
- **NEED A3. Hindsight's slice build on Codex.** About 2,600 calls. Recommended: yes, after the pilot.
- **NEED A4. Person edges.** `wcat-links-2` with a cap of 50 records per person, or no person edges. Recommended: keep it
  as a separate row.
- **NEED A5. LifeBench with the subscription rows (Stage A2).** About 1,600 Hindsight and 5,500 or more Graphiti calls.
  Recommended: only if Stage A on G1 shows a graph row ahead.
- **NEED A6. Round 2's Russian questions.** Drop them, or a dev-only side check that needs new graph builds on 773 units.
  Recommended: drop.

### Before Stage B

- **NEED B1. Where Stage B runs.** First option: full 1x, which needs full builds for the graph rows that passed
  Stage A: Graphiti 30,000 to 45,000 calls and about 80M input tokens over 2 to 7 nights, or about $11 on the API;
  Hindsight about 12,800 calls. Second option: the slice, with no new build, under the 30-call guard, named as
  evidence-rich and small enough to fit in the agent's context.
- **NEED B2. Agent and judges.** Agent on Codex: 5,500 to 13,800 calls for 4 rows. Judges: about 550 Claude (Haiku, as
  round 3) and 550 Codex calls, plus about 110 third reads on Claude.
- **NEED B3. Runs.** 3 runs per question (recommended, because a rerun flips 15 to 20% of verdicts) or 1 run, a third of
  the calls.
- **NEED B4. Graphiti's agent path.** Its MCP server as shipped, or round 2's thin read-only CLI over the same calls.
- **NEED B5. The link expansion prototype.** A cli-core branch, built locally and not released, for `wcat-links-*` in
  Stage B.
- **NEED B6. The blind human sample.** About 40 answers for the owner to label before the result is published.

## Sources

- Round configs and harness: [wcatbench](https://github.com/WireCatLabs/wcatbench) (`configs/rounds/memory-r3.yml`,
  `src/wcatbench/pipeline/memory_r2_graphiti.py`, `scripts/memory-r2/graphiti_store.py`).
- Round 2: [README](../memory-r2/README.md), [rivals.md](../memory-r2/rivals.md). Round 3: [README](../memory-r3/README.md).
  LifeBench: [README](../lifebench/README.md). Earlier graph plan: [knowledge-graph-memory](../knowledge-graph-memory/README.md).
- Rules: [BENCHMARK-RUNBOOK](../../../docs/dev/BENCHMARK-RUNBOOK.md), [AGENT-TESTS](../../../docs/dev/AGENT-TESTS.md),
  [BENCHMARK-CHECKLISTS](../../../docs/dev/BENCHMARK-CHECKLISTS.md).
- Products, read 2026-12-09: [Hindsight configuration](https://github.com/hindsightai/hindsight/blob/main/skills/hindsight-docs/references/developer/configuration.md),
  [Cognee README](https://github.com/topoteretes/cognee/blob/main/README.md),
  [Cognee memory internals](https://github.com/topoteretes/cognee/blob/main/docs/memory-internals.md),
  [Graphiti](https://github.com/getzep/graphiti).
- The link counts, the round 2 and round 3 build logs and the storyline scan were read from the local run folders
  (`~/.cache/wcat-bench2/`) on 2026-12-09. They are not in git.
