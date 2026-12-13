# Search lanes for a whole question: where `wcat search all` lost the answer message

Run 2026-12-10 to 2026-12-11 on the owner's real Telegram archive, the same store, questions and answer keys as
[memory-real-r1](../memory-real-r1/README.md). No agent and no model call: every number here is where a search puts
the answer message. Totals only: questions, keys, chats and per-question rows stay in the owner's private repository.

## Why it was run

In [memory-real-r1](../memory-real-r1/README.md) wcat missed answers on the owner's own questions. Before changing the
search, the owner asked for a check with no agent: for each question, run the question as written through every
search lane and see where the answer message lands. If a lane never finds it, an agent cannot read it.

**The question.** Which lane loses the answer message for a whole question typed as a sentence: the words lane, the
meaning lane, the way they are merged, or the page? And which changes bring it back without losing answers elsewhere?

**The decision it fed.** What goes into [cli-core #3918](https://github.com/WireCatLabs/cli-core/pull/3918) (merged
2026-12-13) and what is dropped. The owner's rule, set before the passes: right answers come first, fewer tokens are a
bonus and never a reason to lose answers. The page side of the same work (the per-chat fold and the page size) is on
[search-page-shape](../search-page-shape/README.md).

## Summary

- **The words lane was empty for half the questions.** With the meaning model hidden, `search all '<question>'`
  returned no message at all for 33 of 65 questions. A sentence without a listed question word was searched as "every
  word in one message". After the fix: 1 of 65.
- **The answer message in the words lane's first 100: 16 → 40 of 65.** In the first 10: 9 → 26, then 28 with
  other-alphabet spellings.
- **The merged list (words and meaning together), first 10: 45 → 47 → 48 of 65.** The first 100 stays at 58. The
  merged list was mostly the meaning lane before: the words lane gave it almost nothing to add.
- **Dropped, with numbers:** a conversation-chunk lane (first 10 fell from 47 to 41), chunks that only fill gaps (no
  answer moved), one vote per message (40), a Russian synonym dictionary (first 10 fell to 46, or nothing moved),
  spellings only for name-like words (worse on both lanes), and the per-chat fold (on
  [search-page-shape](../search-page-shape/README.md)).

## Setup

- **Data.** The owner's Telegram store copy from [memory-real-r1](../memory-real-r1/README.md): 954,242 messages in 376
  chats, January 2016 to November 2026. Read through a throwaway overlay in a bubblewrap jail with no network, or by
  sqlite with `immutable=1`. Store size and modification time were checked unchanged after every pass.
- **Questions and keys.** memory-real-r1's 65 questions whose answer is in a message, after the owner's key check. 381
  answer messages ("keys"), every one resolved to a store row. 3 of them have no text, so no words lane can find them.
- **Query.** The question exactly as the owner wrote it, one query per question. An agent runs several of its own.
- **Score.** For each question, the place of the best-placed key message. "In the first 10" = how many of the 65
  questions have a key at place 10 or better.
- **What each number is measured on:**
  - **Words lane:** `wcat search all '<question>' --only messages --json --limit 100` with the model folder hidden in
    the jail, so the meaning step is skipped and only words run. "Empty" = 0 messages returned.
  - **Merged list:** the same command with the model in place: words and meaning merged by reciprocal rank fusion
    (RRF). This is the list after the per-chat fold cut it, as every build here still had the fold, not the merged
    lane alone.
  - **Raw lanes (diagnostic):** read straight from the store. Words and stems: sqlite bm25 over the question's terms
    joined by OR, which is not wcat's own words lane. Message vectors and conversation chunks: the exact dot product
    with the build's own query vector (EmbeddingGemma, the store's local model).
- **Builds.** Local builds of wirecat with cli-core on #3918's branch, all with the per-chat fold:
  - **base**: #3918's head before this work (`13bc81d`).
  - **final**: base plus the three kept changes below (`6bbcd20`).
  - **spellings**: final plus other-alphabet spellings (`79f5cae`).
  - The dropped variants ran as local experiment builds behind switches and were removed afterwards.
- **Machine.** AMD Ryzen AI 9 HX 370, 59 GB of memory, Linux, shared with other work. Seconds are wall time per
  question and move with the machine's load.

## Results

### 1. Raw lanes, before any change

Where the store itself ranks the key, without wcat's merge and page.

| Lane | First 1 | First 10 | First 25 | First 100 |
| --- | ---: | ---: | ---: | ---: |
| Words, raw bm25 (OR) | 14 | 20 | 21 | 26 |
| Stems, raw bm25 (OR) | 13 | 25 | 32 | 40 |
| Message vectors | 25 | 45 | 51 | 57 |
| Conversation chunks, best chunk holds a key | 18 | 32 | 37 | 45 |
| Conversation chunks, any chunk holds a key | 25 | 40 | 47 | 55 |
| Any raw lane | 37 | 56 | 59 | 61 |
| **wcat's own words lane (base)** | 5 | 9 | 11 | 16 |
| **wcat's merged list (base)** | 18 | 45 | 50 | 58 |

