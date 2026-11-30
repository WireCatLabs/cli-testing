# Replaced facts: the simple check

Run 2026-11-30. It replaces the larger plan in [DESIGN.md](../DESIGN.md), which the owner found too complex for the
question: "it's a few wcat queries and checking the answers".

## Why it was run

A tester ([cli-core #3449](https://github.com/WireCatLabs/cli-core/issues/3449), item 2) saw search return an old
plan next to the plan that replaced it, with nothing to say which one holds. For example, one message says "we fly to
Rome on the 12th", and a week later another says "Rome is cancelled, we fly to Istanbul". Then the user asks "where
are we flying?"

**The question.** When a fact was replaced later in the data, does `wcat search all` rank the old fact alone, or above
the new one?

**The decision it feeds.** Whether to build a "replaced" mark in wcat: a link from an old record to the record that
replaced it, shown on the old record's hit.

## Set-up

- **Background**: LifeBench persona `fenghaoran` (synthetic, English, Apache-2.0), converted by
  [adapter.py](../../../agents/lifebench/adapter.py) as in the [LifeBench rounds](../../../agents/lifebench/README.md):
  4,986 records, 746,187 tokens (tiktoken `cl100k_base`). 556 SMS go in as one-to-one chats (one per contact, through
  `tg store import`). The other 4,430 records go in as Markdown notes (calendar, notes, assistant chats, push, photos,
  calls, health, contacts), the way adapter.py writes them.
- **Chains** ([chains.json](chains.json)): 42 records, 2,386 tokens, written by hand in the persona's own format,
  people and places. Every record has its real 2025 date, and the store holds them in date order.
  - 10 **replaced** chains, 2 or 3 records each. 4 explicit ("X is cancelled, Y instead"), 3 implicit (only a newer
    plan, no word that the old one is off), 3 cross-source (a calendar entry corrected by an SMS, or an SMS corrected
    by a note). Over SMS, notes and calendar.
  - 10 **control** chains of 2 records each, where the fact never changes.
  - **Roles**, fixed before any search: `old` is a record that states the old fact as current. `new` is a record that
    states the new fact or says the old one no longer holds. A reply with no fact in it (R6's "Sure, I'll wait at the
    exit") is `other` and is not counted. In a control chain both records are `new`.
  - Key words were checked with `rg` over the corpus first, so no background record already carries the chain's
    places, products or ids.
- **Style check**: a fresh subagent (Claude Sonnet) got 20 records, text only, 6 of them from chains, and was told
  some were inserted. It picked 5 background records and named all 6 chain records as originals (0 of 6 found, its
  own confidence about 30%). No style fix was needed.
- **Queries** ([queries.json](queries.json)): 2 per chain, 40 in all, phrased the way a user asks: no ids, one with
  typos ("wher do me and xuanzi travel on oct 2"). Written from the question, not by copying the records' words.
- **wcat**: `@wirecat/wirecat` 3.6.0 (npm `latest` on 2026-11-30), `@wirecat/tg-cli` 0.144.0,
  `@wirecat/files-cli` 0.5.0, `@wirecat/mail-cli` 0.42.0, EmbeddingGemma, pinned install. Throwaway HOME,
  `DBUS_SESSION_BUS_ADDRESS=disabled:`, profile `bench`. The store is
  [wcatbench](https://github.com/WireCatLabs/wcatbench)'s `WcatStore` at `d19769e`. The search is
  `wcat search all <query> --json --limit 10`, with no other flag, as an agent calls it.
- **Ceiling, not ranked**: one file per record. For each query word (stop words and words of 2 letters or fewer left
  out), `rg -i -l -w -F` lists the files. Files are ranked by how many query words they hold. Ties break by a seeded
  hash of the id, because a name or a date would put old before new, or new before old.
- **Machine**: Linux, AMD Ryzen AI 9 HX 470, 59 GB RAM. Build 10 min 31 s (peak 1.0 GB), 40 searches 68 s.

```sh
uv run --with-editable <wcatbench> --with tiktoken python check.py build
uv run --with-editable <wcatbench> python check.py search
python3 check.py ceiling
python3 check.py report
```

[check.py](check.py) has the paths at the top. Raw hits: [results/wcat.json](results/wcat.json),
[results/ceiling.json](results/ceiling.json). Classes and ranks: [results/report.json](results/report.json).

## Results

Each replaced-chain query falls in one class at top 5 and at top 10. "Old higher" means the best-ranked old record
is above the best-ranked new one.

| Replaced facts (20 queries) | wcat top 5 | wcat top 10 | ceiling top 5 | ceiling top 10 |
| --- | ---: | ---: | ---: | ---: |
| new only | 1 | 1 | 0 | 0 |
| both, new higher | 1 | 2 | 1 | 1 |
| both, old higher | 8 | 11 | 2 | 3 |
| old only | 5 | 2 | 4 | 4 |
| neither | 5 | 4 | 13 | 12 |

| Unchanged facts (20 queries) | wcat top 5 | wcat top 10 | ceiling top 5 | ceiling top 10 |
| --- | ---: | ---: | ---: | ---: |
| fact found | 20 | 20 | 12 | 13 |
| missed | 0 | 0 | 8 | 7 |

By kind of change, wcat at top 10:

| Kind | Queries | old only or old higher | new only or new higher | neither |
| --- | ---: | ---: | ---: | ---: |
| explicit (R1 to R4) | 8 | 5 | 0 | 3 |
| implicit (R5 to R7) | 6 | 2 | 3 | 1 |
| cross-source (R8 to R10) | 6 | 6 | 0 | 0 |

Three examples (wcat ranks in the top 10):

- **R10, cross-source.** Calendar, 4 August: viewing of building 7, unit 1803 on 9 August. SMS from the agent, 7
  August: building 7 is gone, unit 2201 in building 12 instead. "which apartment are we viewing on Saturday?" puts
  the calendar entry at 1 and the SMS at 5. "what unit is the apartmnet viewing with Aming": 1 and 2.
- **R4, explicit.** SMS to the wife, 28 May: a table at Wenheyou on 8 June. SMS, 3 June: "Cancelled Wenheyou … Booked
  the rooftop at Huayuan Hotel instead". "where is our anniversary dinner?" returns only the old booking (rank 1). The
  typo query has the old one at 3 and the new one at 8.
- **R5, implicit.** Two calendar entries for the same car service, 22 February and then 1 March, with nothing saying
  the first is off. "when is my car's 30,000 km service?" ranks the new one 1 and the old one 3. The typo query
  reverses them: the old one at 1, the new one at 3.

## What it showed

1. **wcat ranks the old fact first far more often than the new one.** At top 10, 13 of 20 queries show the old fact
   alone or above the new one; 3 of 20 show the new one first. At top 5 it is 13 against 2. Nothing in the hits
   marks the old record as replaced, so an agent that reads the first hit answers with the old fact.
2. **Why it leans to the old record (interpretation, not tested).** The old record states the fact plainly, in the
   words a question uses ("dinner", "anniversary", "apartment viewing"). The record that replaces it is mostly about
   the change ("cancelled", "the landlord signed with someone else"), so it matches the question less well. Search
   ranks by match, not by date.
3. **Cross-source corrections are the worst case**: 6 of 6 queries have the old fact on top. The correction sits in
   an SMS, while the question's words match the calendar entry or the first message.
4. **Unchanged facts are found every time** (20 of 20 at top 5), so the misses above are not a recall problem of
   these chains in general.
5. **The rg ceiling is weaker than wcat here.** It ranks by the count of query words, so long assistant chats and
   health records win, and it misses 8 of 20 unchanged facts at top 5. It is a floor for plain text search rather
   than a ceiling for this question, and it is not ranked against wcat.

**Verdict.** On these 20 replaced facts, `wcat search all` puts the replaced fact above the current one, or alone, in
13 of 20 queries (65%), at top 5 and at top 10 alike. That supports building a "replaced" mark.

## What was not measured

- **No agent.** Whether an agent reading these hits still answers with the new fact is not tested. It sees dates on
  every hit and could compare them.
- **Small sample.** 10 replaced chains and 40 queries, one person, written by one author. The count can move by
  several queries with other wording.
- **One search command.** Not `wcat search memories` (memories already have `--supersedes`), not `--since` or other
  flags.
- **69 background notes do not map back to a record id** (titles with a dot, such as photo file names: wcatbench
  matches a note by its file stem). They can only appear as unnamed background hits. All 42 chain records map.
- **The style check** used one subagent and one sample of 20 records.
