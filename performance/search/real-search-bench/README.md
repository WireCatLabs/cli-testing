# Search bench on real data: does one search put the answer where an agent can reach it?

**Status: 2026-12-16, one run, scored by script. No agent and no model call.**

## Why it was run

The owner wants wcat to return everything that matches a question, and the paid agent rounds on his real Telegram
archive ([memory-real-r1](../../agents/memory-real-r1/README.md)) mix two things: whether search finds the messages
and whether the agent reads them. Those rounds cost money and judge calls. This bench asks the first question alone,
for free: for each question, does one search with the user's words return the messages that answer it, on the first
page (L1) or in the reads that page offers (L2)? The decision it feeds is which search gaps to fix in wcat before the
next agent round.

## What was compared

| Row | What it is | Query |
| --- | --- | --- |
| wcat (current main) | wcat 3.15.8 on cli-core 3.22.7, local build of both repositories' main | `wcat search all "<question>" --compact`, the question as typed (wcat's skill asks for the user's words) |
| qmd structured | qmd 2.9.0 `query`, its documented default form | `intent:` and `vec:` = the question; `lex:` = up to 3 word stems, built by script |
| qmd keyword | qmd 2.9.0 `search` (BM25) | up to 2 word stems, built by script |
| wcat with later answers (dev arm) | wcat on cli-core branch `bench/later-answers` | as wcat; built from misses on these questions, so in-sample and not ranked |
| Lexical overlap (reference) | how many answer messages share a word stem with the question | none; never ranked |

qmd ANDs every word, and its stemmer handles English only, so the whole question finds nothing. A script built its
queries from the question and qmd's own index before any page was scored, with no access to the answers: 5-letter
stems (qmd prefix-matches them), rarest first, kept while the AND still matches at least 20 documents. Two earlier
query rules were rejected in review because they left qmd with empty or one-document pages; both are kept with the
private results.

## On what

- **Data.** One person's Telegram archive: 954,242 messages in 376 chats, 2016 to 2026. wcat reads its own store
  built from it, qmd reads its index of the same archive as one Markdown file per chat and day (13,864 files).
- **Questions.** The 63 questions of the real-data set that have an answer, in the owner's words. Each has an
  accept rule written before this run, with its answer messages agreed by two independent opinions: 35 need one
  message, 21 any of several, 5 a share of a list, 1 the latest value, 1 one of several explanations. The 16 with no
  answer or an unclear one are left out. 21 of the 63 keys still wait for the owner's check.
- **Machine.** Same machine and jail for every row: no network, the store and index behind a throwaway overlay, both
  unchanged after the run (size and modification time checked).

## How it is scored

- L1: an answer message is printed on the first page (wcat: as a hit or a `later:` line; qmd: its first 40
  characters show in a returned snippet).
- L2: also counted when it is in the reads the page offers: wcat's `# next:` commands, run by script; for qmd, the
  top 3 returned documents read whole.
- A question passes by its rule: one or any, at least one answer message; a list, the required share of the list's
  items; latest, the newest answer message.
- A gap of 2 questions or fewer is a tie. Tokens are o200k_base.

## Results

| Row | L1 pass | L2 pass | answer messages reached, L2 | first answer at rank 1 | tokens, page | tokens, page + reads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| wcat (current main) | **47 of 63** | **48 of 63** | 79 of 165 | 30 of 63 | 2,718 | 3,672 |
| qmd structured | 9 of 63 | 22 of 63 | 33 of 165 | 1 of 63 | 3,275 | 16,269 |
| qmd keyword | 9 of 63 | 10 of 63 | 12 of 165 | 3 of 63 | 3,525 | 10,912 |
| wcat with later answers (dev arm) | 49 of 63 | 50 of 63 | 82 of 165 | 30 of 63 | 3,496 | 4,511 |

Tokens are means per question.

- **wcat against qmd structured:** 38 questions pass at L1 only with wcat, none only with qmd. At L2, 26 and 0.
- **qmd returns the right day more often than it shows the answer.** A chat-day file holding an answer message was
  among qmd structured's 20 results for 35 of 63 questions, and in its top 3 for 19; for qmd keyword, 20 and 5. The
  snippet showed the message itself for 9 with either.
- **qmd keyword's reach limit:** its frozen query (an AND of 1 or 2 stems) matches any file holding an answer on
  only 29 of 63 questions, so it cannot pass the other 34 whatever its ranking does. Checked on the index, read-only.
- **By rule (L2, wcat):** one 31 of 35, any 16 of 21, explanations 1 of 1, lists 0 of 5, and the one latest
  question 0 of 1. Across the 5 lists, wcat reached 3 of their 23 items, qmd structured 2, qmd keyword 0.
- **Keys still under the owner's review:** wcat passes 37 of the 42 settled keys at L1 and 10 of the 21 under
  review, so 11 of its 16 misses are on keys the owner has not checked yet.
- **Where wcat misses:** questions answered in one-to-one chats pass at L2 for 15 of 25, those answered in groups
  for 33 of 38. Four of the five lists and the latest question are one-to-one; without them it is 15 of 20 against
  33 of 37.
- **Lexical overlap:** 97 of the 165 answer messages share at least one word stem with their question, 56 share
  two or more. A typical question shares a stem with about 30,000 messages of the archive.
- **Later answers (dev arm):** 2 more questions than wcat main (49 against 47 at L1), at 29% more page tokens.
  This is a tie by the rule above, and it is in-sample.
- Median time per search: wcat 13 s, qmd keyword 0.4 s, qmd structured 95 s. Time was not compared: the vector
  index fill counts in wcat's time, and the machine ran other work.

## What it means

- **Observed:** with the user's own words and one search, wcat puts an answer on the first page for 47 of 63
  questions; qmd, with queries built for it by script, for 9. The gap is far beyond the tie rule.
- **Observed:** neither tool returns a whole list in one search (wcat 3 of 23 items), and neither found the latest
  value on the one question that asks for it.
- **Interpretation:** qmd's scores depend on the query, and an agent writing its own queries may do better than this
  script; the agent round measured that (qmd answered 55 of 79 there). This bench says how much a single search
  gives, not how well an agent finishes.
- **Interpretation:** wcat's misses are mostly questions that need several messages (lists) and, less clearly,
  one-to-one chats. Lists and latest values are the gaps to fix first; the one-to-one gap needs more questions.
- **Scorer change after the data:** wcat prints a page whose hits share one chat in a short form (the chat once,
  then message numbers). The first scorer read only full references and missed it; fixed before any total was
  reported, it moved wcat from 44 to 47 at L1. Pages were not rerun.

## Not measured

Agent behaviour and answer quality; questions without an answer; repeated qmd structured runs (it uses a local
model that reorders results, one run each); latency; other stores or tools. The per-question rows, question texts and the queries stay
private.

## Files

- [search_bench.py](search_bench.py): the harness (`gates`, `queries`, `run`, `score`); the frozen design is its
  docstring. It imports `w4_pages.py` and `find1_measure.py` from
  [memory-real-r1/harness](../../agents/memory-real-r1/harness/) and the jail from [idea6.py](idea6.py).
- [sb_build_prefix.py](sb_build_prefix.py): the local build of wcat from cli-core and wirecat main.
- The answer keys, the frozen queries, every page and both reviews are private (cli-private,
  `reports/wcat-real-r1/search-bench/`).