- wcat's words lane found far less than a plain OR over the stems (16 against 40 in the first 100), and returned no
  message for 33 questions.
- So the merged list was the meaning lane: 58 in the first 100, against 57 for message vectors alone.
- For 4 questions no raw lane has a key in its first 100. Those need other words, not a ranking change.

### 2. The words lane and the merged list, base → final → spellings

| Build | Words: first 1 / 10 / 25 / 100 | Words: empty | Words: s median / max | Merged: first 1 / 10 / 25 / 100 | Merged: s median / max |
| --- | --- | ---: | --- | --- | --- |
| base | 5 / 9 / 11 / 16 | 33 | 1.5 / 15.7 | 18 / 45 / 50 / 58 | 3.7 / 22.3 |
| final | 10 / 26 / 32 / 40 | 1 | 1.1 / 7.0 | 20 / 47 / 51 / 58 | 3.3 / 9.1 |
| **spellings** | **11 / 28 / 32 / 40** | 1 | 1.2 / 6.8 | **20 / 48 / 51 / 58** | 3.6 / 14.2 |

No pass hit the search's time limit. The 14.2 s maximum of the spellings build is load: the same question timed again
next to final took 11.3 s on both builds.

**Why the words lane was empty.** `search all` searched with any-word discovery only when it read the text as a
question: a listed question word plus a question mark, or a question word at the start. 36 of 65 questions were not
read that way and fell back to every word in one message. All 33 empty questions were among them. Inside discovery,
stop words counted as terms, and a message that held one common word as typed went above the stems' bm25.

