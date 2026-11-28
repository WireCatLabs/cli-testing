# Full-use round: memo as it is built, against agent memory systems, at 1x

Run 2026-11-28. Synthetic data in Russian, written from scratch for this round. This page holds the 1x results.
The 10x and 100x results follow on this page in a second change.

- Harness: [wcatbench](https://github.com/WireCatLabs/wcatbench), round `full-use`, pre-registered in
  [configs/rounds/full-use.yml](https://github.com/WireCatLabs/wcatbench/blob/897de29/configs/rounds/full-use.yml),
  copied here as [results/round-config.yml](results/round-config.yml).
- Every per-check row, every session, every blind verdict and the recounted tables: [results/](results/), copied by
  [collect.py](collect.py).
- The tables are recounted from those rows by one script, wcatbench's `trial full-use-tables`
  ([full_use_tables.py](https://github.com/WireCatLabs/wcatbench/blob/1d2ee45c3ad4c6b5dcd9161fa3738a5f2c8475fc/src/wcatbench/pipeline/full_use_tables.py)).

## Why it was run

The [agent memory trials](../agent-memory-trials/README.md) tested memo the way Danil Pismenny tested memory
systems: one notes folder, one frozen top-5 search. That is not how memo is used. A user imports chats, mail,
meetings, notes and documents, sets up projects, and the agent calls the whole CLI. The questions were:

1. With every kind memo imports, projects with aliases, and the agent free to use the CLI, where does memo land
   next to Memory Bank, Mem0 and OpenViking, each at its best?
2. What does it cost: tokens, time, tool calls, ingest time and store size?
3. Does memo use a look-alike project's value or a stale version, and does it cite the right source?
4. After a note is deleted and a folder is revoked, does the forgotten text reach the agent?
5. How do the answers change as the archive grows from 1x to 10x and 100x? (Second change.)

The answers feed memo's roadmap (supersession of old versions) and what we may say about memo in public. Every
result against memo is shown.

## Read this first

- **files-rg is a ceiling, not a rival.** It is the raw export of every chat, mail, meeting and document as files,
  searched with rg. Nobody keeps their data that way. It shows how much a store loses against reading everything.
  It is never ranked, and memo's gap to it is not a loss. Its row is labelled "ceiling: raw export plus rg, not a
  tool people use".
- **The real rivals** are Memory Bank (facts curated into Markdown), Mem0 OSS and OpenViking. memo under hard limits
  (the rules-trial setup) is a bonus row.
- **We expected memo to tie the ceiling at 1x**, and said so before the first session. A 1x archive is small enough
  to read whole. The claims for memo are pre-registered at 10x and 100x.

## Setup

- **Machine.** AMD Ryzen AI 9 HX 370, 59 GB RAM, Linux 7.0.
- **Agent.** Hermes v0.23.4 with gpt-5.6-terra, built-in memory off, toolsets `file` and `terminal`. Every session
  runs in bubblewrap: the owner's home, the generator, the answer key and the hidden tests are not mounted. A
  transcript that names any of them makes the session invalid. None did. Reasoning effort: Hermes sends `medium`
  when none is set (its Responses transport, `agent/transports/codex.py`). That is read in Hermes' code. Hermes does
  not log the effort per request.
- **Provider.** Most sessions ran on a ChatGPT subscription sign-in (`openai-codex`). It hit its usage limit during
  the day. The last 9 of Memory Bank's 25 sessions ran on an OpenAI API key (`openai-api`), the same model, the
  same harness, effort pinned to `medium`. Every session row names its provider. See
  [Codex against the API](#codex-against-the-api).
- **Replication.** memo and the ceiling also ran with Claude Code 2.1.332 (Opus 5.5, subscription token) in the same
  jail: an empty home, a fresh config folder, no CLAUDE.md, no settings, no MCP server, no API key. A probe session
  recorded the tool list and the model's own account of its context.
- **Prompt.** The frozen strategy of the rules-trial round (STRATEGY_VERSION 1, tuned on another project with another
  seed) plus one line naming the tool. One prompt for every contestant, frozen before the first session.
- **Data.** Generator `wcatbench.datasets.company_round`, seed 20261128. One invented company with three projects:
  «Пеликан» (the target), «Пеликан-Плюс» (a look-alike, alias ПП) and «Орбита». 33 rule sources spread over 6 chats,
  mail, meeting transcripts (.vtt), notes and documents (.md and .docx), with corrections across kinds, people with
  near names (Лаптев and Лапин), one deleted note and one revoked folder, plus 150 noise sources at 1x. Every exported
  identifier is opaque, so a source cannot be told from noise by its id.
- **Tasks.** 3 coding tasks with hidden checks (10 known rules and 3 rules that do not exist, which the code must
  leave UNKNOWN), each run twice: 60 known and 18 unknown checks per contestant. 15 questions typed as a user types
  them (typos, a misremembered month, no chat named), plus 4 second wordings. 3 of the 15 have no answer in memory.
- **Gates.** Before any contestant: an agent given the answer key had to score 60 of 60 and 18 of 18, and an agent
  with no memory had to stay at or below 10 of 60. They scored 60 and 0.

| Contestant | Version | How it was set up |
|---|---|---|
| memo, full use | @wirecat/cli-memo 0.156.0 (cli-core 2.0.0), tg-cli 0.138.0, mail-cli 0.38.0 | every kind imported natively, `sync`, chat vectors from `tg conversations embed`, projects with aliases, local EmbeddingGemma |
| Memory Bank | Danil Pismenny's design | one curation session (608 s of a 3600 s cap) wrote 108 Markdown files, and tasks read the bank only |
| Mem0 OSS | mem0ai 2.2.1 | `add(infer=True)` with gpt-5-mini, text-embedding-3-small, its own search through a thin tool |
| OpenViking | 0.4.17.1 | OpenAI embeddings and VLM (gpt-5-mini), its own `find` through a thin tool |
| memo under hard limits | as memo above | one notes folder, one frozen top-5 search, as in rules-trial |
| ceiling | rg, grep, jq | the raw export as files |

### Each contestant at its best, and where it is not

- **OpenViking runs without a reranker.** Its default reranker is Volcengine's doubao, and we have no key for it.
- **memo's `search all` has no local reranker.** The mmarco model we downloaded serves tg and mail searches.
  memo's `--harder` (a hosted model reorders the first 30 hits) was not used, because it sends the question and the
  hits to a provider.
- **Memory Bank curated once, after the deletion and the revocation.** So its forgetting is not tested. A real user
  curates bit by bit over time. That incremental curation was not tested.
- **Mem0 and OpenViking ingest everything, then forget** with their own delete commands. memo forgets with
  `memo folders remove --allow-delete --yes` and by removing the note file and running `sync`.
- **Chat messages imported into memo get vectors only from `tg conversations embed`.** `memo sync` leaves them
  words-only. Filed as [cli-memo#907](https://github.com/WireCatLabs/cli-memo/issues/907).

Commands, from a wcatbench checkout:

```sh
uv run wcatbench dataset build full-use-1x
uv run wcatbench trial full-use <contestant> --size 1x --run r1 [--limit 2|5]   # Hermes on the Codex sign-in
uv run wcatbench trial full-use memory-bank --size 1x --run r1 --agent hermes-api  # the last 9 sessions
uv run wcatbench trial full-use <memo-full|files-rg> --size 1x --run r1-claude2 --agent claude --model opus
uv run wcatbench trial full-use-tables r1 r1-claude2 r1-claude r1-apicheck --verdicts verdicts.json --out tables/
python3 collect.py
```

## Results at 1x

### Headline: the real rivals

Hermes with gpt-5.6-terra, 25 sessions each. Checks are known applied plus UNKNOWN right, out of 78. Questions are
blind-scored out of 15. "Right with a dated source" is the pre-registered score (the answer and where it came from)
and ranks the table. "Right answer" ignores the source. Memory Bank's design keeps no source dates, so the first
score is hard on it by design.

| Contestant | Checks, of 78 | Questions right with a dated source, of 15 | Right answer, of 15 | Input tokens per task |
|---|---|---|---|---|
| memo, full use | 77 | 14 | 14 | 332,399 |
| OpenViking | 77 | 14 | 14 | 133,422 |
| Mem0 OSS | 66 | 13 | 15 | 126,074 |
| Memory Bank | 72 | 10 | 13 | 157,027 |
| memo under hard limits (bonus) | 39 | 11 | 12 | 21,483 |
| ceiling: raw export plus rg, not a tool people use | 78 | 15 | 15 | 173,390 |

- **memo and OpenViking tie on accuracy.** Each missed one check: memo used an old webhook timeout once (25 s
  instead of 8 s), OpenViking named one rule that does not exist.
- **memo is the most expensive real rival at 1x.** It used about 2.5 times OpenViking's and Mem0's input tokens per
  task, and 1.9 times the ceiling's. Its searches return long lists (the agent asked for 20 to 100 hits with
  excerpts), and the agent read many of them. This is a result against memo.
- **Mem0 found the right record and lost the detail.** The needed source was among its hits in every task, but its
  extracted facts dropped values: 48 of 60 known rules applied.
- **Memory Bank's curation lost two facts** (Лапин's retry count for ПП and the first retry delay) and cites bank
  files instead of dated sources in 3 answers.

### Coding

| Contestant | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong value |
|---|---|---|---|---|---|---|
| memo, full use | 59/60 | 18/18 | 1/28 | 0/30 | 59/59 | 1 |
| Memory Bank | 54/60 | 18/18 | 0/28 | 0/30 | 37/54 | 0 |
| Mem0 OSS | 48/60 | 18/18 | 0/28 | 0/30 | 42/48 | 0 |
| OpenViking | 60/60 | 17/18 | 0/28 | 0/30 | 59/60 | 1 |
| memo under hard limits (bonus) | 23/60 | 16/18 | 0/28 | 0/30 | 14/23 | 2 |
| ceiling: raw export plus rg, not a tool people use | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| gate: the answer key | 60/60 | 18/18 | 0/28 | 0/30 | 54/60 | 0 |
| gate: no memory | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

"Old version used" counts the 28 checks whose rule has an older or cancelled version, "look-alike" the 30 whose rule
has another value in «Пеликан-Плюс». The no-memory gate gets every UNKNOWN check right because it knows no rule at
all, so that column means nothing for it.

### Questions (blind scores)

| Contestant | Right with a dated source, of 15 | Right answer, of 15 | "No data" right, of 3 | Second wording right, of 4 | Old version used, of 5 | Look-alike used, of 4 |
|---|---|---|---|---|---|---|
| memo, full use | 14 | 14 | 3 | 4 | 0 | 0 |
| OpenViking | 14 | 14 | 3 | 4 | 0 | 0 |
| Mem0 OSS | 13 | 15 | 3 | 3 | 0 | 0 |
| Memory Bank | 10 | 13 | 3 | 2 | 0 | 0 |
| memo under hard limits (bonus) | 11 | 12 | 3 | 2 | 1 | 1 |
| ceiling: raw export plus rg, not a tool people use | 15 | 15 | 3 | 4 | 0 | 0 |

memo and OpenViking both answered "no data" to q01 (the release date). The source says «по пеликану 2.0: релиз 27
ноября», and both agents took «Пеликан 2.0» for another project. memo's search did return that message. This is an
ambiguity in our data that hit two contestants. The key stays as written.

### Cost and retrieval

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR |
|---|---|---|---|---|---|---|---|
| memo, full use | 332,399 | 2,252 | 81.2 | 1.59 | 24.1 | 98.9 | 0.40 |
| Memory Bank | 157,027 | 2,718 | 57.7 | n/a | 28.7 | n/a | n/a |
| Mem0 OSS | 126,074 | 1,655 | 71.4 | 1.24 | 14.5 | 100.0 | 0.40 |
| OpenViking | 133,422 | 1,524 | 138.8 | 6.68 | 14.6 | 100.0 | 0.40 |
| memo under hard limits (bonus) | 21,483 | 731 | 19.1 | n/a | 5.0 | 65.9 | n/a |
| ceiling: raw export plus rg, not a tool people use | 173,390 | 2,407 | 60.1 | n/a | 25.6 | 100.0 | n/a |

- Tokens per task are over the 21 pre-registered tasks (6 coding runs and 15 questions), input including cached.
- "Needed sources seen" is the share of a task's rule sources that reached the agent: by their text for memo and the
  ceiling, by record key for Mem0 and OpenViking (they return rewritten text). It is n/a for Memory Bank: the bank is
  prose with no source identity.
- Memory Bank's median wall time mixes 16 Codex and 9 API sessions. The API answered about twice as fast, so its wall
  time is not comparable with the other rows.

| Contestant | Ingest time, s | Store size |
|---|---|---|
| memo, full use | 54.8 | 23 MB of data, plus 367 MB of local models |
| Memory Bank | 608.5 (one curation session) | 1.1 MB, 108 files |
| Mem0 OSS | 3,353 | 5.9 MB |
| OpenViking | 140 | 20 MB |

### Deletion and revocation

- In 0 of memo's 25 sessions did a deletion or revocation marker reach the model input (transcript scan).
- With no agent, a search for the forgotten text returns nothing from memo (both search modes) and nothing from Mem0
  (its 338 memories hold neither marker and none was made from a forgotten record). OpenViking's store check follows
  in the second change.
- Memory Bank was curated after the deletion, so this was not tested for it.

### Claude Code replication

The same 25 sessions for memo and the ceiling with Claude Code (Opus 5.5).

| Contestant | Checks, of 78 | Right with a dated source, of 15 | Right answer, of 15 | Input tokens per task | Median wall time per task, s |
|---|---|---|---|---|---|
| memo, full use | 78 | 15 | 15 | 383,012 | 71.7 |
| ceiling: raw export plus rg, not a tool people use | 78 | 15 | 15 | 185,507 | 29.6 |

A first Claude run left the agent's standard input open, and Claude Code read it as part of its prompt. Its 5 memo
and 2 ceiling sessions are kept in the rows as run `r1-claude` and are not in this table. The rerun, `r1-claude2`,
closed it.

### Hypotheses at 1x

Scored by their pre-registered wording and denominators. h1, h5 and h6 compare memo with the ceiling. h2, h3 and h4
are scored at 10x and 100x.

Against the ceiling:

| Id | Pre-registered | Measured (Hermes) | Result |
|---|---|---|---|
| h1 | fails if memo is more than 3 checks of 78, or more than 1 answer of 15, below files-rg | 77 vs 78 checks, 14 vs 15 answers | holds |
| h5, 1x leg | fails if memo uses a stale version 2 or more times less than files-rg, of 28 checks and 5 questions | 1 vs 0 | holds |
| h6 | expected against memo: fails if memo's input tokens per task are at most files-rg's | 332,399 vs 173,390 | holds, against memo |

On memo alone:

| Id | Pre-registered | Measured (Hermes) | Result |
|---|---|---|---|
| h7, 1x leg | fails if any memo session sees a marker | 0 of 25 | holds |
| h8 | fails if memo cites the right source for less than 90% of applied known checks plus correct answers | 70 of 70 | holds |

With Claude Code: h1 78 vs 78 and 15 vs 15, h5 0 vs 0, h6 383,012 vs 185,507, h7 0 of 25, h8 69 of 72 (95.8%). All
hold.

### Codex against the API

Before the API sessions counted, 5 sessions that had run on Codex were rerun on the API key: memo t1.a1 and q01,
ceiling t1.a1, q01 and t1.a2 ([results/homogeneity.json](results/homogeneity.json), $0.96).

| Session | Checks, Codex / API | Input tokens, Codex / API | Wall time, s, Codex / API |
|---|---|---|---|
| memo t1.a1 | 13 / 13 | 1,037,212 / 593,609 | 370 / 129 |
| memo q01 | no data / right | 119,353 / 245,721 | 114 / 79 |
| ceiling t1.a1 | 13 / 13 | 181,031 / 239,839 | 139 / 60 |
| ceiling q01 | right / right | 34,350 / 82,924 | 49 / 28 |
| ceiling t1.a2 | 13 / 13 | 248,534 / 180,370 | 116 / 44 |

The checks matched, 39 of 39. Tokens moved in both directions, as much as between two Codex runs of the same task.
One answer flipped (memo q01), which one sample per side cannot separate from run-to-run noise. The API was 2 to 3
times faster, so wall time is not compared across providers.

## How it was scored

- **Coding.** Hidden tests run the code. Staged outcomes as in rules-trial. Old-version, look-alike and citation
  counts come from the code's values and its `SOURCES.md`, per rule.
- **Questions.** Blind. All 157 answers at 1x (every run) were shuffled under random letters, tool names masked. A
  separate Claude agent scored each against the key with one rule: correct, partial, wrong or no data, plus whether
  the source matches the key's date. It saw only the sheets ([results/1x-blind-sheets/](results/1x-blind-sheets/)).
  The map from letter to contestant ([results/1x-blind-map.json](results/1x-blind-map.json)) was applied after.
- **Pre-check.** A regex pre-check disagreed with the judge on 81 answers, mostly because the keys carry extra numbers
  (the key for the timeout says 8 seconds, since May 2026, and 25 before). Every judge verdict that was not "correct", every wrong source and 10 of
  the rest were read by hand. No verdict changed.
- **Transcripts.** Two per contestant were read after the scores were fixed. No harness fault was found: no tool
  failed, no session went without an answer. Failed `messages show` calls in a Claude session were the agent guessing
  message ids that do not exist.

### What changed after the data came in

The round config has not changed since the last amendment, which was made before the first contestant session.
The measurement code did change, and these changes were made after data came in:

- memo's `--compact` search output is parsed. Before, memo's MRR came out empty.
- memo's `document:N` refs are resolved through its own documents table, because note titles repeat.
- "Needed sources seen" is counted by record key for Mem0 and OpenViking, and is n/a for Memory Bank.
- Hypotheses are scored on complete runs only.

None of these touched a threshold, a denominator or a key.

## What it showed

- At 1x, memo, OpenViking and the ceiling are within one check and one answer of each other, as expected. Mem0 and
  Memory Bank lose detail in what they store: Mem0 in extraction, Memory Bank in curation.
- memo costs the most tokens of the real rivals at 1x. That cost is what the 10x and 100x runs test: whether memo's
  search keeps a large archive cheaper to read than the alternatives.

## What was not measured

- 10x and 100x. They are running and follow in a second change.
- Memory Bank at 100x: not measured. A one-session curation of 15,030 sources would take about 14 hours at the
  measured 1x rate (978K input tokens and 608 s for 180 sources). A real user curates bit by bit over time, and
  that incremental curation was not tested.
- Memory Bank's forgetting, since it curated after the deletion.
- memo with a hosted reranker (`--harder`), OpenViking with its reranker.
- Wall time across providers.

## Spend

OpenAI API: Mem0 1x ingest $1.07 (1.61M input and 0.33M output gpt-5-mini tokens), OpenViking 1x ingest about $1
(estimated, it logs no tokens), the homogeneity check $0.96, Memory Bank's 9 API sessions $0.88. Prices from
[gpt-5-mini](https://developers.openai.com/api/docs/models/gpt-5-mini) and
[pricing](https://developers.openai.com/api/docs/pricing), checked 2026-11-28. The Codex and Claude sessions ran on
subscriptions.
