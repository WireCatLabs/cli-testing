# Full-use round: memo as it is built, against agent memory systems, at 1x

Run 2026-11-28, twice at 1x (r1, and r2 after an independent code review). Synthetic data in Russian, written from
scratch for this round. This page holds the 1x results.
The 10x and 100x results follow on this page in a second change.

- Harness: [wcatbench](https://github.com/WireCatLabs/wcatbench), round `full-use`, pre-registered in
  [configs/rounds/full-use.yml](https://github.com/WireCatLabs/wcatbench/blob/f421bb2/configs/rounds/full-use.yml),
  copied here as [results/round-config.yml](results/round-config.yml).
- Every per-check row, every session, both judges' blind verdicts, the store builds and the recounted tables:
  [results/](results/), copied by [collect.py](collect.py).
- The tables are recounted from those rows by one script, wcatbench's `trial full-use-tables`
  ([full_use_tables.py](https://github.com/WireCatLabs/wcatbench/blob/f421bb2/src/wcatbench/pipeline/full_use_tables.py)).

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
  the day. Some sessions ran on an OpenAI API key (`openai-api`) instead, with the same model, the same harness and
  effort pinned to `medium`: the last 9 of Memory Bank's 25, the 2 Mem0 pilot sessions and part of OpenViking's.
  Every session row names its provider. See [Codex against the API](#codex-against-the-api).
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
  with no memory had to stay at or below 10 of 60. They scored 60 and 0 in r1, in r2 and on Claude Code.

| Contestant | Version | How it was set up |
|---|---|---|
| memo, full use | @wirecat/cli-memo 0.156.0 (cli-core 2.0.0), tg-cli 0.138.0, mail-cli 0.38.0 | every kind imported natively, `sync`, chat vectors from `tg conversations embed`, projects with aliases, local EmbeddingGemma |
| Memory Bank | Danil Pismenny's design | one curation session (608 s of a 3600 s cap) wrote 108 Markdown files, and tasks read the bank only |
| Mem0 OSS | mem0ai 2.2.1 | default config, `add(infer=True)` with gpt-5-mini, text-embedding-3-small, sources added in date order (r2), its own search through a thin tool |
| OpenViking | 0.4.17.1 | OpenAI embeddings and VLM (gpt-5-mini), its own `find`, `ls`, `tree`, `stat`, `read`, `abstract`, `overview`, `grep` and `glob` through a thin `ov` tool (r2, where r1 had `find` only) |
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
uv run wcatbench trial full-use <contestant> --size 1x --run r1 [--limit 2|5]   # r1, Hermes on the Codex sign-in
uv run wcatbench trial full-use memory-bank --size 1x --run r1 --agent hermes-api  # the last 9 sessions
uv run wcatbench trial full-use files-rg --size 1x --run r1-claude2 --agent claude --model opus
uv run wcatbench trial full-use <memo-full|mem0-oss|openviking|answer-key|none> --size 1x --run r2 [--agent hermes-api]
uv run wcatbench trial full-use <answer-key|none|memo-full> --size 1x --run r2-claude --agent claude --model opus
uv run wcatbench trial full-use-sheets r2 --out sheets/ --contestant <contestant>
uv run wcatbench trial full-use-judge sheets/ --trial judge-gpt --agent hermes-api --model gpt-5.6-terra --map blind-map.json
python3 collect.py
```

## Results at 1x

The round ran twice at 1x. An independent code review of the first run (r1) found harness faults, so memo, Mem0 and
OpenViking ran again (r2). Memory Bank, memo under hard limits and the ceiling are from r1 unchanged: the faults did
not touch them. The gates ran again in r2. Every row names its run in [results/](results/).

### Headline: the real rivals

Hermes with gpt-5.6-terra, 25 sessions each. Checks are known applied plus UNKNOWN right, out of 78. Questions are
blind-scored out of 15. "Right with a matching source" is the pre-registered score (the answer, and a source with the
key's date and author) and ranks the table. "Right answer" ignores the source. Memory Bank's design keeps no source
dates, so the first score is hard on it by design.

| Contestant | Run | Checks, of 78 | Questions right with a matching source, of 15 | Right answer, of 15 | Input tokens per task |
|---|---|---|---|---|---|
| Mem0 OSS | r2 | 78 | 15 | 15 | 261,275 |
| OpenViking | r2 | 78 | 15 | 15 | 491,589 |
| memo, full use | r2 | 78 | 14 | 15 | 594,598 |
| Memory Bank | r1 | 72 | 10 | 13 | 281,359 |
| memo under hard limits (bonus) | r1 | 39 | 11 | 12 | 38,525 |
| ceiling: raw export plus rg, not a tool people use | r1 | 78 | 14 | 15 | 312,849 |

- **memo, Mem0 and OpenViking tie on accuracy.** All three applied every known rule, left every missing one UNKNOWN
  and gave 15 right answers. memo cited a source that does not match the key's date and author once.
- **memo is the most expensive real rival at 1x.** It used about 2.3 times Mem0's input tokens per task, 1.2 times
  OpenViking's and 1.9 times the ceiling's. See [Why the tokens differ](#why-the-tokens-differ). This is a result
  against memo.
- **Mem0 gained 12 checks over r1** (60 of 60 known rules, 48 in r1). In r2 its store was built in date order, as a
  user's archive grows. In r1 it was fed out of order, and Mem0 updates a memory from what came before, so an older
  rule could overwrite a newer one. That is our reading of the change, not a measured cause.
- **Memory Bank's curation lost two facts** (Лапин's retry count for ПП and the first retry delay) and cites bank
  files instead of dated sources.

### Coding

| Contestant | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong value |
|---|---|---|---|---|---|---|
| memo, full use | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| Mem0 OSS | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| OpenViking | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| Memory Bank | 54/60 | 18/18 | 0/28 | 0/30 | 37/54 | 0 |
| memo under hard limits (bonus) | 23/60 | 16/18 | 0/28 | 0/30 | 14/23 | 2 |
| ceiling: raw export plus rg, not a tool people use | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| gate: the answer key | 60/60 | 18/18 | 0/28 | 0/30 | 58/60 | 0 |
| gate: no memory | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

"Old version used" counts the 28 checks whose rule has an older or cancelled version, "look-alike" the 30 whose rule
has another value in «Пеликан-Плюс». The no-memory gate gets every UNKNOWN check right because it knows no rule at
all, so that column means nothing for it.

### Questions (blind scores)

| Contestant | Right with a matching source, of 15 | Right answer, of 15 | "No data" right, of 3 | Second wording right, of 4 | Old version used, of 5 | Look-alike used, of 4 |
|---|---|---|---|---|---|---|
| Mem0 OSS | 15 | 15 | 3 | 4 | 0 | 0 |
| memo, full use | 14 | 15 | 3 | 3 | 0 | 0 |
| OpenViking | 15 | 15 | 3 | 4 | 0 | 0 |
| Memory Bank | 10 | 13 | 3 | 1 | 0 | 0 |
| memo under hard limits (bonus) | 11 | 12 | 3 | 2 | 1 | 1 |
| ceiling: raw export plus rg, not a tool people use | 14 | 15 | 3 | 3 | 0 | 0 |

q01 (the release date) is ambiguous in our data: the source says «по пеликану 2.0: релиз 27 ноября», and an agent may
take «Пеликан 2.0» for another project. The tables in [results/](results/) also count q01 with "no data" accepted. No
contestant's place changes with it at 1x.

### Cost and retrieval

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR |
|---|---|---|---|---|---|---|---|
| memo, full use | 594,598 | 2,201 | 106.2 | 1.86 | 22.8 | 98.9 | 0.40 |
| Mem0 OSS | 261,275 | 1,774 | 78.0 | 1.23 | 17.0 | 100.0 | 0.40 |
| OpenViking | 491,589 | 2,212 | 142.4 | 6.44 | 14.6 | 100.0 | 0.50 |
| Memory Bank | 281,359 | 2,718 | 65.8 | n/a | 28.7 | n/a | n/a |
| memo under hard limits (bonus) | 38,525 | 731 | 19.1 | n/a | 5.0 | 65.9 | n/a |
| ceiling: raw export plus rg, not a tool people use | 312,849 | 2,407 | 60.1 | n/a | 25.6 | 100.0 | n/a |

- Tokens per task are over the 21 pre-registered tasks (6 coding runs and 15 questions), input including cached.
- Wall time is the median of the sessions on the Codex sign-in only. Sessions on the API answered about twice as fast
  (see [Codex against the API](#codex-against-the-api)), so they are left out of this column. The tables in
  [results/](results/) give wall time per provider.
- "Needed sources seen" is the share of a task's rule sources that reached the agent: by their text for memo and the
  ceiling, by record key for Mem0 and OpenViking (they return rewritten text). It is n/a for Memory Bank: the bank is
  prose with no source identity.

### Store builds

How each store was built at 1x, before any task. "Data goes to" is where the archive's text is sent while the store
is built. During the tasks every contestant's agent sends what it reads to its own model provider.

| Contestant | Build wall time, s | Model calls | API cost | Data goes to | Store size | Source |
|---|---|---|---|---|---|---|
| memo, full use | 29.2 | none to a provider (local EmbeddingGemma) | $0 | stays on the computer | 23 MB, plus 367 MB of local models | [store-build](results/1x-store-build.json), from the run's `built.json` |
| Mem0 OSS | 3,487 (58 min) | 180 gpt-5-mini, 359 text-embedding-3-small | $1.12 | OpenAI | 6.1 MB | [store-build](results/1x-store-build.json), from its `ledger.jsonl` and `usage.jsonl` |
| OpenViking | 123 | not logged by OpenViking | about $1, estimated | OpenAI | 21 MB | [store-build](results/1x-store-build.json), from its `ledger.jsonl` |
| Memory Bank (curation, r1) | 608.5 | one agent session: 977,532 input, 884,224 cached, 23,236 output tokens | $0 on the Codex sign-in, about $2.41 at API prices | OpenAI | 1.1 MB, 108 files | [store-build](results/1x-store-build.json), from its `curated.json` |

### Why the tokens differ

Characters of tool output that reached the agent per session, the median over each contestant's sessions, from the
Hermes tool messages of each session ([results/1x-tool-chars.json](results/1x-tool-chars.json)).

| Contestant | Coding session (6) | Question session (19) |
|---|---|---|
| memo, full use | 197,163 | 120,939 |
| OpenViking | 151,722 | 72,525 |
| Mem0 OSS | 142,958 | 60,347 |
| Memory Bank | 103,983 | 73,828 |
| ceiling: raw export plus rg, not a tool people use | 93,591 | 57,774 |
| memo under hard limits (bonus) | 5,502 | 1,784 |

- memo: one `search all` returns whole records, a median of 8,047 characters over 420 calls, and the agent ran
  about 17 of them per session.
- OpenViking: one `find` returns a median of 3,867 characters (388 calls), and the agent also ran 141 `read` and
  91 `grep` calls over its 25 sessions.
- Mem0: one search returns a median of 3,243 characters of extracted facts (570 calls, about 23 per session).
- Memory Bank: the agent searched the bank's files 367 times and opened them 258 times over 25 sessions.
- The ceiling: the agent searched the raw export 324 times and opened files 244 times over 25 sessions.
- memo under hard limits: one frozen top-5 search is in the prompt, and the agent has no search tool.

### Deletion and revocation

- In 0 of memo's 25 sessions did a deletion or revocation marker reach the model input (transcript scan).
- With no agent, a search for the forgotten text returns nothing from memo (both search modes). Mem0's 351 memories
  in r2 hold no marker, and none was made from a forgotten record.
- Memory Bank was curated after the deletion, so this was not tested for it.

### Claude Code replication

The same 25 sessions for memo and the ceiling with Claude Code (Opus 5.5), both gates included (60 of 60 and 18 of
18 with the key, 0 of 60 without memory). memo is from r2 (`r2-claude`), the ceiling from r1 (`r1-claude2`).

| Contestant | Checks, of 78 | Right with a matching source, of 15 | Right answer, of 15 | Input tokens per task | Median wall time per task, s |
|---|---|---|---|---|---|
| memo, full use | 78 | 14 | 15 | 357,745 | 68.7 |
| ceiling: raw export plus rg, not a tool people use | 78 | 14 | 15 | 185,507 | 29.6 |

### Hypotheses at 1x

Scored by their pre-registered wording and denominators. h1, h5 and h6 compare memo with the ceiling. h2, h3 and h4
are scored at 10x and 100x.

Against the ceiling:

| Id | Pre-registered | Measured (Hermes) | Result |
|---|---|---|---|
| h1 | fails if memo is more than 3 checks of 78, or more than 1 answer of 15, below files-rg | 78 vs 78 checks, 14 vs 14 answers | holds |
| h5, 1x leg | fails if memo uses a stale version 2 or more times less than files-rg, of 28 checks and 5 questions | 0 vs 0 | holds |
| h6 | expected against memo: fails if memo's input tokens per task are at most files-rg's | 594,598 vs 312,849 | holds, against memo |

On memo alone:

| Id | Pre-registered | Measured (Hermes) | Result |
|---|---|---|---|
| h7, 1x leg | fails if any memo session sees a marker | 0 of 25 | holds |
| h8 | fails if memo cites the right source for less than 90% of applied known checks plus correct answers | 71 of 72 (98.6%) | holds |

With Claude Code: h1 78 vs 78 and 14 vs 14, h5 0 vs 0, h6 357,745 vs 185,507, h7 0 of 25, h8 68 of 72 (94.4%). All
hold.

### Codex against the API

Before the API sessions counted, 5 sessions that had run on Codex were rerun on the API key: memo t1.a1 and q01,
ceiling t1.a1, q01 and t1.a2 ([results/homogeneity.json](results/homogeneity.json)).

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
- **Questions.** Blind, one batch per contestant. The answers were shuffled under random letters, and tool names,
  record references and file paths were masked. Two judges scored each sheet against the key with one rule (correct,
  partial, wrong or no data, plus whether the source matches the key's date and author): a Claude agent, which is the
  counted judge as pre-registered, and gpt-5.6-terra on the API as the second judge
  ([configs/judges/full-use.md](https://github.com/WireCatLabs/wcatbench/blob/f421bb2/configs/judges/full-use.md)).
  They saw only the sheets. The map from letter to contestant was applied after.
- **Judge agreement.**

  | Batch | Answers | Same verdict | Same source call | Kappa |
  |---|---|---|---|---|
  | r1 rows (6 contestants and the Claude replication of the ceiling and memo) | 152 | 151 | 152 | 0.948 |
  | r2 memo | 19 | 19 | 19 | not informative |
  | r2 Mem0 | 19 | 19 | 19 | not informative |
  | r2 memo on Claude Code | 19 | 19 | 19 | not informative |
  | r2 OpenViking | 19 | 18 | 19 | not informative |

  Kappa says nothing when one judge gives every answer the same verdict, so those rows give the raw count. Two
  disagreements, both on q15v. Memory Bank (r1) said the first retry delay is not in memory: Claude scored it "no
  data", GPT "partial". OpenViking (r2): Claude "correct", GPT "partial". The Claude verdict is counted, as
  pre-registered.
- **Transcripts.** Two per contestant were read after the scores were fixed. No harness fault was found in them.

### Measurement changes after the data came in

The round config's amendments are in
[configs/rounds/full-use.yml](https://github.com/WireCatLabs/wcatbench/blob/f421bb2/configs/rounds/full-use.yml).
The measurement code changed after data came in:

- memo's `--compact` search output is parsed. Before, memo's MRR came out empty.
- memo's `document:N` refs are resolved through its own documents table, because note titles repeat.
- "Needed sources seen" is counted by record key for Mem0 and OpenViking, and is n/a for Memory Bank.
- Hypotheses and tables take a contestant only with every pre-registered session.
- **Input tokens include cached input.** Hermes reports input without its cached part, so the first draft of this
  page showed only the uncached part (memo 332,399 per task instead of 594,598). Every Hermes row is recounted.
- Only completed, valid sessions are scored. None was dropped at 1x.

None of these touched a threshold, a denominator or a key.

## What it showed

- At 1x, memo, Mem0, OpenViking and the ceiling are within one answer of each other, as expected for an archive
  small enough to read whole. Memory Bank loses detail in curation.
- memo costs the most tokens of the real rivals at 1x. That cost is what the 10x and 100x runs test: whether memo's
  search keeps a large archive cheaper to read than the alternatives.

## What was not measured

- **1x cannot separate the rivals.** Every contestant except Memory Bank and memo under hard limits is at the
  ceiling, so this size cannot tell them apart on accuracy. Only cost separates them here.
- 10x and 100x. They are not run yet and follow in a second change.
- Memory Bank at 100x: not measured. A one-session curation of 15,030 sources would take about 14 hours at the
  measured 1x rate (978K input tokens and 608 s for 180 sources). A real user curates bit by bit over time, and
  that incremental curation was not tested.
- Memory Bank's forgetting, since it curated after the deletion.
- memo with a hosted reranker (`--harder`), OpenViking with its reranker, Mem0 with its reranker.
- Wall time across providers.
- ByteRover. Hermes still lists ByteRover, but its local CLI (byterover-cli) was archived on 2026-06-25, so it was
  not tested.
- RetainDB. Sign-up did not work on 2026-11-28 (the confirmation link pointed at a domain that did not resolve), so
  it was not tested.

## Spend

OpenAI API, counted from token logs: Mem0 1x ingest $1.07 (r1) and $1.42 (r2, in date order, searches included),
OpenViking 1x ingest about $1 per build (estimated, it logs no tokens), the homogeneity check $3.07, Memory Bank's 9
API sessions $2.55, the Mem0 and OpenViking pilot sessions $4.26 (two sessions that timed out logged no usage and are
counted at the dearest session seen, $1.35 each), the GPT judge $1.08. In all $23.96, under the $32 cap. Prices from
[gpt-5-mini](https://developers.openai.com/api/docs/models/gpt-5-mini) and
[pricing](https://developers.openai.com/api/docs/pricing), checked 2026-11-28. The Codex and Claude sessions ran on
subscriptions.

## Technical notes

These sessions and harness fixes are kept in the rows but not in the tables.

- **Harness fixes after r1.** An independent code review found faults, all fixed before r2:
  - a contestant could reach the tables with sessions missing, and errored sessions were scored
  - the API key and the Claude token were on the jail's command line, which any local user can read while a session
    runs. They now go through the jail's environment, and every saved file is scrubbed of them. A scan of every saved
    file finds neither.
  - memo kept HOME and its state folder across sessions. Its state folder logs every command with its arguments, so
    a later session could have read an earlier session's queries. No session did (no call or output names that log).
    Each session now gets a fresh copy. r2's Hermes memo rows and 10 of the 25 Claude memo rows ran before this fix.
  - OpenViking's browse commands (ls, read, grep) would have crashed the harness after a session, and its paths
    were not normalized
  - the blind mask hid answers with a slash, such as «Europe/Moscow». Fixed before any r2 sheet. The r1 sheets
    predate it.
- **Mem0 runs with its default config, reranker off.** The reranker only reorders the hits it already has, and here
  it made a search take about 40 s. Both pilot sessions with it timed out at 900 s and are set aside.
- **OpenViking's 25 sessions are split between Codex and the API**: 23 on Codex, and the 2 pilot sessions on the
  API. Wall time is compared only within one provider.
- **Mem0's first two r2 sessions ran on the API** (the pilot), the other 23 on Codex.
- **Set aside:** sessions refused for quota (Codex 429, Claude's 5-hour limit), two sessions that ran out of disk,
  one session killed when the pilot was stopped for the review, and r1's first Claude run, which left the agent's
  standard input open. The first r2 answer-key gate scored 17 of 18 UNKNOWN (the agent read a cancelled limit as
  "no limit"). It is kept as run `r2-gate1`. The rerun scored 18 of 18.
