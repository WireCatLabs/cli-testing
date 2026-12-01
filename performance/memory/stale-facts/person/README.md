# Replaced facts: a named person's chat on top

Run 2026-11-30, on the store of the [simple check](../simple-check/README.md).

## Why it was run

After [`later`](../later/README.md) shipped, 4 questions of the simple check still found neither the old fact nor
its correction in the top 50 of `wcat search all`:

- "where am I going with Mingxuan over the National Day holiday?"
- "when is the coffee cupping at Boss Shen's shop?"
- "what day is the cuping at Shen Xinyi's cafe"
- "what day is xinran comming home"

All 4 name a person, and the answer is in that person's private chat. A message never holds its own chat's name or
its sender's name, so the name in the question matches nothing there. A Python sketch fixed all 4 (the record at
rank 1 or 2), with no harm on 2 control questions.

**The question.** Does the rule, built into cli-core's `search all`, put those records on the first page, and what
does it cost in time and SQL statements?

**The decision it fed.** Whether to ship it (IDEA-4) in the same release as `later` in `--compact`. It shipped:
cli-core 3.8.0 ([#3535](https://github.com/WireCatLabs/cli-core/pull/3535)) and wcat 3.9.0
([#956](https://github.com/WireCatLabs/wirecat/pull/956)).

## The rule

- Each question word of 4 or more letters, not a stop word and not a relation or title ("sister", "wife", "boss",
  "coach" …, a fixed list), is looked up among each messenger account's contacts.
- A contact counts when the word is a whole part of their own name, not their alias, the name has at most 3 words,
  and the owner has a private chat with them. At most 2 people.
- For each person, the same messages search runs inside that chat, words and meaning, with every part of the
  person's name taken out of the question. Its first 3 hits go on top of the page, then the usual hits,
  without duplicates, same limit. It never removes a hit.
- Not under `--quick`, `--exact`, a query with fields (`chat:` …), or the messenger's server alone.

The relation list is there because a sketch run matched "my sister" to a contact saved as "Sister Li".

## Set-up

- **Data**: the simple check's store (LifeBench persona `fenghaoran`, synthetic, plus 42 chain records). Its models
  read in place, its database copied into a throwaway HOME, so the store itself never changed.
- **Before**: the released `@wirecat/wirecat` 3.8.0 (cli-core 3.7.0). **After**: the released 3.9.0 (cli-core
  3.8.0). Throwaway HOME, `DBUS_SESSION_BUS_ADDRESS=disabled:`, `TZ=UTC`. A first run with the cli-core branch build
  gave the same places.
- **Machine**: Linux, AMD Ryzen AI 9 HX 470, 59 GB RAM.
- **Scripts**:
  - [run.py](run.py): the 6 questions through one wcat build, `--json --limit 10`, 3 runs each, saved under the
    build's name. Where each chain record sits ([results.json](results.json)), and the page with `--compact`. Run it
    once per build; the throwaway folder is `PERSON_RUN_DIR`.
  - [cost.mjs](cost.mjs): `searchAll` from a cli-core build and from a copy with the person step taken out, in one
    process with the model kept warm, runs in turns. SQL statements counted at `node:sqlite`. First run 10 runs on
    the 3.8.0 branch build; the follow-ups below 20 runs each. The database is the throwaway HOME's.
  - [ab.mjs](ab.mjs): time only, two cli-core builds in one process, called in turns, for a machine under load.

## Results

**Where the chain records are**, top 10. `later@N` is under hit N. R1 to R6 are replaced facts, C1 and C8 are
unchanged (controls).

| Question | Record | Before | After |
| --- | --- | :---: | :---: |
| R1 · where am I going with Mingxuan over the National Day holiday? | old (Xiamen) | later@5 | - |
| | new (Guilin instead) | - | **1** |
| | new (Mingxuan's reply) | - | later@1 |
| R2 · when is the coffee cupping at Boss Shen's shop? | old (Saturday, May 17) | - | **1** |
| | new (moved to May 25) | - | later@1 |
| R2 · what day is the cuping at Shen Xinyi's cafe | old | - | **2** |
| | new | - | later@2 |
| R6 · what day is xinran comming home | old (July 12) | - | **2** |
| | new (July 19) | - | later@2 |
| C1 · when is the sunrise shoot with Jianing? | plan | 1 | 1 |
| | confirmation | later@1 | 3 |
| C8 · when is the trail race with Yunfei? | message | 2 | 1 |
| | calendar entry | 1 | 4 |

In all 4 replaced facts the correction is now on the page, as a hit (R1) or in `later` right under the old fact (R2,
R6). The controls keep both records in the top 4.

**Cost**, `searchAll` alone, median of 10 ([cost.mjs](cost.mjs)):

| Question | statements, without / with | added | ms, without / with | added |
| --- | ---: | ---: | ---: | ---: |
| R1 · Mingxuan | 891 / 1,072 | +181 | 1,068 / 1,125 | +57 |
| R2 · Boss Shen's shop | 804 / 1,090 | +286 | 1,007 / 1,168 | +161 |
| R2 · Shen Xinyi's cafe | 896 / 1,079 | +183 | 1,038 / 1,114 | +76 |
| R6 · xinran | 834 / 1,014 | +180 | 977 / 1,015 | +38 |
| C1 · Jianing | 812 / 999 | +187 | 1,051 / 1,095 | +45 |
| C8 · Yunfei | 779 / 946 | +167 | 1,041 / 1,076 | +35 |
| names nobody: anniversary dinner | 770 / 774 | +4 | 990 / 1,018 | +27 |
| names nobody: parking space | 882 / 890 | +8 | 1,078 / 1,130 | +52 |

A question that names nobody pays only the contact lookups: 4 to 8 statements. Its +27 and +52 ms are noise of the
same size as the runs' spread, so the time added for a named person is roughly 35 to 160 ms. Through wcat, a whole
call took 1.5 to 1.8 s before and after; the difference between runs is noise.

## Follow-up: the cost cut in cli-core 3.8.1

Run 2026-12-01, same store and machine.

**Why.** The first run's cost (about 170 to 320 statements and up to 160 ms per search naming a person) was too high
for every search an agent makes. The owner asked for under 20 statements and 20 ms, with the same ranks.

**What the cost was.** A trace of every statement the person step made (`SQL=1` in [cost.mjs](cost.mjs)):

- The contact lookup costs 8 to 12 statements, not the bulk.
- The rest is a second messages search per person, with words, replies and meaning. Each of its 5 to 6 steps
  prepares the query again: about 10 statements reading the index state and 8 resolving the chat, each time.
- 38 of them are document counts for discovery's follow-ups: later messages that share a rare word with a hit. The
  person step keeps only the hits' order, so it never showed them.

**The change.** cli-core 3.8.1 ([#3537](https://github.com/WireCatLabs/cli-core/pull/3537)) skips the follow-ups
inside the person's chat. wcat 3.10.0 ([#958](https://github.com/WireCatLabs/wirecat/pull/958)) ships it.

**Cost**, `searchAll` alone, median of 20 runs in turns, 3.8.0 → 3.8.1 (raw: [cost-3.8.0.jsonl](cost-3.8.0.jsonl),
[cost-3.8.1.jsonl](cost-3.8.1.jsonl)):

| Question | statements added | ms added |
| --- | ---: | ---: |
| R1 · Mingxuan | 198 → 127 | 3 → 27 |
| R2 · Boss Shen's shop (2 people) | 322 → 240 | 114 → 113 |
| R2 · Shen Xinyi's cafe | 200 → 127 | 108 → 44 |
| R6 · xinran | 197 → 123 | 60 → 40 |
| C1 · Jianing | 204 → 122 | 47 → 31 |
| C8 · Yunfei | 184 → 123 | 46 → 30 |
| names nobody: anniversary dinner | 4 → 4 | 27 → 18 |
| names nobody: parking space | 4 → 4 | 3 → -20 |

About 60 to 80 fewer statements per named person. The milliseconds are within the runs' spread, about ±50 ms.

**Ranks.** Every hit and its order were the same in all 8 questions: each person's 3 hits, the top 10 and `later`,
compared byte for byte. [run.py](run.py) on wcat 3.9.0 and 3.10.0 gave the same places as the table above.

**Why not under 20.** Two lower bounds:

- Statements: even if a cache answered every statement that had already run earlier in the same search, about 48
  per person would remain. 20 of those are the follow-ups cut here. What is left needs one of two changes:
  - the index state and the chat read once per search, not once per step. The same repeats likely make up much of
    the 800-statement base of every search.
  - a separate search inside the chat that ranks differently.
- Time: embedding the question without the name and scoring the chat's vectors takes about 14 ms per person with the
  model warm.

**Also in 3.8.1.** A compact `later:` line keeps 200 characters, not 120. In R2 the line now reads "Sunday, May 25,
at 3 pm instead." Before, it ended "at 3…".

## Follow-up: read once per search, and "shop" (cli-core 3.8.4)

Run 2026-12-01, same store and machine.

**Why.** The 3.8.1 trace above showed what was left: each step of a messages search read the index state again
(about 13 statements: the word index's state, the stems' state twice, the stemmers) and found the chat a `chat:`
names again (about 8). The person step's search inside a chat paid it again, and so did every search, named person
or not. A second run of the same trace showed a bug: in R2, "shop" matched a contact saved as "Small appliance
shop" (chat 438560). The search inside that chat added 113 statements and one hit at rank 4 (BUG-15).

**The change.** cli-core 3.8.4 ([#3548](https://github.com/WireCatLabs/cli-core/pull/3548)), wcat 3.10.1
([#963](https://github.com/WireCatLabs/wirecat/pull/963)):

- `search all` makes one map per search and passes it on every query. The index state, the stemmers and each chat a
  `chat:` names are read once per search. Nothing is kept between searches.
- A fixed list of place and business words (shop, cafe, repair, магазин …) is never read as a part of a name. A
  lowercase given name ("xinran") still is.

**Statements**, `searchAll` alone ([cost.mjs](cost.mjs)). Before is cli-core main at the 3.8.2 release, after is
#3548 on the same main (raw: [cost-3.8.2.jsonl](cost-3.8.2.jsonl), [cost-pr3548.jsonl](cost-pr3548.jsonl)):

| Question | whole search, before → after | person step, before → after |
| --- | ---: | ---: |
| R1 · Mingxuan | 1,018 → 889 | +127 → +57 |
| R2 · Boss Shen's shop | 1,044 → 800 | +240 → +55 |
| R2 · Shen Xinyi's cafe | 1,023 → 892 | +127 → +55 |
| R6 · xinran | 957 → 826 | +123 → +51 |
| C1 · Jianing | 934 → 805 | +122 → +52 |
| C8 · Yunfei | 902 → 773 | +123 → +53 |
| names nobody: anniversary dinner | 764 → 705 | +4 → +4 |
| names nobody: parking space | 806 → 747 | +4 → +4 |

A search that names a person runs about 130 fewer statements, and one that names nobody about 60 fewer. A named
person's chat now costs 51 to 57 statements, not 122 to 127. In R2 the read-once map alone gives 845 statements;
the shop rule takes off the other 45 and the second person.

**Ranks.** In 7 of the 8 questions every hit, its order and its `later` records were the same, compared byte for
byte. In R2 the shop chat's hit left rank 4 and every hit below moved up one place. The cupping message at rank 6
moved to 5 and now shows its `later` line, because only the first 5 hits get one. A build with the read-once map but
without the shop rule gave R2's page unchanged, so the map changes no rank. [run.py](run.py) on wcat 3.10.1 gave the
same places as on 3.10.0 for all 6 questions ([results.json](results.json)); its whole-call seconds there were taken
under the load described next, so they say nothing of speed.

**Milliseconds: no difference measured.** The machine ran other sessions' jobs (load average 26, then 55). That
doubled every search to 2.5 to 4 s, so the before and after runs of [cost.mjs](cost.mjs) cannot be compared.
[ab.mjs](ab.mjs) calls both builds in one process in turns, so both see the same load. Its medians of 10 differ by
−212 to +713 ms, with no direction ([ab-3.8.2-pr3548.jsonl](ab-3.8.2-pr3548.jsonl)). The statements cut are cheap
lookups of one row, so a few ms per search is the likely gain, below this noise.

**What is left of the 700 to 800.** In every search about 190 statements find a note's first chunk with a vector
(`SELECT min(k.id) … FROM chunks k JOIN embeddings v`) and 150 read a document by id (`SELECT * FROM documents WHERE
id = ?`), one per candidate note. They are the notes lane's own, not query preparation, and this change leaves them.

## Follow-up: the notes lane reads its candidates at once (cli-core 3.8.6)

**Why.** After 3.8.4 a `search all` still ran 700 to 900 statements. About 340 of them were the notes lane's (see
"What is left" above): each candidate note looked up its first chunk, and each candidate document was read by id,
one statement each, three times a search. The owner asked for them to be batched, with ranks and output unchanged.

**What changed** ([cli-core#3559](https://github.com/WireCatLabs/cli-core/pull/3559)). The documents and notes of a
list are read with one statement per table, and the first-chunk lookup runs once per answer of the vector index, not
once per note.

**Statements**, `searchAll` alone ([cost.mjs](cost.mjs), `RUNS=1`). Before is cli-core main at 3.8.5, after is #3559
on the same main (raw: [cost-3.8.5.jsonl](cost-3.8.5.jsonl), [cost-pr3559.jsonl](cost-pr3559.jsonl)):

| Question | whole search, before → after |
| --- | ---: |
| R1 · Mingxuan | 889 → 545 |
| R2 · Boss Shen's shop | 800 → 466 |
| R2 · Shen Xinyi's cafe | 892 → 549 |
| R6 · xinran | 826 → 480 |
| C1 · Jianing | 805 → 462 |
| C8 · Yunfei | 773 → 434 |
| names nobody: anniversary dinner | 705 → 360 |
| names nobody: parking space | 747 → 407 |

Every search runs 334 to 346 fewer statements, about 40% of the whole. The notes lane now reads documents 3 times
per search, not 150, and finds first chunks in a few statements, not about 190.

**Ranks and output: identical.** `cost.mjs` with `FULL=<file>` writes each question's whole `searchAll` answer.
Both builds' answers for all 8 questions were the same byte for byte: every hit, its order, its `later` records,
excerpts and scores.

**Milliseconds: not measured.** The machine's load average was 16 to 28 during the runs, so a few ms per search
would be lost in the noise, as in the follow-up above.

**What is left.** The biggest repeated statements now are the messages lane's word counts (`message_stems MATCH`,
56 to 83 a search) and the account lookups (about 27). They were not part of this change.

## What it showed

1. **The rule does what the sketch did.** All 4 questions now show the replaced fact with its correction, at rank 1
   or 2.
2. **The search inside the chat needs meaning.** With words alone, "cuping" (misspelt) and "comming home" found
   nothing useful in the chat. Built so the chat is a `chat:` filter that meaning follows, the cupping ranked 2nd in
   the chat.
3. **It costs a second messages search per named person**: about 170 to 290 statements and up to 160 ms. That is
   far more than `later` (12 statements, 1 to 4 ms).
4. **It reorders the controls a little.** The person's messages go above a note: C8's calendar entry went from 1 to
   4, still on the page.

## What was not measured

- **6 questions, one synthetic persona.** On a real store a common given name or a shared surname ("Feng" names 4
  contacts here) picks the 2 most recent contacts, which may be the wrong ones.
- **The relation list is English and Russian**, and fixed. A contact saved under a nickname is matched like a name
  unless the word is on the list.
- **No agent read the pages.** The compact pages, cut to each question's date, were written for a later agent check.
- **The messenger's server** was not asked; the step reads the local archive only.
