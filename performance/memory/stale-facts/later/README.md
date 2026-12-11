# Replaced facts: `later` under the first hits

Run 2026-11-30, on the store of the [simple check](../simple-check/README.md).

## Why it was run

The simple check found that `wcat search all` gives the old fact alone, or above the record that replaced it, in 13
of 20 replaced facts. Search ranks by how well a record matches the question, not by date. The old record states the
fact in the question's words. The correction is mostly about the change ("Cancelled Wenheyou …"), so it matches
less well. In R4 ("where is our anniversary dinner?") the correction was not in the top 10 at all.

**The question.** If each of the first hits carries the newer records that may correct it, does an agent answer with
the current fact, and what does that cost in time and output size?

**The decision it fed.** Whether to ship `later` in `search all`, and whether on by default. The owner chose on by
default, with `--no-later` to turn it off (NEED-196 A). It shipped in cli-core
[#3533](https://github.com/WireCatLabs/cli-core/pull/3533).

## The rule

For each of the first 5 hits, at most 2 records that are newer (within 30 days) and not already on the page:

- the next message in the same chat (at most 1), or
- a record that shares 2 rare terms with the hit, or 1 term held by at most 2 records.

A term is a word of 4 or more letters, or a word with a digit, that is not a stop word, a month, a weekday or a year.
It is rare when at most 3 records hold it. Rarity comes from the word indexes' own counts, in one batched read. Each
hit gets at most one full-text lookup, over its 20 rarest terms, and its text is read up to 4,000 characters. Meeting
hits get none.

## Set-up

- **Data**: the simple check's store (LifeBench persona `fenghaoran`, synthetic, plus 42 chain records), copied
  before each run, never changed.
- **wcat**: the simple check's pinned install (`@wirecat/wirecat` 3.6.0) with the prototype patched into its bundle
  by hand (cli-core branch `proto/search-later`, `--later` to turn it on), throwaway HOME,
  `DBUS_SESSION_BUS_ADDRESS=disabled:`.
- **Machine**: Linux, AMD Ryzen AI 9 HX 470, 59 GB RAM.
- **Scripts**:
  - [simulate.py](simulate.py): the first sketch of the rule in Python, over the simple check's records. It made the
    hits the agent read, with and without `later`. It is looser than what shipped (one shared term held by up to 3
    records was enough, word pairs counted).
  - [run.py](run.py): the 5 questions through wcat, with and without `later`, 3 runs each: same hits, bytes, median
    seconds, and what sits under each hit.
  - [cost.mjs](cost.mjs): the rule alone against the store's SQLite file, 20 runs per question, counting SQL
    statements.

## Results

**Agent.** One model read the top 10 hits of 5 questions of the simple check (R4, R10, R8, C3, C8: 3 replaced facts,
2 unchanged) as JSON, once without `later` and once with it, and answered. On the 3 replaced facts it gave the current
fact in 2 of 3 without `later`, and in 3 of 3 with it.

**The 5 questions through wcat** with the prototype: the answer is in the top hits or under them for 4 of 5. The
miss was "what is my parking space number at work?". The parking note ranked first, but a note hit showed only its
matching line, "Note: New parking space", and the number B2-117 was in the line after it. That was a fault of the note
excerpt, not of `later`. The same release makes a short note line go on with the lines after it, up to about 240
characters.

For "where is our anniversary dinner?", hit 1 is the old Wenheyou booking and its `later` holds the cancellation:
"Cancelled Wenheyou, they can't give us the window. Booked the rooftop at Huayuan Hotel instead".

**Cost**, the rule alone ([cost.mjs](cost.mjs)): at most 12 SQL statements per search, +1 to 4 ms. The whole
`search all` call takes about 1.6 s either way; the difference between runs is noise.

**Output size** of the prototype (`--json --limit 10`):

| Question | without | with `later` | change | hits with `later` |
| --- | ---: | ---: | ---: | ---: |
| where is our anniversary dinner? | 3,257 B | 3,511 B | +7.8% | 1 |
| which apartment are we viewing on Saturday? | 4,422 B | 4,614 B | +4.3% | 1 |
| when is my dentist appointment? | 3,906 B | 3,906 B | 0% | 0 |
| what is my parking space number at work? | 4,305 B | 4,555 B | +5.8% | 1 |
| when is the trail race with Yunfei? | 4,288 B | 5,378 B | +25.4% | 4 |

The same hits came back in the same order with and without `later` for every question: it adds, it never reorders.

## What it showed

1. **`later` puts the correction next to the old fact in `--json`.** The anniversary correction, absent from the top
   10 before, is now under hit 1.
2. **It is cheap.** At most 12 statements and a few milliseconds; output grows by a quarter at most, and not at all
   when nothing newer relates.
3. **It also adds noise.** For the trail race, 4 hits carry `later`, and some of it is only the next message in the
   chat ("I can't go for the morning run"). An agent has to judge whether a later record changes the fact.

## Released version

The 5 questions again with the released `@wirecat/wirecat` 3.8.0 (cli-core 3.7.0, `pnpm add -g`), on a fresh copy of
the same store, `later` on by default and `--no-later` for the plain page ([run.py](run.py), 3 runs each):

- "where is our anniversary dinner?": hit 1 is the Wenheyou booking, and its `later` holds the cancellation ("Booked
  the rooftop at Huayuan Hotel instead, still June 8 at 7"), with no flag.
- "what is my parking space number at work?": hit 1's excerpt is now "Note: New parking space 2025-03-24 09:05:00
  Company assigned parking space B2-117 in the Fortune Center garage, monthly fee 450 yuan."
- The same hits came back in the same order with and without `later` for all 5 questions.

| Question | `--no-later` | default | change | hits with `later` | median s, without / with |
| --- | ---: | ---: | ---: | ---: | ---: |
| where is our anniversary dinner? | 4,582 B | 4,836 B | +5.5% | 1 | 1.49 / 1.50 |
| which apartment are we viewing on Saturday? | 4,897 B | 5,089 B | +3.9% | 1 | 1.59 / 1.56 |
| when is my dentist appointment? | 4,764 B | 4,764 B | 0% | 0 | 1.58 / 1.55 |
| what is my parking space number at work? | 4,567 B | 4,817 B | +5.5% | 1 | 1.59 / 1.55 |
| when is the trail race with Yunfei? | 4,407 B | 5,497 B | +24.7% | 4 | 1.53 / 1.63 |

Pages are larger than in the prototype table above on both sides, by 0.5 to 1.4 KB. Most of it is likely the longer
note excerpts: most hits here are notes (interpretation, not measured apart).

## What was not measured

- **One model, 3 replaced facts.** 2 of 3 against 3 of 3 is one question's difference. It shows the mechanism works
  on R4, not a rate.
- **5 questions, synthetic data**, one persona, chain records written by one author.
- **The agent read the Python sketch's output**, not wcat's: the shipped rule is stricter, so it can find less.
- **`--compact` was not read.** Everything above is `--json`. `--compact`, which the wcat skill tells agents to use,
  showed no `later` in 3.8.0; it prints each later record as an indented line under its hit since the release in
  [person](../person/README.md).
- **No real data.** How often `later` brings noise on a real store, with long chats and many notes, is not known.
  [later-gate](../later-gate/README.md) (2026-12-11) counts it for the chat's next message on the owner's benchmark.
- **Corrections older than 30 days**, or written in words that share no rare term with the old fact, are not found.
