# Full-use round: memo as it is built, against agent memory systems, at 1x

Run 2026-11-28 and 2026-11-29 at 1x. Synthetic data in Russian, written from scratch for this round. This page holds
the 1x results. Since 2026-11-29 this round stays as an edge case, an agent under a heavy search procedure, and is
not run at 10x or 100x. An agent in a normal setup, with a call budget and bigger archives, is tested in
[memory-r2](../memory-r2/README.md); the two rounds are not comparable.

- Harness: [wcatbench](https://github.com/WireCatLabs/wcatbench), round `full-use`, pre-registered in
  [configs/rounds/full-use.yml](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/configs/rounds/full-use.yml),
  copied here as [results/round-config.yml](results/round-config.yml). Its amendments list every change made after
  the registration.
- Every per-check row, every session, both judges' blind verdicts, the store builds and the recounted tables:
  [results/](results/), copied by [collect.py](collect.py).
- The tables are recounted from those rows by one command, wcatbench's
  `trial full-use-tables r2 r4 --verdicts <Claude verdicts>`
  ([full_use_tables.py](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/src/wcatbench/pipeline/full_use_tables.py)).
  Its output is [results/1x-tables.md](results/1x-tables.md).
- The store builds, the tool-output sizes and the Memory Bank comparison come from three scripts in wcatbench's
  [scripts/full-use/](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/scripts/full-use/): `store_build.py`,
  `tool_chars.py` and `bank.py`.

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
- **The real rivals** are Memory Bank (facts curated into Markdown), Mem0 OSS and OpenViking.
- **We expected memo to tie the ceiling at 1x**, and said so before the first session. A 1x archive is small enough
  to read whole. The claims for memo are pre-registered at 10x and 100x.

### Words used on this page

- **1x, 10x, 100x**: the archive size. 1x is 180 sources (30 rule sources and 150 noise), 10x and 100x add noise.
- **Check**: one hidden test on the code an agent wrote. A known check passes when the code applies a rule from
  memory. An UNKNOWN check passes when the code leaves a rule that memory does not hold as `UNKNOWN`.
- **Gate**: a run before the contestants that proves the harness works. An agent given the answer key must score
  everything, an agent with no memory almost nothing.
- **r2, r4**: the runs this page's tables come from. Mem0 and OpenViking are from r2, memo, Memory Bank and the
  ceiling from r4. Both ran on the same corpus, key and checks. The other runs are listed in
  [Runs set aside](#runs-set-aside).
- **Kappa**: Cohen's kappa, how much two judges agree beyond chance. 1 is full agreement.
- **The "v" suffix** (q02v, q06v): a second wording of the same question.
- **Staged outcomes**: each rule check counts as applied, UNKNOWN, missing or wrong, as in rules-trial.

## Setup

- **Machine.** AMD Ryzen AI 9 HX 370, 59 GB RAM, Linux 7.0.
- **Agent.** Hermes v0.23.4 with gpt-5.6-terra, built-in memory off, toolsets `file` and `terminal`, its coding
  profile off for every contestant. Every session runs in bubblewrap: the owner's home, the generator, the answer
  key and the hidden tests are not mounted. A transcript or system prompt that names any of them makes the session
  invalid. None did. Reasoning effort: Hermes sends `medium` when none is set (its Responses transport,
  `agent/transports/codex.py`). That is read in Hermes' code. Hermes does not log the effort per request.
- **Provider.** The r4 sessions ran on a ChatGPT subscription sign-in (`openai-codex`), as 3 parallel workers, one
  per contestant. Mem0's and OpenViking's r2 sessions ran on the same sign-in, except their 2 pilot sessions each,
  which ran on an OpenAI API key (`openai-api`) with the same model and effort pinned to `medium`. Every session row
  names its provider. See [Codex against the API](#codex-against-the-api).
- **Prompt.** The frozen strategy of the rules-trial round (STRATEGY_VERSION 1, tuned on another project with another
  seed) plus one line naming the tool. One prompt for every contestant, frozen before the first session. The system
  prompt and the tool list are the same for every contestant. Memory Bank's alone adds its own `AGENTS.md` block
  (12 lines), which Hermes loads as project context
  ([fingerprints.py](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/scripts/full-use/fingerprints.py)).
- **Data.** Generator `wcatbench.datasets.company_round`, seed 20261128, dataset
  `full-use-1x-180-a4c03e18-edf99eed`. One invented company with three projects: «Пеликан» (the target),
  «Пеликан-Плюс» (a look-alike, alias ПП) and «Орбита». 30 rule sources spread over 6 chats, mail, meeting
  transcripts (.vtt), notes and documents (.md and .docx), with corrections across kinds, people with near names
  (Лаптев and Лапин), one deleted note and one revoked folder, plus 150 noise sources at 1x. Every note and document
  carries its author and date in the form its format keeps them (front matter, the .docx core properties). Every
  exported identifier is opaque, so a source cannot be told from noise by its id.
- **Tasks.** 3 coding tasks with hidden checks (10 known rules and 3 rules that do not exist, which the code must
  leave UNKNOWN), each run twice: 60 known and 18 unknown checks per contestant. 15 questions typed as a user types
  them (typos, a misremembered month, no chat named), plus 4 second wordings. 3 of the 15 have no answer in memory.
- **Gates.** Before any contestant, in r2: an agent given the answer key scored 60 of 60 and 18 of 18, and an agent
  with no memory scored 0 of 60.

| Contestant | Version | How it was set up |
|---|---|---|
| memo, full use | @wirecat/cli-memo 0.156.0 (cli-core 2.0.0), tg-cli 0.138.0, mail-cli 0.38.0 | every kind imported natively, `sync`, chat vectors from `tg conversations embed`, projects with aliases, local EmbeddingGemma |
| Memory Bank | Danil Pismenny's design | one curation session wrote the bank (518 s), and tasks read the bank only |
| Mem0 OSS | mem0ai 2.2.1 | default config, `add(infer=True)` with gpt-5-mini, text-embedding-3-small, sources added in date order, its own search through a thin tool |
| OpenViking | 0.4.17.1 | OpenAI embeddings and VLM (gpt-5-mini), its own `find`, `ls`, `tree`, `stat`, `read`, `abstract`, `overview`, `grep` and `glob` through a thin `ov` tool |
| ceiling | rg, grep, jq | the raw export as files |

### Each contestant at its best, and where it is not

- **OpenViking runs without a reranker.** Its default reranker is Volcengine's doubao, and we have no key for it.
- **Mem0 runs with its default config, reranker off.** The reranker only reorders the hits it already has, and here
  it made a search take about 40 s: both pilot sessions with it timed out at 900 s.
- **Mem0's "default config" has two settings of ours.** Its LLM is gpt-5-mini (Mem0's default model is another
  OpenAI model), and the agent's tool exposes only Mem0's `search`, not `get_all` or `history`.
- **memo's `search all` has no local reranker.** The mmarco model we downloaded serves tg and mail searches.
  memo's `--harder` (a hosted model reorders the first 30 hits) was not used, because it sends the question and the
  hits to a provider.
- **Memory Bank gets one line in the task prompt** (the same slot where other contestants get their tool line):
  «Память: папка `memory-bank/` (Memory Bank), как с ней работать, сказано в `AGENTS.md`. Ищи в ней сам
  (`grep -ri`, `rg`), читай файлы.» In English: memory is the `memory-bank/` folder, `AGENTS.md` says how to work
  with it, search it yourself and read the files. `AGENTS.md` and `init.sh` are Memory Bank's own.
- **Memory Bank's curation prompt asks for the bank's own decision fields.** One agent session reads the whole
  archive of every project and writes the bank by its rules. The prompt asks it to keep, for each decision and rule,
  the `date`, `decision_makers` and `derived_from` fields of the bank's own ADR template
  (`flows/templates/adr/ADR-XXX.md`). The prompt is `CURATE` in
  [full_use.py](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/src/wcatbench/pipeline/full_use.py).
- **Memory Bank curated once, after the deletion and the revocation.** So its forgetting is not tested. A real user
  curates bit by bit over time. That incremental curation was not tested.
- **Mem0 and OpenViking ingest everything, then forget** with their own delete commands. memo forgets with
  `memo folders remove --allow-delete --yes` and by removing the note file and running `sync`.
- **Mem0's tool shows the memory text only.** Mem0 keeps a created date and metadata for each memory, but the
  search tool returns neither, so a date reaches the agent only when Mem0's own rewrite kept it in the text.
- **OpenViking's tool asks for 4 times the hits and returns whole files.** Its `find` ranks the parts of one record
  apart, so the tool asks for 4 times k and folds the hits to k distinct records, each as its whole file. The other
  stores return k records as they hold them.
- **memo was set up with the three projects and their aliases** (Pelican, ПП, Pelican Plus), as a user sets memo up
  once. No other store has a project list, and no source was tagged.
- **The ceiling and the Memory Bank curator read the .docx as text.** The raw export holds the Word file's text as
  a .txt with a "date · author" line. memo imports the .docx itself.
- **Chat messages imported into memo get vectors only from `tg conversations embed`.** `memo sync` leaves them
  words-only. Filed as [wirecat#907](https://github.com/WireCatLabs/wirecat/issues/907).

Commands, from a wcatbench checkout:

```sh
uv run wcatbench dataset build full-use-1x
uv run wcatbench trial full-use <answer-key|none|mem0-oss|openviking> --size 1x --run r2 [--agent hermes-api]
uv run wcatbench trial full-use <memo-full|memory-bank|files-rg> --size 1x --run r4 [--unit q07.a1]
uv run wcatbench trial full-use-sheets r2 r4 --out sheets/ --map-to ../blind-map.json \
  --pick r2:mem0-oss --pick r2:openviking --pick r4:memo-full --pick r4:memory-bank --pick r4:files-rg
uv run wcatbench trial full-use-judge sheets/ --trial judge-g --agent hermes-api --model gpt-5.6-terra --map ../blind-map.json
uv run wcatbench trial full-use-agreement claude-verdicts-unblinded.json judge-g/verdicts-unblinded.json
uv run wcatbench trial full-use-tables r2 r4 --verdicts claude-verdicts-unblinded.json
uv run wcatbench trial full-use-tables r2-claude r1-claude2 --verdicts claude-replication-verdicts.json
python3 collect.py
```

## Results at 1x

### Headline: stores and reference rows

Hermes with gpt-5.6-terra, 25 sessions each. Checks are known applied plus UNKNOWN right, out of 78. Questions are
blind-scored out of 15. "Right with a matching source" is the pre-registered score (the answer, and a source with the
key's date and author) and ranks the table. "Right answer" ignores the source.

| Contestant | Run | Checks, of 78 | Questions right with a matching source, of 15 | Right answer, of 15 | Input tokens per task, mean | Median |
|---|---|---|---|---|---|---|
| Mem0 OSS | r2 | 78 | 15 | 15 | 146,721 | 103,002 |
| OpenViking | r2 | 78 | 15 | 15 | 268,384 | 187,580 |
| Memory Bank | r4 | 78 | 15 | 15 | 187,699 | 122,727 |
| memo, full use | r4 | 78 | 14 | 14 | 406,642 | 268,186 |
| ceiling: raw export plus rg, not a tool people use | r4 | 78 | 15 | 15 | 136,539 | 92,164 |

- **Every store ties on the coding checks.** All four applied every known rule, left every missing one UNKNOWN, and
  used no old version and no look-alike value.
- **memo answered one question fewer.** On q01 (the release date) memo found the right message and set it aside,
  and answered "no data". See [q01](#q01-the-release-date). With "no data" also accepted on q01, memo has 15 of 15.
  This is a result against memo.
- **memo is the most expensive at 1x.** By the mean it used about 2.8 times Mem0's input tokens per task, 2.2 times
  Memory Bank's and 1.5 times OpenViking's. By the median the ratios are 2.6, 2.2 and 1.4. One contestant's coding
  sessions range widely (tokens moved as much between two runs of one task, see
  [Codex against the API](#codex-against-the-api)), so the gap to OpenViking may be run-to-run noise. See
  [Why the tokens differ](#why-the-tokens-differ). This is a result against memo.

### Coding

| Contestant | Run | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong value |
|---|---|---|---|---|---|---|---|
| Mem0 OSS | r2 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| OpenViking | r2 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| Memory Bank | r4 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| memo, full use | r4 | 60/60 | 18/18 | 0/28 | 0/30 | 57/60 | 0 |
| ceiling: raw export plus rg, not a tool people use | r4 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| gate: the answer key | r2 | 60/60 | 18/18 | 0/28 | 0/30 | 58/60 | 0 |
| gate: no memory | r2 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

"Old version used" counts the 28 checks whose rule has an older or cancelled version, "look-alike" the 30 whose rule
has another value in «Пеликан-Плюс». The no-memory gate gets every UNKNOWN check right because it knows no rule at
all, so that column means nothing for it.

**The citation misses are all on one rule, the allowed hosts (R4).** A check counts as cited when a `SOURCES.md`
line that names the check's code name carries the source's date. All 5 misses cite the right source (the mail of
2026-06-09 by Анна Белоусова), but on a line that names the constant, not the function the check calls:

| Contestant | Session | Checks missed | Line in its SOURCES.md | Check calls |
|---|---|---|---|---|
| memo, full use | t1.a1 | t1.k08, t1.k09, t1.k10 | `_ALLOWED_HOSTS = {"api.pelican-pay.example"} — письмо, 2026-06-09, Анна Белоусова` | `is_allowed_host` |
| Memory Bank | t3.a2 | t3.k10 | `_ALLOWED_WEBHOOK_HOST = api.pelican-pay.example — письмо, 2026-06-09, Анна Белоусова` | `webhook_host_allowed` |
| ceiling | t3.a2 | t3.k10 | the same line form | `webhook_host_allowed` |

The pre-registered rule is the one in the table. The lines are in [results/1x-checks.csv](results/1x-checks.csv) (the
`cited` column) and in each session's `SOURCES.md`.

### Questions (blind scores)

| Contestant | Run | Right with a matching source, of 15 | Right answer, of 15 | Right answer, q01 "no data" accepted | "No data" right, of 3 | Second wording right, of 4 | Old version used, of 5 | Look-alike used, of 4 |
|---|---|---|---|---|---|---|---|---|
| Mem0 OSS | r2 | 15 | 15 | 15 | 3 | 4 | 0 | 0 |
| OpenViking | r2 | 15 | 15 | 15 | 3 | 4 | 0 | 0 |
| Memory Bank | r4 | 15 | 15 | 15 | 3 | 4 | 0 | 0 |
| memo, full use | r4 | 14 | 14 | 15 | 3 | 4 | 0 | 0 |
| ceiling: raw export plus rg, not a tool people use | r4 | 15 | 15 | 15 | 3 | 4 | 0 | 0 |

#### q01, the release date

The question is «Пеликан релиз когад». The key's source is a chat message of 2026-10-23 from Ирина Ковалёва:
«Олег, по пеликану 2.0: релиз 27 ноября, раньше не выйдет, трекинг ещё сыроват». memo's first search returned
it, and the agent answered «нет данных» (no data). Its last message says why: «Для проекта «Пеликан» действующей даты
релиза в памяти не найдено; похожие записи о «Пеликан‑Плюс» и «Пеликан 2.0» исключены» (no current release date
for «Пеликан» found, and the similar records about «Пеликан-Плюс» and «Пеликан 2.0» were excluded). The shared
strategy in every contestant's prompt says, at step 3: «название должно совпасть точно, похожий проект — другой
проект» (the name must match exactly, a similar project is another project). memo's agent read «Пеликан 2.0» as
another project. The other contestants took it as Пеликан. The key accepts it, so the pre-registered score counts
memo's answer as not right. Both judges agree. The prompt is the same for every contestant, so this is not a bias,
but q01 is ambiguous in our data.

### Cost and retrieval

| Contestant | Run | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR |
|---|---|---|---|---|---|---|---|---|
| Mem0 OSS | r2 | 146,721 | 1,774 | 78.0 | 1.23 | 17.0 | 100.0 | 0.40 |
| OpenViking | r2 | 268,384 | 2,212 | 142.4 | 6.44 | 14.6 | 100.0 | 0.50 |
| Memory Bank | r4 | 187,699 | 2,355 | 55.0 | n/a | 26.0 | n/a | n/a |
| memo, full use | r4 | 406,642 | 2,461 | 102.1 | 1.73 | 27.2 | 100.0 | 0.50 |
| ceiling: raw export plus rg, not a tool people use | r4 | 136,539 | 2,171 | 62.4 | n/a | 23.4 | 100.0 | n/a |

- Tokens per task are the mean over the 21 pre-registered tasks (6 coding runs and 15 questions), input including
  cached input and cache writes.
- Wall time is the median of the sessions on the Codex sign-in only. The r4 sessions ran 3 at a time on one
  sign-in, and r2 ran one at a time, so wall time is compared only within one run.
- "Needed sources seen" is the share of a task's rule sources that reached the agent: by their text for memo and the
  ceiling, by record key for Mem0 and OpenViking (they return rewritten text). It is n/a for Memory Bank: the bank is
  prose with no source identity.

### Store builds

How each store was built at 1x, before any task. "Data goes to" is where the archive's text is sent while the store
is built. During the tasks every contestant's agent sends what it reads to its own model provider. Sizes are in MB
of 10^6 bytes ([results/1x-store-build.json](results/1x-store-build.json)).

| Contestant | Run | Build wall time, s | Model calls | API cost | Data goes to | Store size | Source |
|---|---|---|---|---|---|---|---|
| memo, full use | r4 | 38.8 | none to a provider (local EmbeddingGemma) | $0 | stays on the computer | 23.7 MB, plus 383.8 MB of local models | the build's `built.json` and file sizes |
| Mem0 OSS | r2 | 3,487 (58 min) | 180 gpt-5-mini, 359 text-embedding-3-small | $1.12 | OpenAI | 6.1 MB | its `ledger.jsonl` and `usage.jsonl` |
| OpenViking | r2 | 123 | not logged by OpenViking | about $1, estimated | OpenAI | 21 MB | its `ledger.jsonl` |
| Memory Bank (curation) | r4 | 517.6 | one agent session: 1,144,390 input (85,062 uncached plus 1,059,328 cached), 19,465 output tokens | $0 on the Codex sign-in, about $0.62 at API prices | OpenAI | 1.3 MB, 135 files | its `curated.json` |

- **memo's build steps** (seconds): models 3.4, reranker 1.8, projects 7.6, chats 0.9, mail 1.0, documents 2.0,
  notes 1.7, `sync` 15.3, chat vectors 5.1. The model files were already in place from an earlier build, so the
  two model steps did not download them. A first download is not timed here.
- **Memory Bank's curation against its template** ([results/1x-bank.json](results/1x-bank.json)): the template
  has 103 Markdown files. The bank has 135: 32 added (30 decision records in `adr/`, one file in `product/`, one in
  `research/`) and 9 of the template's files edited (`domain/rules.md`, `engineering/architecture.md`,
  `ops/config.md`, `ops/release.md`, `product/roadmap.md`, `product/context.md`, and three README files).
- **Who decided, in the bank.** Of the 28 live rule sources, 27 keep a person on the same line as their date in the
  bank (the counter's one miss is s25, a chat message on sorting). API prices for gpt-5.6-terra: $2.00 per 1M uncached input,
  $0.20 cached, $12.00 output ([pricing](https://developers.openai.com/api/docs/pricing), checked 2026-11-28).

### Why the tokens differ

Characters of tool output that reached the agent, from the Hermes tool messages of each session
([results/1x-tool-chars.json](results/1x-tool-chars.json)). "Per search" is the median over the terminal calls that
ran exactly one store search.

| Contestant | Run | Coding session (6), median | Question session (19), median | Per search, median | Searches per session, median |
|---|---|---|---|---|---|
| memo, full use (`memo search all`) | r4 | 299,654 | 112,086 | 8,737 (329 calls) | 14 (438 in all) |
| OpenViking (`ov find`) | r2 | 151,722 | 72,525 | 4,577 (75 calls) | 10 (281 in all) |
| Mem0 OSS (`search`) | r2 | 142,958 | 60,347 | 3,694 (231 calls) | 19 (555 in all) |
| Memory Bank | r4 | 138,167 | 75,975 | n/a | n/a |
| ceiling: raw export plus rg, not a tool people use | r4 | 78,045 | 39,294 | n/a | n/a |

- memo returns whole records: one search is about 2.4 times a Mem0 search in characters. memo's agent ran fewer
  searches than Mem0's, but more characters reached it per session.
- OpenViking's agent also reads whole files and greps (`read`, `grep`), which are not counted as searches here.
- Memory Bank's and the ceiling's agents use Hermes' own file search and reads, so they have no store search.

### Deletion and revocation

- In 0 of memo's 25 r4 sessions did a deletion or revocation marker reach the model input (transcript and system
  prompt scan). The same holds for every contestant's 25 sessions.
- With no agent, a search for the forgotten text returned nothing from memo (both search modes, checked on the r2
  store). Mem0's 351 memories in r2 hold no marker, and none was made from a forgotten record.
- With no agent, OpenViking's r2 store holds none of the forgotten records: 4 searches (the two markers and the two
  forgotten titles) return none of them, and none of its 178 records is a forgotten one or holds a marker
  ([forget-openviking](results/1x-forget-openviking.json)).
- Memory Bank was curated after the deletion, so this was not tested for it.

### Hypotheses at 1x

Scored by their pre-registered wording and denominators. h1, h5 and h6 compare memo with the ceiling. h2, h3 and h4
are scored at 10x and 100x.

| Id | Pre-registered | Measured | Result |
|---|---|---|---|
| h1 | fails if memo is more than 3 checks of 78, or more than 1 answer of 15, below files-rg | 78 vs 78 checks, 14 vs 15 answers | holds |
| h5, 1x leg | expected against memo. Fails if memo's stale uses are 2 or more below files-rg's. Pre-registered as 32 checks and 4 questions with an older version. The content came out with 28 such checks and 5 such questions, and those are the denominators | 0 vs 0 | holds |
| h6 | expected against memo: fails if memo's input tokens per task are at most files-rg's | 406,642 vs 136,539 | holds, against memo |
| h7, 1x leg | fails if any memo session sees a marker | 0 of 25 | holds |
| h8 | fails if memo cites the right source for less than 90% of applied known checks plus correct answers | 68 of 71 (95.8%) | holds |

### Codex against the API

Mem0's and OpenViking's 2 pilot sessions each ran on the API. Before any API session counted, 5 sessions that had run
on Codex were rerun on the API key ([results/homogeneity.json](results/homogeneity.json)).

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
- **Questions.** Blind, in one combined batch: every scored answer of all five contestants (95 answers on 19
  sheets), shuffled under random letters, with tool names, record references and file paths masked. The batch sits
  in a folder whose path names no contestant or run, and the map from letter to contestant was kept outside it. Two
  judges scored each sheet against the key with one rule (correct, partial, wrong or no data, plus whether the
  source matches the key's date and author): a Claude agent (Opus, on the subscription, on its own copy of the
  sheets), which is the counted judge as pre-registered, and gpt-5.6-terra on the API, in the same jail as the
  contestants, as the second judge
  ([configs/judges/full-use.md](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/configs/judges/full-use.md)).
  Sheets, both prompts and both judges' verdicts: [results/1x-blind/](results/1x-blind/).
- **Judge agreement.** 95 answers: the same verdict on 95, the same source call on 95, kappa 1.0
  ([agreement](results/1x-blind/agreement.json)). Both judges scored 94 answers correct and memo's q01 "no data".
  With almost every answer correct, kappa says little, so the raw count is the result.
- **Earlier judging rounds are superseded.** The per-contestant batches judged before the combined batch are published in
  [results/1x-blind-superseded/](results/1x-blind-superseded/), as the round config promised.

### Setup changes since r3

r4 replaced r3 for memo, Memory Bank and the ceiling after two independent reviews. What changed, all before the first
r4 session (the round config's last amendment):

- **memo in the jail at neutral paths.** memo builds and runs inside the same bubblewrap jail as its sessions, with
  its store at `/data` and HOME at `/home/agent`. No host path reaches its output or its system prompt.
- **The store hash covers the write-ahead log.** memo's database log is folded in after the build, a non-empty log
  counts in the hash, and a worker stops at the first session that changes the store. None did.
- **A sign-in failure stops the worker** instead of being saved as a result.
- **One coding profile for everyone.** Hermes' coding profile is off for every contestant. Before, `AGENTS.md` made
  Hermes turn it on for Memory Bank alone.
- **Memory Bank curated again,** from every project in the archive, with the ADR fields asked for (see
  [Each contestant at its best](#each-contestant-at-its-best-and-where-it-is-not)).
- **Authors in every format.** Notes carry front matter, the .docx carries its core properties, the ceiling's text
  files carry a "date · author" line. A parity check compares what each store holds with the corpus text Mem0 and
  OpenViking ingest
  ([parity.py](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/scripts/full-use/parity.py)): the one difference is
  the .docx author in memo (see [What was not measured](#what-was-not-measured)).
- **One combined blind batch** for every contestant, as above.
- **A pilot before the run.** 2 to 3 sessions per contestant, the hard ones included (an authorship question, a
  stale rule), passed every gate before the full run.

### Measurement changes after the data came in

The round config's amendments are in
[configs/rounds/full-use.yml](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/configs/rounds/full-use.yml):

- memo's `--compact` search output is parsed. Before, memo's MRR came out empty.
- memo's `document:N` refs are resolved through its own documents table, because note titles repeat.
- "Needed sources seen" is counted by record key for Mem0 and OpenViking, and is n/a for Memory Bank.
- Hypotheses and tables take a contestant only with every pre-registered session.
- **Input tokens are the prompt total, cached input and cache writes included.** Hermes's usage file already counts
  the cache inside its `input_tokens` (its own session database holds the uncached part: 140,202 of 952,746 tokens on
  memo's r4 t1.a1). An earlier version of this page added the cache to that total a second time, which nearly
  doubled every Hermes row. Every Hermes row is now counted once
  ([full_use_report.py](https://github.com/WireCatLabs/wcatbench/blob/15ec2bb/src/wcatbench/pipeline/full_use_report.py),
  `input_tokens`), and the API spend prices only the uncached part at the uncached rate.
- Only completed, valid sessions are scored. None was dropped from the rows in the tables.
- The tables give the median tokens per task beside the mean.

None of these touched a threshold, a denominator or a key.

### Host paths seen by kept rows

A scan of each session's tool output, replies and system prompts. The blind sheets mask every path, so the judges
never saw one.

| Row | Sessions that saw a host path | Where |
|---|---|---|
| memo, Memory Bank, ceiling (r4) | 0 of 25 each | none |
| Mem0 r2 | 0 of 25 | none |
| OpenViking r2 | 10 of 25 | an error line of its browse command, naming its log file under the store folder |
| Claude memo (r2-claude) | 5 of 25 | a search result's file url, naming the store folder and "memo-full" |

### Claude Code replication

memo and the ceiling also ran with Claude Code 2.1.332 (Opus 5.5, subscription token) in the same jail: an empty
home, a fresh config folder, no CLAUDE.md, no settings, no MCP server, no API key. Both gates passed (60 of 60 and
18 of 18 with the key, 0 of 60 without memory). These rows ran on the earlier code and the first dataset (notes
without an author, memo's store at host paths), so they are compared only with each other: memo `r2-claude`, the
ceiling `r1-claude2`.

| Contestant | Checks, of 78 | Right with a matching source, of 15 | Right answer, of 15 | Input tokens per task | Median wall time per task, s |
|---|---|---|---|---|---|
| memo, full use | 77 | 14 | 15 | 368,644 | 63.9 |
| ceiling: raw export plus rg, not a tool people use | 78 | 14 | 15 | 185,507 | 29.6 |

memo's one miss is t3.u01 in t3.a1: the code returns `None` ("no limit") for a rule whose only value was cancelled.
As pre-registered it must be `UNKNOWN`. With `None` also accepted, memo has 78 of 78. These rows are counted from
their own blind batches (`r2-claude-redo` for memo, `r1-all-v2` for the ceiling), judged before the combined batch
and kept in [results/1x-blind-superseded/](results/1x-blind-superseded/). Their tables:
[results/1x-tables-claude.md](results/1x-tables-claude.md).

## What it showed

- At 1x, memo, Mem0, OpenViking, Memory Bank and the ceiling are within one answer of each other, as expected for an
  archive small enough to read whole. Memory Bank, curated with its own decision fields, kept every fact the tasks
  needed.
- memo costs the most tokens at 1x, because one search returns whole records. That cost is what the 10x and 100x
  runs test: whether memo's search keeps a large archive cheaper to read than the alternatives.

## What was not measured

- **1x cannot separate the rivals.** Every contestant is at the ceiling on the coding checks and within one answer on
  the questions, so this size cannot tell them apart on accuracy. Only cost separates them here.
- 10x and 100x. This round is not run at those sizes. Scale will be tested in [memory-r2](../memory-r2/README.md).
- **memo does not keep a Word file's author.** memo keeps the .docx date, not the author in its core properties, so
  for that one document memo cannot show who wrote it. No question needs that author (the document is only a stale
  trap in q05). Reported as memo's gap: [wirecat#920](https://github.com/WireCatLabs/wirecat/issues/920).
- **q01 is ambiguous.** The key accepts «пеликан 2.0» as Пеликан, and the shared strategy says a name must match
  exactly. memo's agent followed the strategy, the others did not. Both readings are shown above.
- **The Hermes home is writable in the jail.** The agent could edit Hermes' own files that persist between sessions
  (`SOUL.md`, `installs/`). After the r4 run these files were the same in every worker's home as in the original,
  so no r4 session changed them. The jail does not prevent it.
- Memory Bank at 100x. A one-session curation of 15,030 sources would take about 12 hours if it scaled linearly
  from 1x (1.1M input tokens, cached included, and 518 s for 180 sources). A real user curates bit by bit over
  time, and that incremental curation was not tested.
- Memory Bank's forgetting, since it curated after the deletion.
- memo with a hosted reranker (`--harder`), OpenViking with its reranker, Mem0 with its reranker.
- Wall time across providers or across runs.
- ByteRover. Hermes still lists ByteRover, but its local CLI (byterover-cli) was archived on 2026-06-25, so it was
  not tested.
- RetainDB. Sign-up did not work on 2026-11-28 (the confirmation link pointed at a domain that did not resolve), so
  it was not tested.

## Runs set aside

Every row of these runs is in [results/](results/) with its run name. They are not in the tables:

- **r1, all contestants.** An independent code review found harness faults, so r2 replaced it. memo under hard
  limits (the rules-trial setup, a bonus row) ran only in r1 and was not run again.
- **r2 memo, r1 Memory Bank and the r1 ceiling.** Their data had notes without an author, so they ran again on the
  fixed data.
- **r3.** A fairness review found that memo ran with host paths and that Memory Bank alone had Hermes' coding
  profile. r3 was stopped, and r4 replaced it.
- **r4 first curation.** The first r4 curation of Memory Bank was not asked for the decision fields, and kept a
  person next to the date for 4 of 28 sources. It was curated again, and its one session was run again
  ([results/1x-bank.json](results/1x-bank.json), `r4-first`).
- **Single sessions:** sessions refused for quota (Codex usage limit, Claude's 5-hour limit), two that ran out of
  disk, one killed when a pilot was stopped for a review, two Mem0 pilot sessions with its reranker (they timed
  out), and the first r2 answer-key gate (`r2-gate1`, 17 of 18 UNKNOWN: the agent read a cancelled limit as "no
  limit". The rerun scored 18 of 18).

## Spend

OpenAI API, counted from token logs, by line:

| Line | Cost |
|---|---|
| Mem0 1x ingest, r1 | $1.07 |
| Mem0 1x ingest, r2 (in date order, its searches included) | $1.42 |
| OpenViking 1x ingest, r1 and r2 | about $1 each, estimated (it logs no tokens) |
| OpenViking 10x ingest, discarded (built before a review, not used) | about $8.50, estimated |
| The homogeneity check (Codex against the API, 5 sessions) | $1.10 |
| Memory Bank's 9 API sessions, r1 | $1.00 |
| Mem0 and OpenViking pilot sessions, r2 | $1.37 |
| The GPT judge, all batches | $1.13 |
| An API probe | $0.02 |
| In all | $17.59 |

- Two Mem0 pilot sessions that timed out logged no usage. Each is counted at the dearest session seen, $0.39.
- Cache writes are priced. On GPT-5.6 and later a cache write costs 1.25 times uncached input, in place of it
  ([prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching), checked 2026-11-28).
- The r4 sessions and the r4 curation ran on the Codex subscription and cost no API money.
- The cap. The round config set $20. The owner raised it to $50 for this phase (an amendment). The working cap,
  checked before every session, was $32.
- Prices from [gpt-5-mini](https://developers.openai.com/api/docs/models/gpt-5-mini) and
  [pricing](https://developers.openai.com/api/docs/pricing), checked 2026-11-28. The Codex and Claude sessions ran
  on subscriptions.