**Kept** (all in #3918):

1. Plain text of 4 or more content words is searched as a question. Empty questions 33 → 1.
2. A question's terms drop stop and function words, and the any-word lookup ranks by the stems' bm25 alone.
3. A message both lanes find gets both votes, not only the better one.
4. Other-alphabet spellings: each term's Latin or Cyrillic spelling that the store holds (`github` and `гитхаб`) is
   looked up at half a vote. A key held only such a spelling on 6 of 65 questions. Words lane first 10 26 → 28, merged
   47 → 48. 10 questions moved by 1 or 2 places on the merged list, 5 up and 5 down. The page an agent reads was
   unchanged in total.

### 3. Tried and dropped

All counted on the merged list unless said, first 1 / 10 / 25 / 100, against the build each was added to.

| Variant | Result | Against |
| --- | --- | --- |
| Conversation chunks as a third vote (each chunk mapped to its message nearest in meaning) | 18 / 41 / 50 / 57 | 20 / 47 / 51 / 58 |
| Conversation chunks that only add a message neither lane found, at half a vote | no question's place moved | 20 / 47 / 51 / 58 |
| One vote per message (the better one, as before) | 8 / 40 / 47 / 56 | 20 / 47 / 51 / 58 |
| Spellings only for words written like a name | merged 20 / 47 / 51 / 58, words 10 / 26 / 31 / 39 | merged 20 / 48 / 51 / 58, words 11 / 28 / 32 / 40 |
| Synonyms, every message holding one gets a quarter vote | 19 / 46 / 50 / 58, words first 10 26 | 20 / 48 / 51 / 58, words 28 |
| Synonyms only add messages the words missed | no key moved in the first 100 | 20 / 48 / 51 / 58 |

- **Conversation chunks as a vote.** The chunk vectors and the message vectors agree, so a meaning hit got two votes
  and buried hits that only the words found: on 5 questions a key the words lane ranked 1 to 5 fell to 17 to 99.
  Mapping a chunk to one message also loses most of its value: any chunk holds a key for 55 questions in its first
  100, the chunk's nearest message only for about 47.
- **Chunks that fill gaps.** A chunk in the first 100 held a key on 45 questions, and on all but 3 the key was already
  in words or message vectors. Nothing moved, and the page's "+N more" counts doubled, because the chunk added hits to
  folded chats.
- **Name-like spellings.** Spellings then fired on 20 of 65 questions instead of all, and some keys that only an
  ordinary word's spelling reached were lost. So every term keeps its spellings.
- **Synonyms.** A Russian synonym dictionary (YARN, CC BY-SA 4.0, 40,155 synonym sets, 0.50 MB gzipped, 0.2 s and about
  30 MB on first use). A held synonym exists for some term of 63 of 65 questions, and a key holds a synonym but not the
  term on 12. With a vote, messages that already matched and also held a common synonym climbed over the keys: 6 keys
  moved, all down. Without a vote, synonym-only messages rank under every word hit, and the words list was already full
  (100) on 63 of 65. A short keyword query never reaches discovery, so it never gets synonyms. Cost about +0.5 s median
  per search. The branch stayed local.
- **The per-chat fold.** 3 hits per chat with a `+N more` line. On the final build it hid a key on 10 questions. For 8
  of them, opening the chat's top hit with `wcat messages show` did not reach the key either. The agent test and
  the page variants that removed the fold are on [search-page-shape](../search-page-shape/README.md).

## What it showed

1. **A sentence is a question.** The words lane failed on plain sentences because they lacked a question mark or a
   listed question word. Reading 4 or more content words as a question took the empty results from 33 to 1.
2. **The words lane must rank by meaning-bearing words.** Stop words as terms and a ranking by the word as typed let
   common words win. With stems and content words only, the words lane went from 16 to 40 in the first 100.
3. **More votes from similar lanes hurt.** Conversation chunks, a vote per synonym and a second vote from the chunk
   lane all pushed down hits that only the words found. A lane that agrees with the meaning lane adds no recall here.
4. **The merged list gained less than the words lane.** First 10: words 9 → 28, merged 45 → 48. The meaning lane
   already found most of what the new words lane finds.

## What was not measured

- **The shipped #3918.** These lanes ran on builds that still had the per-chat fold. The merged #3918 has no fold and
  a 20-hit page. That build was measured on the page and with an agent on
  [search-page-shape](../search-page-shape/README.md), not with this lane check.
- **An agent.** No agent read any of these lists. One query per question, the question as written.
- **Other data.** One person's Telegram, mostly Russian. Spellings and the synonym dictionary may act differently on
  other languages.
- **The offline simulations** (`idea7_sim.py`, `idea8_sim.py`) have no fold, no person lane and no later stages. For the
  chunk vote the simulation said +1 in the first 10 where the real build lost 6. They answer "can this move a key at
  all", not "by how much".

## Scripts

All read a private working folder and print counts. None embeds a question, a name or a chat. Paths come from the
environment: `RETRIEVAL_WORK` (the private folder with `keys.json` and `builds.json`), `RETRIEVAL_STORE_HOME`,
`RETRIEVAL_AGENT_HOME`, `RETRIEVAL_NODE`, `RETRIEVAL_LAUNCHER`, and `RETRIEVAL_EMBED` for the offline scripts. Run
them with `python3 -I`; the ones that read vectors need numpy.

- [idea6.py](idea6.py): `prep` resolves the keys to store rows; `run <label>` runs one build's pass in the jail with
  [idea6_inner.py](idea6_inner.py) (one wcat command per question, a status CSV, resumable) or
  [idea6_embed.mjs](idea6_embed.mjs) (the query vector, terms and stems as the build makes them); `lanes` scores the
  raw lanes; `report` prints section 1's raw rows; `selftest` checks the page scorer on synthetic pages, including
  the one-chat layout that the first scorer missed (fixed 2026-12-13; no number on this page changed).
- [idea7_report.py](idea7_report.py): section 2, any builds side by side.
- [idea7_sim.py](idea7_sim.py), [idea8_sim.py](idea8_sim.py): offline fusions of the raw lists, used to choose which
  variants to build.
- [idea8_translit.py](idea8_translit.py): on how many questions a held other-alphabet spelling exists, and where a key
  holds only the spelling. [idea9_spellrule.py](idea9_spellrule.py): the same for the name-like rule.
- [idea8_fold.py](idea8_fold.py) with [idea8_inner.py](idea8_inner.py): for each folded key, the fold's own command and
  `messages show` of the chat's top hit.
- [idea9_terms.mjs](idea9_terms.mjs), [idea9_synonyms.py](idea9_synonyms.py): where a synonym the store holds exists,
  and where a key holds only the synonym. [idea9_moves.py](idea9_moves.py): how many questions moved up or down between
  two builds.
- [idea10_pages.py](idea10_pages.py): page passes side by side, for [search-page-shape](../search-page-shape/README.md).
- [idea7_fold.py](idea7_fold.py), [idea7_fuse.py](idea7_fuse.py): fold rules and lane fusions simulated on a build's
  saved lists. [idea9_foldcalls.py](idea9_foldcalls.py), [idea9_session.py](idea9_session.py): what the agent did
  with a fold line in the sessions (they import memory-real-r1's `find1_measure.py`). Added 2026-12-13.

`stopflags.json` (which question terms the question plan treats as stop words) and the build prefixes are made by
memory-real-r1's [harness](../memory-real-r1/harness/README.md). The runner under it is
[wcatbench](https://github.com/WireCatLabs/wcatbench).
