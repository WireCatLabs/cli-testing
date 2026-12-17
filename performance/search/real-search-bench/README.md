# Search bench on real data: does one search put the answer where an agent can reach it?

**Status: round 1 2026-12-16 (keys-v4, 63 questions); round 2 2026-12-17 (keys-v5, 80 questions) and a wcat fix it
led to, in [Round 2](#round-2-keys-v5-and-the-messages-after-a-hit); round 3 2026-12-17, two reach mechanisms
(simulated, not shipped) and a faster newer-copy lookup, in
[Round 3](#round-3-two-reach-mechanisms-for-lists-and-latest-values-2026-12-17). Scored by script. No agent and no
model call.**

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

## Round 2: keys-v5 and the messages after a hit

### Why it was run

Round 1 had 5 list questions and 1 latest-value question, too few to tell whether wcat fails on them. The owner
approved a rewrite of the keys (keys-v5): 7 questions reworded, 2 dropped, and 17 new questions from one-to-one and
small-group chats with their accept rules and full answer lists. The 17 were written after the wcat work on round 1,
so they serve as a held-out set: a wcat change is developed on the old 63 and judged on the 17. The question: does
one search reach lists and latest values, and does a general wcat fix move them?

### What changed in the set

80 questions have an answer: one 40, any 21, list 9, latest 5, explanations 5 (14 more have none and are not
scored). 63 are the development set (round 1's, 7 reworded), 17 are held out. Rows, machine, jail and scoring are
round 1's; a new latest question passes when the current value is reached (its older values are kept apart in the
key).

### Baseline on keys-v5

| Row | L1 pass | L2 pass | first answer at rank 1 | tokens, page | tokens, page + reads |
| --- | ---: | ---: | ---: | ---: | ---: |
| wcat (main, 3.15.8 on cli-core 3.22.8) | **58 of 80** | **59 of 80** | 35 of 80 | 2,694 | 3,599 |
| qmd structured | 10 of 80 | 31 of 80 | 2 of 80 | 3,237 | 14,690 |
| qmd keyword | 11 of 80 | 16 of 80 | 3 of 80 | 3,472 | 10,234 |

By accept rule, L1 / L2:

| Row | one (40) | any (21) | list (9) | latest (5) | explanations (5) |
| --- | ---: | ---: | ---: | ---: | ---: |
| wcat (main) | 34 / 35 | 16 / 16 | 3 / 3 | 2 / 2 | 3 / 3 |
| qmd structured | 7 / 19 | 2 / 5 | 0 / 3 | 0 / 0 | 1 / 4 |
| qmd keyword | 7 / 8 | 3 / 3 | 0 / 2 | 1 / 1 | 0 / 2 |

Across the 9 lists, wcat's page and reads reached 18 of their 46 items, qmd structured 16, qmd keyword 9.

### Why lists fail

With 100 hits instead of 20, most list items still did not appear, while the right chat ranked 1 to 3. The missing
answers sat 1 to 15 messages after a hit in the same dialog: the hit is the question, the answer follows and shares
no word with it. wcat showed one next message, and only under the first 5 hits. A longer page does not help; showing
what follows each hit might.

### The fix and how it was chosen

Four settings of the messages shown after a hit were compared on the 63 development questions only (L1; main 47):

| Setting | L1 pass | tokens, page |
| --- | ---: | ---: |
| next 5 messages, first 5 hits | 48 of 63 | 3,547 |
| next 3 messages, all 20 hits | 50 of 63 | 5,237 |
| **next 5 messages, all 20 hits** | **53 of 63** | 6,968 |
| next 10 messages, all 20 hits | 53 of 63 | 11,072 |

Next 5 under every hit was chosen and the ship rule written before any held-out page: ship only if the held-out L1
rises by more than the tie (from 11 to at least 14 of 17) with no development question lost. A code review then
tightened it (in a big group the owner's or the same sender's message counts only until another post comes; a
record shows once, under its best-ranked hit), the development set was rerun on that build, and the held-out set
was run once on it. The fix shipped in cli-core 3.22.10
([cli-core#3983](https://github.com/WireCatLabs/cli-core/pull/3983)).

### Before and after

| Set | wcat main | wcat with the fix |
| --- | ---: | ---: |
| development, L1 | 47 of 63 | **53 of 63** |
| development, L2 | 48 of 63 | 53 of 63 |
| held out, L1 | 11 of 17 | **14 of 17** |
| held out, L2 | 11 of 17 | 14 of 17 |
| all 80, L1 | 58 of 80 | 67 of 80 |
| questions lost | | 0 |
| list items reached (page and reads), development / held out | 4 of 22 / 14 of 24 | 6 of 22 / 19 of 24 |
| by rule, L1: list / latest | 3 of 9 / 2 of 5 | 4 of 9 / 3 of 5 |
| tokens, page + reads, development / held out | 3,686 / 3,276 | 8,113 / 7,468 |

Median wall time per page in the jail: 11.7 s main, 11.3 s with the fix (both ran beside another bench run).

### What it means

- **Observed:** showing what follows each hit lifts wcat's first page from 47 to 53 of 63 on the development set
  and from 11 to 14 of 17 on the held-out set, with no question lost; the held-out gain is exactly the bar set
  before the run.
- **Observed:** lists and latest values moved little: 4 of 9 lists and 3 of 5 latest questions pass. The gains are
  mostly questions whose single answer follows the hit.
- **Interpretation:** what is left of the list gap is reach, not page length. Some items sit tens to hundreds of
  messages after any hit, and the round-1 latest question's answer about 840 messages after. That needs a different
  mechanism, not a bigger page.
- **Cost:** pages are about 2.5 times the tokens. The owner's rule puts recall first; folding the repeated chat
  context could cut it without losing answers, and was not tried.

### Not measured

Cold-cache time and a page of 20 long documents (more lookups per page now). Agent answers. Repeats of the held-out
run (it was run once, by design). The questions, keys and per-question rows stay private.

## Round 3: two reach mechanisms for lists and latest values (2026-12-17)

### Why it was run

After round 2, wcat's first page held an answer for 67 of 80 questions, but only 4 of 9 lists and 3 of 5 latest
values passed. The missing answers sit far from any hit. The owner asked for two general mechanisms that could reach
them:

- **A, the dialog around a hit:** what comes before a hit and its reply chains, not only the next 5 messages.
- **B, the newest value:** the newest records on the same subject, past the later lane's 30-day window.

The question: does either one, or both together, pass the round-2 release bar on the held-out set without losing a
development question? The owner also asked for the time of the later lane's newer-copy lookup (`newestOfSame`), cold
and warm, and a fix if it is slow.

### Setup

- **Baseline:** wcat main, 3.15.10 on cli-core 3.22.10, built locally. It ran on all 80 questions, with the same
  machine, jail and scoring as rounds 1 and 2.
- **Development set:** 53 of 63 at L1. **Held-out set:** 14 of 17.
- **Keys:** keys-v5.1. This is keys-v5 with the owner's ruling of 2026-12-17 on one payment-list question: the list
  must be complete and exact, from the Telegram data only. That question fails under both keys, so every total is
  the same under v5 and v5.1.
- **Release bar,** written and committed before any candidate page: held-out L1 at least main's + 3 (the round-2
  rule, a gain above the tie of 2). Here that is 17 of 17, with no development question lost.

### How the arms were tried

Both mechanisms were simulated on main's development pages: no build, no agent. A script added what each arm would
show under each of a page's first 20 hits, read from the store copy, and scored the result with the bench's accept
rules. Every added record costs one page line (reference, time, up to 200 characters), and its tokens are counted.

- **A:** the reply chain above a hit (up to 3 steps), up to 3 replies to it, and 3, 5, 10 or 20 messages before it.
  In a big group only the reply chain, replies and the same sender's run count, as in the later lane.
- **B:** in the page's first 3 or 5 chats (all chats, or only one-to-one dialogs), the newest message holding each
  question word, with no time window, and 0, 3 or 5 messages after it.

A simulation reaches at least what a build with the same gates would. Since it gained one development question, no
build was made.

### Development set (63 questions, L1)

| Arm | L1 pass | gained | lost | list (5) | latest (1) | valid messages reached | tokens, median | tokens, p90 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| main | 53 | | | 1 | 0 | 88 of 167 | 7,154 | 8,477 |
| A: replies and reply chain | 53 | 0 | 0 | 1 | 0 | 94 of 167 | 8,343 | 10,363 |
| A: + 3 before | 53 | 0 | 0 | 1 | 0 | 96 of 167 | 10,561 | 12,457 |
| A: + 5 before | 53 | 0 | 0 | 1 | 0 | 97 of 167 | 11,949 | 13,973 |
| A: + 10 before | 53 | 0 | 0 | 1 | 0 | 103 of 167 | 15,154 | 18,285 |
| A: + 20 before | 53 | 0 | 0 | 1 | 0 | 107 of 167 | 21,543 | 27,105 |
| B: 3 chats, newest only | 53 | 0 | 0 | 1 | 0 | 88 of 167 | 8,240 | 9,742 |
| B: 3 chats, 3 after | 53 | 0 | 0 | 1 | 0 | 90 of 167 | 10,824 | 13,858 |
| B: 3 dialogs, 3 after | 53 | 0 | 0 | 1 | 0 | 90 of 167 | 7,667 | 9,944 |
| B: 3 chats, 5 after | 53 | 0 | 0 | 1 | 0 | 90 of 167 | 12,056 | 16,090 |
| **A 10 before + B 3 dialogs** | **54** | 1 | 0 | 2 | 0 | 105 of 167 | 15,471 | 19,392 |
| A 20 before + B 3 dialogs | 54 | 1 | 0 | 2 | 0 | 109 of 167 | 21,964 | 28,043 |

One, any and explanation questions did not move in any arm (33 of 35, 18 of 21, 1 of 1). The cheapest arm at 54
was chosen and written down before the held-out run.

### Held-out set (17 questions, run once)

| | main | A 10 before + B 3 dialogs |
| --- | ---: | ---: |
| L1 pass | 14 of 17 | **15 of 17** |
| list (4) / latest (4) / explanations (4) | 3 / 3 / 3 | 3 / 3 / 4 |
| valid messages reached | 31 of 54 | 37 of 54 |
| questions lost | | 0 |
| tokens per page, median / p90 | 7,348 / 8,207 | 14,633 / 18,170 |

All 80, L1:

| | main | A 10 before + B 3 dialogs |
| --- | ---: | ---: |
| L1 pass | 67 of 80 | 69 of 80 |
| one (40) / any (21) | 38 / 18 | 38 / 18 |
| list (9) / latest (5) / explanations (5) | 4 / 3 / 4 | 5 / 3 / 5 |
| valid messages reached | 119 of 221 | 142 of 221 |

Main's L2 equals its L1 in both sets (dev 53, held out 14). The simulated arms were scored at L1 only, so their L2
was not computed.

**Bar: 17 of 17. Not met, nothing shipped from A or B.**

### Why they reach so little

- **Observed (development misses):** the missed answers sit dozens to hundreds of messages, and days to weeks, from
  any hit. They share no word with the question or with the hit.
  - Answers before a hit (the hit is the follow-up) are the case A reaches. They move list items, but rarely a whole
    list.
  - The development latest question's newest value sits 110 messages after the newest message that holds a question
    word, so B lands on the older value.
- **Interpretation:** neither proximity nor shared words find these answers. What would is knowing that a later
  message settles an earlier one: a fact or summary layer, not a wider page.

### newestOfSame: time and the fix

The bench store holds no documents and no mail, so this lookup never runs on the bench. It was timed with the same
SQL on a copy of a real store's documents and mail. The page has 20 anchors, spread over time. "Cold" means the
copy's pages were dropped from the cache first.

| Path | documents | before, warm | before, cold | after, warm | after, cold |
| --- | ---: | ---: | ---: | ---: | ---: |
| newer copy under the same title | 1,534 | 440 ms | 609 ms | 6 ms | 75 ms |
| the same, repeated to 46,020 | 46,020 | 7.5 s | 8.3 s (max 29 s) | 0.19 s | 2.1 s |
| last mail of the thread (unchanged) | 291,136 mails | 0.3 ms | 17 ms | | |

- **Why it was slow:** the title path read every document written after the hit, once per hit. A document's time
  and metadata sit after its body, so each read walked every body.
- **The fix:** titles are read once a search, without bodies, and only the documents under the hit's title are
  opened.
- **Checked:** on the real store's 1,534 titled documents as anchors, old and new returned the same document for
  every one, and the full pass took 64 ms instead of 17.4 s.
- **What is left:** 2.1 s cold at 46,000 documents, once per search with a titled-document hit.
- **Status:** merged in [cli-core#3987](https://github.com/WireCatLabs/cli-core/pull/3987). It ships with the next
  cli-core release.

### Page time (main, in the jail)

| | median | p90 |
| --- | ---: | ---: |
| the 80-question run | 12.8 s | 23.9 s |
| 8 development questions, cold (store copy dropped from the cache) | 50.1 s | 64.8 s |
| the same 8 at once again, warm | 21.8 s | 25.4 s |

The timed runs shared the machine with other work (load average 17 to 38). Every run also starts the jail and loads
its models, so these are upper bounds. The A and B arms were not timed, since nothing was built.

### Not measured

- A built version of either arm, or its time.
- Agent answers.
- Repeats of the held-out run (run once, by design).
- Tuning of the arms beyond the grid above.

The simulation's list of question words to skip holds 5 generic words first seen in development questions. It can
only help B, and B gained nothing alone.

## Files

- [search_bench.py](search_bench.py): the harness (`gates`, `queries`, `run`, `score`); the frozen design is its
  docstring. It imports `w4_pages.py` and `find1_measure.py` from
  [memory-real-r1/harness](../../agents/memory-real-r1/harness/) and the jail from [idea6.py](idea6.py).
- [sb_build_prefix.py](sb_build_prefix.py): the local build of wcat from cli-core and wirecat main.
- Round 3: [reach_sim.py](reach_sim.py) (the simulated arms), [reach_eval.py](reach_eval.py) (their scores on one
  set), [nos_measure.py](nos_measure.py) and [nos_equiv.mjs](nos_equiv.mjs) (newestOfSame's time, and old against
  new), [time_pages.py](time_pages.py) (page time, cold then warm).
- The answer keys, the frozen queries, every page and both reviews are private (cli-private,
  `reports/wcat-real-r1/search-bench/`).
