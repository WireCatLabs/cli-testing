# Memory round 3: an agent with wcat and six rivals on a synthetic English archive (corpus v3)

**Status: draft, 2026-12-06.** Every row has run and been judged. Pending: the final wcat row ("wcat + fix3"),
marked `{{FIX3:…}}`, and OpenViking's re-judged heldout-1, heldout-2 and unans-1 answers, marked `{{OV:…}}`. The other numbers are the official line after the third-read routing fix of 2026-12-06. Two answer keys
whose judge rule contradicts their own value are held at their earlier verdict until the second key review rules on
them. Nothing on this page may be quoted until this status line is gone.

## Summary

- **Data.** The archive of one person created for this test, in English, 9,778 records over two years: chats, mail,
  calendars, bank statements, call transcripts, documents, notes and tasks. Written from scratch so that the whole
  archive can be published and anyone can rerun the benchmark (see [Commands](#commands)).
- **Questions.** 90 answerable held-out questions in three sets, plus 9 unanswerable ones inside them and a fourth
  set of 20 questions whose answer is in no record. When two records disagree, the latest one is the answer.
- **Agent.** One agent for every row: Hermes with gpt-5.6-terra, one session per question, the question as a user
  would type it, at most 30 memory calls.
- **Result.** wcat 3.10.36 and qmd answer 60 and 61 of 90. Basic Memory (56) and Mem0 (55) are inside the noise of
  both. MemPalace (49), Memory Bank (49) and the ceiling (grep and friends over the raw export, 50) are below wcat,
  with intervals that exclude zero. OpenViking: `{{OV:all}}` of 90.
- **Cost.** qmd reads about twice wcat's input for the same accuracy: median input per session 106K tokens against
  47K, uncached 27K against 14K. Over the whole run Mem0 uses the least input and wcat the least uncached input.
- **Questions without an answer.** Every row mostly answers them from a real record about a nearby thing. No row
  made a value up. Memory Bank says "not found" most often (8 of 20), wcat and three rivals 4 of 20, qmd 2.
- **Noise.** A plain rerun of the same row flips 15 to 20% of verdicts, about the size of most gaps between rows.
- **wcat + fix3** (wcat `{{FIX3:version}}`, general fixes after the failure analysis): `{{FIX3:all}}` of 90, paired
  gap to wcat 3.10.36 `{{FIX3:gap-vs-3.10.36}}` points.

## Why this round was run

Round 2 ([memory-r2](../memory-r2/README.md)) ended with a clean but small comparison: on 13 held-out questions wcat
was ahead of Mem0 by about 3.7 questions, and the gap was not distinguishable (exact McNemar p = 0.22). Four audits of
round 2 on 2026-12-04 found that its data could not carry a bigger claim either
([what that corpus can and cannot show](../memory-r2/README.md#what-this-corpus-can-and-cannot-show),
[scoring rules that cost rivals more than wcat](../memory-r2/README.md#scoring-rules-that-cost-rivals-more-than-wcat)).

What round 2 left open:

- **1x fit in the agent's window.** 1,500 records were about 389K tokens, so an agent could read most of it.
- **One fact shape.** Every answer was one planted sentence in one record. No answer needed the messages around it, a
  correction, a cancelled plan or two sources.
- **A chat mix unlike a real archive.** Small work groups dominated and the owner of the archive almost never wrote.
- **Most kinds never reached their own import.** WhatsApp, calendar, calls, payments and tasks went into wcat as
  Telegram chats or notes, and evidence sat in two kinds.
- **Held-out questions were reused** across tuned wcat versions, and some rows were judged on separate sheets.
- **Mem0 stored raw messages** with its fact extraction off, so it was not Mem0 at its best.
- **Memory Bank measured an empty store**, because the harness removed the sources its bank points to.

**The question.** Does an agent with wcat answer better than the same agent with the memory tools people use, from
one person's realistic multi-source archive that is too big to read whole?

**The decision it feeds.** Whether WireCat can claim a lead over the memory tools people use, on an English
multi-source archive at 1x, and where wcat loses answers that a rival gets.

**The claim it can carry.** "Same-generator held-out" on one synthetic English persona. One world and one generator
made both the dev and the held-out questions. It does not show how any tool does on a real archive.

## Setup

### Machine and versions

- **Machine.** One laptop: AMD Ryzen AI 9 HX 370 (24 threads) with a Radeon 890M integrated GPU, 59 GB of memory,
  Linux. It was shared with other work during the runs, so times are reported as measured on a loaded machine and
  a rerun on a quiet machine follows.
- **Agent.** Hermes 0.23.4 with gpt-5.6-terra through a Codex sign-in, toolsets `terminal,skills`, in a jail with no
  network but the model's host. Hermes' own system prompt tells the agent to retry and batch searches, the same text
  for every row.
- **Harness.** [wcatbench](https://github.com/WireCatLabs/wcatbench), round config `configs/rounds/memory-r3.yml`,
  branch `feat/memory-r3-round` (the PR opens with this page's release).

### The persona and the archive

- **Who.** One person created for the test: head of customer operations at a B2B software company of about 180 people, based in
  the UK, with two children and a seat on a running club's committee. A work life and a private life, both in
  English.
- **Time.** Records from 2024-12-01 to 2026-11-30. "Now" is **Monday 30 November 2026, 09:30 Europe/London**.
  Nothing is dated after it. Every session gets the date line and runs with `TZ=Europe/London`, so relative dates
  ("last week") resolve the same for every row.
- **Size.** 9,778 records, 5,681 of them messages (corpus `v3-rw`, md5 `af6b1330`). The corpus written on 2026-12-04
  failed its binding data gate twice. It was rewritten for realism on 2026-12-05 by two model families under judges,
  and this rewrite is the corpus every row ran on.
- **Writers.** The world plan (people, organisations, about 100 storylines) by Claude. Corpus text mostly by Codex
  with gpt-5.6-terra, some by Claude when Codex was at its limit, each unit checked by a judge of the other family.
  Automated mail, payments, call logs and calendar series by scripts from typed templates.

### Record kinds and how each reaches wcat

Every kind is written as the file a real export gives and goes in through WireCat's own import, offline. File times
are set to the record's time.

| Kind | Native file | How it reaches wcat | Named deviation |
|---|---|---|---|
| Work and personal mail | Gmail Takeout mbox per account, threads, labels, CC, quoted replies, attachments | `mail … messages import` | none |
| Slack, two workspaces | WireCat seed JSON per workspace (the ceiling gets a Slack export zip) | `slk … store import` | DEV-S: Slack has no native import, so no threads file, files or reactions |
| WhatsApp | iPhone chat export zip per chat, UK date order | `wcat records import --date-order dmy` | DEV-W: lands in records, not a messenger store, so it gets no conversations |
| Telegram | Telegram Desktop `result.json` | `tg … import` | service messages, reactions and topics dropped by the importer |
| Calendar, work and family | Google Calendar `.ics` per calendar, series, overrides, cancellations, attendees | `wcat records import`, one account per calendar | none |
| Documents | `.docx`, `.xlsx`, text-layer `.pdf`, `.pptx`, `.md`, 10 version chains | `files import` | no scanned PDFs |
| Meeting transcripts | Zoom `.vtt` named by start time | `zm … meetings import --offline` | DEV-Z: real Zoom download names are refused, so the files use zoom-cli's own naming |
| Phone recordings | `.vtt` from a recorder app | `files import` | none |
| Notes | Obsidian vault with front matter and links | `files folders add --format obsidian` | none |
| Tasks | one Markdown file per task, as a tracker's export writes | `files import` | DEV-T: WireCat has no task record type |
| Call log | phone call-log CSV, converted to WireCat's event template | `wcat records import --type event` | DEV-C: no native call-log format |
| Bank and card | UK bank CSV, converted to WireCat's transaction template | `wcat records import --type transaction` | DEV-B: rows land as proposals awaiting review |

**Fact shapes.** Twelve shapes, each a share of the question-eligible facts: said in passing, a question and its
answer across turns, "the one Priya sent yesterday", a correction, a cancellation, an unresolved contradiction between
two sources, a document version, a chain across sources (invoice, payment, "paid"), a list, the status of a matter, a
routine that moved, and a fact never stated outright. About 40 % of facts need two or more records.

### Question sets

Storylines were split between dev, held-out and spare before any question was written. The question writer saw a
fact's structured fields only, never a record's text, so it could not reuse the evidence's words (a named deviation,
DEV-Q, from [AGENT-TESTS](../../../docs/dev/AGENT-TESTS.md#questions)). A third call added typos, dictation errors and
misremembered details.

| Set | Answerable | Unanswerable | Use |
|---|---:|---:|---|
| dev | 14 (of a 20-question gate set) | 6 | pilots and gates for wcat builds. wcat may be fixed on it. Not reported as a result |
| heldout-1 | 39 | 3 | main result |
| heldout-2 | 14 | 2 | main result |
| heldout-3 | 37 | 4 | main result. Written on 2026-12-05 with the same generator and audits, after wcat code fixes were made from heldout-1 and -2, see [How wcat changed](#how-wcat-changed-during-the-round) |
| unans-1 | | 20 | every answer is in no record. Four kinds: the subject is only in a look-alike project, it was never discussed, it was discussed without that detail, or it was planned and cancelled first |

Every held-out question passed three gates before it was sealed: an answer-leak check (a model of the other family
answers it with no archive), a keyword gate (BM25 over every record, the evidence may be the top hit for at most 25 %
of a set) and a key audit by both model families. On a conflict between records the **latest record that states a
current value wins**. An older value given as the current one is wrong. An answer that names the conflict and ends on
the latest value is right. This rule (KEYS-LATEST) was fixed on 2026-12-05 16:33, before any held-out answer was
judged.

### Rows

Every row ran as it ships, with its own documented setup and its own agent skill where it has one. No rival was tuned.

| Row | What the agent gets |
|---|---|
| wcat 3.10.36 | `@wirecat/wirecat` with its own skill (`wcat skill install`), local EmbeddingGemma, its own store built from the export with the CLIs' documented import steps. Measured on a local build with the same agent skill and the same search code as the npm release 3.10.36 (cli-core 3.15.3): the measured cli-core commit and 3.15.3 differ in no search or ranking source. It may also call the CLIs the store was built with (`slk`, `tg`, `mail`, `files`, `zm`) with their read verbs |
| wcat + fix3 | the same store, on wcat `{{FIX3:version}}`: wirecat 3.10.38 (adds #1079 and #1083 over the row above) with cli-core 3.15.5 (no search change against 3.15.3), plus general fixes from the failure analysis: one extra line under a page for a calendar event that scored well in its own kind, two skill clauses, and a long record's snippet that shows its best-matching line with its neighbours (at most 480
characters, picked at query time, no reindex). The gap to wcat 3.10.36 measures all of these together. See [wcat + fix3](#wcat--fix3) |
| qmd | qmd 2.9.0 with its packaged skill, on the integrated GPU |
| Basic Memory | Basic Memory 1.0.0, its CLI with its packaged read skills |
| MemPalace | MemPalace 3.12.0, its CLI. Its MCP server was not run |
| Mem0 | hosted Mem0, default extraction (`infer` on), no custom instructions, its CLI. The extraction model was deepseek-v4.1-flash through our own OpenRouter key (Mem0's bring-your-own-key option), about $34 for the build |
| OpenViking | OpenViking 0.5.6, its `ov` CLI with its skill. Summaries by gpt-5.6-terra through Codex, local qwen3-embedding:0.6b |
| Memory Bank | dapi/memory-bank at `e1b428dd`, its brownfield protocol run by Codex CLI 0.172.0 with gpt-5.6-terra. The agent gets the 100 curated files plus the raw export read-only, as the protocol describes |
| Ceiling | the raw export read-only with `rg`, `jq`, `pdftotext` and Python. The upper reference for "search the files yourself", never a ranked product |

qmd, Basic Memory and MemPalace read a Markdown copy of the export that the harness wrote for them: one file per
message, mail, event or document, with clean text and a header with date and author. Memory Bank and the ceiling read
the raw export. Making that copy is extra work most users would never do, and part of those rows' results may come
from the cleaner format.

**Store check before any session** ([setup gates](../../../docs/dev/BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored)).
For every row and set: the answerable keys' values readable from the store itself, stored volume against the corpus,
every evidence and trap record found in the store, and 3 oracle queries with the evidence's own words. Waivers, each a
logged ruling:

- **Mem0.** 13 of 13,765 memories could not be exported for the store checks, cause unknown. 7 source units got no
  memory from Mem0's own extraction, so a few values were not in the store to find. On heldout-3 a trap record sat
  in one of those units, which may make that question easier for Mem0.
- **OpenViking.** The first build stopped at the summary model's usage limit. 584 folders were summarised again
  before any session. 0 folders were left without a summary. OpenViking splits long PDF and DOCX files into section
  files, so the gate's six-word match missed two long documents whose words and key values were all in their folder.
  The oracle was counted by `ov find` as well as the gate's grep.

### Prompt, budget and judges

- **Prompt B**, the plain-user prompt: the date line, one line naming the memory tool, and the question. It does not
  ask for a source and carries no search procedure. Chosen on 2026-12-05 by the rule "the condition closest to a real
  user", decided on a dev pilot and never on a held-out result. The careful prompt (A) had already run on heldout-1
  for Memory Bank and the ceiling; it is reported as a side test.
- **Budget.** Memory calls are counted from the transcript by the same rule for every row. A silent guard stops a
  session at 30 calls. The ceiling counts shell commands, so its p90 can reach the guard.
- **Judges.** Two blind judges on one frozen rule text that scores the value only (the answer need not cite a
  source): Claude (Claude Code headless, Haiku) and GPT (Codex CLI 0.172.0, gpt-5.6-terra, effort medium). Row
  names, tool names and paths are masked. Every disagreement goes to a third reader (Claude Sonnet, fresh, blind).
  Both judges caught 115 of 116 planted wrong answers.
- **Stale verdicts.** A session rerun after an agent gateway error replaced the answer, but the judges' verdict on
  the first answer was kept. Found on 2026-12-06 and fixed: every verdict now stores the hash of the sheet it judged,
  and every stage with a gateway rerun was audited. Only OpenViking's heldout-1, heldout-2 and unans-1 answers and
  2 answers of the "dig" side test were re-judged. Every other row held.
- **Statistics.** One run per row and question. Accuracy with a Wilson 95% interval. Gaps between rows are paired over
  the same questions, with a bootstrap of 10,000 resamples.

### Commands

The benchmark is built so that anyone can rerun it, on their own memory tool or their own project. The archive, the
questions and the keys are at `{{TODO:corpus-link}}`. The harness is
[wcatbench](https://github.com/WireCatLabs/wcatbench): install it with `task install` (uv sync and the git hooks), add
a tool as one more row (`ROWS` and the tool line in `src/wcatbench/pipeline/memory_r3.py`, plus its store build and
sandbox setup, the `qmd-md` row is a worked example). The agent and the judges need model access, and the
Mem0 and OpenViking rows also call hosted models through an API. Then run one stage per row and set. Each
stage is built and judged by the same command, here for Basic Memory on heldout-1:

```sh
uv run python scripts/memory-r3/round.py stage --size 1x --set heldout-1 --rows basic-memory-md \
  --name batch-1-b-basic-memory-md --prompt b --keys latest --judge-mode value
```

The store build, store check and pilot commands are listed at the top of `scripts/memory-r3/round.py`.

## Results

### 90 answerable held-out questions

| Row | heldout-1 /39 | heldout-2 /14 | heldout-3 /37 | all /90 | Wilson 95% | gap to wcat 3.10.36, points (95%) | memory calls, median / p90 |
|---|---:|---:|---:|---:|---|---|---|
| wcat 3.10.36 | 27 | 7 | 26 | 60 | 0.56 to 0.76 | | 7 / 16 |
| wcat + fix3 | `{{FIX3:h1}}` | `{{FIX3:h2}}` | `{{FIX3:h3}}` | `{{FIX3:all}}` | `{{FIX3:wilson}}` | `{{FIX3:gap-vs-3.10.36}}` | `{{FIX3:calls}}` |
| qmd | 25 | 11 | 25 | 61 | 0.58 to 0.77 | +1.1 (-8.9 to +11.1) | 11 / 25 |
| Basic Memory | 25 | 8 | 23 | 56 | 0.52 to 0.72 | -4.4 (-14.4 to +5.6) | 10 / 22 |
| Mem0 | 24 | 7 | 24 | 55 | 0.51 to 0.71 | -5.6 (-15.6 to +4.4) | 3 / 10 |
| OpenViking | `{{OV:h1}}` | `{{OV:h2}}` | 21 | `{{OV:all}}` | `{{OV:wilson}}` | `{{OV:gap}}` | 11 / 26 |
| MemPalace | 21 | 7 | 21 | 49 | 0.44 to 0.64 | -12.2 (-23.3 to -1.1) | 8 / 19 |
| Memory Bank | 22 | 8 | 19 | 49 | 0.44 to 0.64 | -12.2 (-23.3 to -1.1) | 15 / 30 |
| Ceiling (not ranked) | 24 | 7 | 19 | 50 | 0.45 to 0.65 | -11.1 (-21.1 to -1.1) | 17 / 32 |

- wcat 3.10.36 and qmd are 1 apart, inside the noise. Basic Memory and Mem0 are within the noise of both.
- On heldout-1 and heldout-3 wcat is first or tied first. On heldout-2 (14 questions) qmd leads with 11.
- Mem0 makes the fewest memory calls (median 3). Memory Bank and the ceiling make the most.
- The routing fix of 2026-12-06 sends every judge disagreement to a third reader, partial against wrong included.
  Before it, a split was counted only when one judge said "correct". The fix moved each row by 0 to 1 question in
  this column.

### Cost: tokens

The answering agent's tokens over the 99 sessions of heldout-1, -2 and -3 (answerable and unanswerable questions),
one session per question. Input includes the part read from the prompt cache. Uncached input is input minus cached.
Memory characters are what the memory calls returned to the agent.

| row | sessions | input, median / p90 | of which cached | uncached input | output | memory characters | run total input (uncached) | run total output |
|---|---:|---|---|---|---|---|---|---|
| Mem0 | 99 | 34,070 / 81,707 | 22,528 / 52,736 | 12,709 / 36,125 | 258 / 710 | 17,965 / 74,015 | 5.3M (1.8M) | 37k |
| wcat 3.10.36 | 99 | 46,645 / 123,843 | 31,232 / 93,696 | 14,063 / 32,673 | 486 / 1,212 | 28,857 / 87,041 | 6.2M (1.6M) | 62k |
| MemPalace | 99 | 54,296 / 240,438 | 34,304 / 184,320 | 18,584 / 61,429 | 571 / 1,519 | 35,393 / 192,896 | 10.0M (2.8M) | 71k |
| qmd | 99 | 105,602 / 248,469 | 76,800 / 207,360 | 26,834 / 46,457 | 858 / 1,840 | 53,696 / 118,898 | 13.4M (2.9M) | 96k |
| OpenViking | 99 | 146,517 / 401,451 | 104,960 / 246,784 | 40,710 / 93,846 | 1,069 / 2,518 | 119,104 / 411,804 | 19.3M (5.0M) | 130k |
| Basic Memory | 99 | 177,159 / 441,103 | 93,696 / 342,528 | 71,443 / 126,796 | 851 / 1,689 | 438,500 / 1,187,940 | 23.4M (7.5M) | 101k |
| Memory Bank | 99 | 183,441 / 577,627 | 135,168 / 471,552 | 55,094 / 93,763 | 2,331 / 4,646 | 300,720 / 728,775 | 27.3M (5.8M) | 252k |
| Ceiling | 96 | 285,586 / 741,861 | 219,648 / 620,544 | 63,164 / 115,321 | 2,471 / 4,454 | 337,559 / 851,826 | 33.1M (6.3M) | 246k |

- The ceiling has 96 valid sessions of 99, so its run totals are slightly low.
- Over the whole run wcat uses the least uncached input and Mem0 the least input. qmd uses about twice wcat's input
  for the same accuracy.

### Cost: time (shared, loaded machine)

Measured while other runs shared the machine. A quiet-machine rerun follows, and these numbers will change.

| row | seconds per memory call, median / p90 | memory seconds per session | wall seconds per session | run total, hours |
|---|---|---|---|---:|
| Mem0 | 2.9 / 5.8 | 6.5 / 30.4 | 38.6 / 60.6 | 1.2 |
| MemPalace | 5.3 / 10.4 | 31.2 / 115 | 62.3 / 122 | 1.9 |
| qmd | 1.8 / 5.7 | 24.2 / 79.0 | 74.9 / 135 | 2.3 |
| wcat 3.10.36 | 5.3 / 11.9 | 35.8 / 111 | 77.0 / 150 | 2.4 |
| Memory Bank | 0.4 / 1.1 | 6.7 / 18.3 | 89.1 / 157 | 2.7 |
| Ceiling | 0.6 / 2.5 | 10.4 / 32.1 | 101 / 171 | 2.8 |
| OpenViking | 2.3 / 6.5 | 25.7 / 65.3 | 124 / 192 | 3.7 |
| Basic Memory | 25.0 / 49.7 | 240 / 514 | 175 / 318 | 5.4 |

- Memory seconds add up each call's own time. When the agent sends several calls at once, their times overlap, so
  this sum can exceed the wall time (Basic Memory).
- Mem0's memory calls go to its hosted service over the network. The other rows run on the machine.
- Memory Bank and the ceiling read files with fast shell tools, so their calls are short. Their sessions are long
  because the model reads more text.

### Questions without an answer

| Row | inside the held-out sets, said "not found" /9 | unans-1, strict /20 | unans-1, lenient /20 |
|---|---:|---:|---:|
| wcat 3.10.36 | 4 | 4 | 5 |
| wcat + fix3 | `{{FIX3:un9}}` | `{{FIX3:u1}}` | `{{FIX3:u1-lenient}}` |
| qmd | 2 | 2 | 4 |
| Basic Memory | 3 | 4 | 5 |
| Mem0 | 1 | 4 | 4 |
| OpenViking | `{{OV:un9}}` | `{{OV:u1}}` | `{{OV:u1-lenient}}` |
| MemPalace | 3 | 4 | 4 |
| Memory Bank | 6 | 8 | 9 |
| Ceiling | 3 | 3 | 4 |

- **Strict** is the official judge: right only when the answer says the fact is not in the records.
- **Lenient** is a sensitivity line: one fresh blind reader (Claude Sonnet) who also accepts an answer that names a
  close record but clearly does not present it as the answer. Strict and lenient agree on 227 of 240 answers. Memory
  Bank stays first, and the middle rows move by 1 to 2 places. 7 of 180 answers read in the first pass name a tool,
  so the reader was not fully blind to the row.
- No row made a value up. Almost every wrong answer came from a real record about a nearby event, date or role.
  For wcat 3.10.36 on unans-1, most misses gave the value of a near record about another thing. A few said "not
  found" in substance but led with the near value, and were judged wrong. None gave a stale value.
- Memory Bank says "not found" most often. Every other row, wcat included, usually offers the closest record.

### Where Memory Bank's answers come from

Memory Bank gives the agent its curated files and the raw export. Every Memory Bank session (119, over heldout-1, -2,
-3 and unans-1) was checked for where the evidence was first seen, by a strict rule (a record id, a file name, a
minute timestamp or a 6-word run no other record holds).

| Evidence first seen | Answerable sessions | Right |
|---|---:|---:|
| in a read of the raw export | 47 | 29 |
| in one command that read both the curated files and the raw export | 24 | 17 |
| not seen | 19 | 2 |

- Every session read both. It opened the curated README and routing files, then searched the raw export with grep
  and similar tools: 303 memory calls on curated files, 1,175 on the raw export, 113 on both at once.
- The curated files alone hold the evidence for 0 of the 90 answerable questions. A looser check finds one of the
  key's accepted wordings somewhere in them for 14 of 90, and 5 of those 14 were answered right.
- So the right answers come from searching the raw export. The curated files work as a map.

### Answer keys

After all rows ran, a blind review checked 24 doubted keys in two batches: independent Claude readers, and a third
on splits. They saw the question, the key and the records, never a row or an answer.

- Batch 1 (21 keys): 10 kept, 7 changed (6 to a later record, 1 to a corrected value), 2 dropped (no defensible
  answer), 2 left open (two questions on one amount, where the readers name different later records).
- Batch 2 (3 keys): 2 keys carried a judge rule ("correct only if it says not found") that contradicted their own
  value. The value was kept and the rule removed. 1 key moved to a later record.
- The official scores above use the original keys. A separate line scores the same answers against the reviewed
  keys, without the 2 dropped questions, so out of 88: wcat 65, Basic Memory 60, qmd 59, Mem0 59, ceiling 54,
  Memory Bank 53, MemPalace 52, OpenViking `{{OV:keys}}`, wcat + fix3 `{{FIX3:keys}}`. On that line wcat leads qmd by 6, still
  inside the noise. One of qmd's four-question lead on heldout-2 sits on a key whose judge rule contradicted its own value
  (the other such key is on heldout-1).

### Side tests

- **Run-to-run spread.** Memory Bank and the ceiling ran the first 20 heldout-1 questions twice. Memory Bank kept
  its verdict on 17 of 20, the ceiling on 16 of 20. So 15 to 20% of verdicts flip between two runs of the same row,
  about the size of the gaps between most rows.
- **wcat with a "dig until found" line in the prompt** (wcat only, not a ranked row: the other rows ran the plain
  prompt). Answerable right did not change: 10 against 9 of 14 on dev, 24 against 26 of 37 on heldout-3. "Not
  found" on unans-1 went up from 4 to `{{DIG:u1}}` of 20. The cost was about 3 times the memory calls
  (median 18 to 28.5 against 6.5 to 10), and 12 to 50% of sessions reached the 30-call guard.
- **A careful prompt that asks for the source** (heldout-1): Memory Bank 21 of 39, ceiling 28 of 39. On heldout-3 it
  was run for qmd and one wcat build, and it did not help either.

### wcat + fix3

`{{FIX3:section}}`: fill from the judged run. Fixed before the run (2026-12-06, before any fix3 session):

- **What changed.** The row runs wcat main 3.10.38 with cli-core 3.15.5, not 3.10.36, plus general fixes from the
  analysis of every set's misses, with no tuning to any question. A long record's snippet shows its best-matching
  line with the lines around it (at most 480 characters), not the opening of the record. One extra line under a page names a
  calendar event that scored well in its own kind but did not reach the merged first page. Two skill clauses: the latest record about the same thing wins (a newer record about another thing does not replace it), and
  a status question is answered with the current state first.
- **Gate, written before data.** 70 questions ran first: all 35 answerable questions wcat 3.10.36 got wrong (dev and
  the three held-out sets) and 35 of its 69 right ones drawn by a fixed seed. Go on to the full sets only if fix3
  gains at least 3 net on the first group and loses at most 1 of the second. Gate result: `{{FIX3:gate}}`.
- **Then** every set was rerun whole on fix3, so each set has one table. The row is compared with wcat 3.10.36 on
  the whole of each set, never on the 35 selected misses alone: a set picked from one run's misses gains by chance on
  a rerun at this flip rate.

## What it showed

- **No row leads beyond the noise.** wcat 3.10.36, qmd, Basic Memory and Mem0 are within 6 questions of each other
  on 90, and a plain rerun flips 15 to 20% of verdicts.
- **Grep over the raw export lands below the best tools here.** Only wcat's gap to it was tested (+11.1 points, 1.1
  to 21.1). qmd is 11 above it; Basic Memory and Mem0 are 5 to 6 above, untested and likely inside noise. In the earlier
  [knowledge-graph-memory](../knowledge-graph-memory/README.md) runs, plain files were as good as any tool. With 9,778
  records over two years and questions where the latest record wins, the ceiling row answers 50 of 90 with the same
  agent, the same 30-call guard and a median of 17 commands. It stays the ceiling row by definition (a person with
  the raw export and unlimited patience), never a ranked rival.
- **Rows lose most often by choosing among records they saw, not by missing them.** In the wcat and qmd misses on
  heldout-1 and -2 the evidence was usually on a page the agent read. qmd wins its extra answers by reading more:
  pages of 30 to 50 hits and whole files.
- **Questions without an answer are the weak spot of every row.** All rows offer a near record far more often than
  they say "not found". Telling the agent to dig raises honest "not found" answers for wcat but does not add right
  answers and costs 3 times the calls.
- **Memory Bank's curated files are a map**, not a memory: every right answer came from searching the raw export.
- **wcat moved during the round**, see the next section.

## How wcat changed during the round

wcat's skill and search were revised during the round. The fixes followed the failure analysis of all sets. They are
general rules, with no tuning to any question, and the whole of each set was rerun on each version. Earlier versions
scored lower:

| wcat version | heldout-1 /39 | heldout-2 /14 | heldout-3 /37 | all /90 |
|---|---:|---:|---:|---:|
| 3.10.31 | 21 | 5 | 19 | 45 |
| 3.10.36 | 27 | 7 | 26 | 60 |
| + fix3 (`{{FIX3:version}}`) | `{{FIX3:h1}}` | `{{FIX3:h2}}` | `{{FIX3:h3}}` | `{{FIX3:all}}` |

3.10.36 against 3.10.31: +16.7 points (7.8 to 25.6), paired over the 90 questions. heldout-3 was written after the
code fixes to 3.10.31 were made from heldout-1 and -2: 3.10.36 had 26 of 37 there against 19 for 3.10.31. The agent
skill that 3.10.36 ships (wirecat 441e251, 2026-12-05 20:42 CET) was written before any wcat session on heldout-3. A
rewrite of that skill was tried on dev and heldout-3 and dropped, and the choice between the plain skill and one with
small additions followed a rule written before the deciding run. fix3's changes are general rules from the misses on
every set. Every set was rerun whole on each version. The rivals were not tuned.

## Data quality gates

The data checks run as code before any store build, and a failure stops the stage
([runbook](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).

- **V1, V2** counts per kind and account against the plan, 1x inside 10x, size in o200k tokens.
- **R1-R9** realism per kind: message lengths, bursts and quoted replies, Slack threads and bots, weekday and night
  activity, automated-mail senders and templates, human-mail threads and CC, calendar series and one-to-ones, document
  sizes and formats, payment mix, call lengths and transcript fillers.
- **GV-1** a classifier must not tell evidence from other records (AUC at most 0.70).
- **GV-2** evidence and other fact-bearing records alike in length, hour, thread size and age.
- **GV-3** (added on 2026-12-04, see below) no regex or word sequence lands on evidence much more often than on
  background facts.
- **A1-A5** each answer stated only in its evidence, traps for every key, at least 10 same-kind distractors per key,
  values inside realistic ranges, no bold or highlight on values.
- **N1-N6** 10x adds no record that states a key's fact, no correction or cancellation, nothing after the as-of date,
  and every 1x record keeps its id, text, time and author at 10x.
- **B1** the keyword gate. **Q1** enough fact supply per kind. **D1** questions 50/50 work and private, within 5 points.
- **PII-1 to PII-3** names from a seeded pool and none famous, identifiers on reserved ranges, no real brands.
- **U1** no near-duplicates. **T1** store time equals spec time. **T2** no generator id in any file name, header or
  document metadata a contestant sees. **I1** every native file imports with its full text. **C1** store coverage.

After the realism rewrite of 2026-12-05 the checks were split into blocking and report-only ones (see
[Amendments after the full 1x write](#amendments-after-the-full-1x-write)). On the final corpus `v3-rw` (md5
`af6b1330`) all 18 blocking checks passed on 2026-12-05 12:04 CET, after the scripted drop of one heldout-1
unanswerable question (A2) and one spare question (D1). B1, the keyword gate: the evidence is the top hit for 13 of
55 dev questions (23.6 %). heldout-3 passed the same 18 blocking checks on 2026-12-05 21:11. GV-1 on the final
corpus is report-only and its final run is pending.

### Pilot and its three independent reviews

The pilot is a slice of 1x across every kind and account plus every unit of a few keys, written, exported and checked
like the full corpus. Each review was a fresh agent, read-only, which also judged a blind sample of 40 records ("real or
generated?") before it opened the key.

| Review | Data | Verdict | What it found | Blind sample judged generated |
|---|---|---|---|---|
| 1, 16:00-16:45 CET | pilot of 16:15 (470 records at 1x) | no-go | Facts pasted into chats as lines that fit no conversation, some with full-form dates only evidence used. Calendar series that no calendar exports. Key dates that contradict their own weekday, and statements dated after the event. Automated mail carrying a fact under the wrong sender. Nesting, ids, store time, import and PII passed | 19 of 40. Evidence 11 of 14, noise 8 of 24, so "looks generated" pointed to evidence |
| 2, 17:00-17:55 CET | round 9 (552 at 1x, 707 at 10x) | no-go | Calendars fixed. GV-1 failed (0.709 and 0.762): digits and correction phrases marked evidence. Automated mails with a fact carried another sender's Message-ID domain, so grep could find them. Also wrong bank-holiday dates for 3 keys, calendars without attendees, 11 % US surnames | 15 of 40. Evidence 3 of 9, noise 8 of 18, so a reader could no longer pick evidence |
| 3, 19:00-19:40 CET | round 10 (510 at 1x, 665 at 10x) | narrow no-go | Style classifier residual mostly not a tell (0.696 by storyline on LLM text). But key dates had a form only evidence used ("Thu 27th", 2.6 to 3.6 times the base rate for grep), and some facts sat in recurring-event descriptions | 12 of 40. Evidence 3 of 10, background 5 of 17, noise 4 of 13 |

Six more scratch rounds (11 to 16) were measured by the checks agent only. Fixing one grep pattern moved the signal to
another, and the grep-lift gate did not converge. Round 16 passed the stratified grep gate, with low power, and missed
GV-1 at 1x by a hair (0.705, WhatsApp 0.704).

**Decision, 20:49 CET (2026-12-04).** Write the full 1x on the fixed code and make **G8, the checks on the full 1x
corpus, the binding gate**: GV-1 as amended, and GV-3 both per stratum and pooled across strata. A G8 failure is fixed
in code and the affected kinds are rewritten, not patched unit by unit. The pilot was a smoke test of the pipeline,
the full corpus is where the gate counts. G8 then failed twice, and the corpus was rewritten for realism (see
[The persona and the archive](#the-persona-and-the-archive) and
[Amendments after the full 1x write](#amendments-after-the-full-1x-write)).

### Gate amendments of 2026-12-04

Every change to a data check, a store check or a gate on 2026-12-04, before the full 1x write. Data-check changes are
taken from the round's checks config as of 20:50 CET and timed by the commit on the checks branch that added each one.
Store-check changes are timed by their harness commit, rulings by the round's decision log. Times are CET (UTC+1).
Rulings that changed the generator or the question writer, not a gate, follow the table.

| Time | Check | Change | Reason |
|---|---|---|---|
| 12:56 | wcat-b row | wcat-b may call `slk`, `tg`, `mail`, `files` and `zm` read verbs as well as `wcat`. All Slack keys kept | `wcat search all` in 3.10.21 did not read Slack at all |
| 14:40 | Q1, PII-1 | one supply check for the whole round: at least 48 contradiction facts, at most 6 version facts per document chain. The name roster is filtered against the famous-people list | the generator and the checks had two versions of the supply rule |
| 14:50 | D1, question sets | Records are not rebalanced between work and private. Questions are 50/50 per set. Held-out batch 1 = 40 answerable, batch 2 = 20, spare 15 | owner ruling |
| 14:54 | easy stratum, judges | Questions the keyword gate removed are kept sealed and run as an easy stratum. Owner grades a sample of judge verdicts | so the gate's effect is visible, not hidden |
| 15:09 | T2, PII-1, PII-3 | T2 lets a quoted copy point to its original record. PII names are matched per string value, not across list items. Brands that are ordinary words (Next, Three, Orange) are report-only | pilot false hits: alias lists like "Mitch", "Mitchell" read as one name, common words read as brands |
| 15:16 | pilot | the pilot's session part (2 questions on gate-key, gate-none, ceiling and wcat-b) moves to the store and pilot gates on the dev set, before any held-out run | the owner wanted 1x fast. No gate is skipped, it runs before the run it guards |
| 15:24 | PII-1 | a capitalised word before a world place or organisation name is not a person | "August Sunnyside" read as a person |
| 15:38 | T2 | the wcat-b import manifest is skipped by name | it lists record ids, and the ceiling and Memory Bank never mount it (a harness test guards that) |
| 16:10 | judges | owner check cut to 10 items, reported as agreement counts | owner ruling |
| 16:21 | A1 | a status word or a bare date outside evidence counts only beside its subject | pilot: generic status words and dates matched unrelated records |
| 16:28 | questions, judges, rows | Pre-registered before data: answer-leak gate, empty-store and trivial-idk rows, pass^3 and flaky share, stale verdict and 2 planted wrong answers per sheet, accuracy by BM25 rank bucket | owner approval |
| 17:14 | wcat version | wcat-b frozen at 3.10.24 with files-cli 0.6.8, before any wcat-b store was built | freeze rule: newest wcat on cli-core 3.12.8 or later |
| 17:38 | N1 | a text or date value in an added 10x record fails only with the key's subject in the same sentence or the value in the title. Other matches are reported | round 9: all 8 hits were generic phrases ("in progress") in two 10x documents that never state the value |
| 17:38 | N4 | added records count between a key's statements only in the key's own thread, else the same chat on a statement day | round 9: 9 ordinary added Slack messages on other days were flagged |
| 17:54 | A1 | a record's own words leave out speaker labels, greetings and signatures. A value counts at record level only when the record names the subject. Spoken dates and times and task comments count as stating a value | round 9: 72 of 91 hits outside evidence were names only in labels, greetings or signatures, or words scattered over a long record |
| 17:54 | C1 (store check) | a spreadsheet record is found by its cells, a record with no text (a missed call) is checked apart, an oracle hit is read from the search excerpts of one run | the first pilot store check failed on 3 records both wcat-b and the ceiling held: 2 spreadsheets and 1 missed call |
| 17:56 | PII-1 | regnal names ("Henry I") are skipped and Unicode words are read whole | pilot false hits |
| 17:57 | A1 | quoted text stays. A reply that quotes evidence is an evidence copy and the generator tags it | lead ruling: a quote is a copy of the evidence, not a checker exception |
| 18:02 | R4 | automated mail grouped by the visible sender | the From line showed 20 senders where the checker counted 18 |
| 18:02 | R6 | no attendees on any meeting fails at any size | the pilot calendars had no attendees, so the one-to-one share could never be judged |
| 18:02 | GV-1 | the 0.70 limit applies overall, per feature family and per kind. Digit, correction and hedge shares reported per class | review 2: digits and corrections marked evidence, and the style family alone scored 0.811 while it was report-only |
| 18:10 | coverage (store check) | a key's value is looked for in its written and spoken forms and in native fields (payment amounts, task comments). Keys whose evidence only confirms ("Paid.") are left out and counted. Memory Bank's bank-alone share is reported | only 54 of 165 pilot keys could be checked by their exact words. After the change 152 of 165 |
| 18:37 | GV-1, GV-2 | a record that only quotes evidence leaves both classes | quoting replies taught the classifier that "> " marks evidence |
| 18:53 | A1, N1, answer leak | spoken key times ("half 7", "quarter to 8") are forms of the value | the writer now says times the way people do |
| 19:15 | store build | a `conversations rebuild` that hit the CLI's own time limit is run again, logged as a deviation | slack-cli exited 9 once on the pilot |
| 19:17 | A1 | a person matched outside evidence only by a first name counts only in one sentence with the subject | round 10: 22 of 27 hits were a first name in a background record on the same subject |
| 19:20 | A1, N1 | a spoken time that may be morning or evening ("half 7") counts only in one sentence with the subject. N1 takes the first-name rule | round 10: both 10x hits were such matches |
| 19:20 | A1 | a bare ordinal in evidence ("the 12th") states the key date when the next such day within 31 days is that date | people say dates this way in replies |
| 19:31 | A1 | one item of a list value counts at record level only with a second item of the same list | "waterproof jacket" was the one item two unrelated kit lists shared |
| 19:31 | A1 | an old value said before the fact that replaced it is history, reported as stale. Said after it, it counts | stale forms are not leaks unless shown as current |
| 19:31 | rulings | GV-1 style on LLM text by storyline, a new grep-lift gate GV-3, a one-guest rule for R6 | review 3 |
| 19:34 | GV-1 | the style family is gated on LLM-written records only, folds grouped by storyline. The all-records number stays reported | review 3: on all records the style family re-learns the script-written kinds and a storyline's topic words |
| 19:34 | GV-3 | new: a regex or word sequence on LLM-written records fails at more than 1.5 times the evidence base rate with 10 or more hits. Word sequences also need a significant binomial test | review 3: "Thu 27th" had lift 2.63 at 1x and the classifier could not see it |
| 19:34 | R6 | a one-to-one meeting has one attendee besides the owner | the old rule counted three-person meetings |
| 20:14 | pilot GO rule | Pre-registered before round 15's numbers: GO if every GV-3 regex passes under the storyline rule, GV-1 passes overall and per kind, and style misses by 0.02 or less | to stop fix rounds that move the signal around |
| 20:15 | GV-3 | a pattern fails only when its evidence hits come from 3 or more storylines. Arc counts and the bound the pool itself allows are reported | a pattern inside one or two storylines is their topic, not a grep tell |
| 20:30 | GV-1 | per-family and per-kind gates are two-sided, AUC between 0.30 and 0.70 | round 15: WhatsApp at 10x had 0.23, which separates as well as 0.77 |
| 20:40 | rulings | No round 17. A G8 failure means a code fix and a rewrite of the affected kinds, not regenerating single units. 1x is judged on 1x numbers, 10x numbers gate the 10x write | round 16 did not converge (correction-word lift 1.65 then 1.64) |
| 20:48 | GV-3 | evidence compared with background facts only, within value type and kind strata, once per unit, 1.5 lift, 10 hits, 3 storylines. Noise density reported only | at full size the pool's own bound was 1.30, so a pool-wide gate mostly measured that noise carries fewer values |
| 20:48 | GO | the 1x write is GO when GV-1 passes at 1x and no GV-3 pattern fails in a stratum across 3 or more storylines at 1x | lead ruling |
| 20:49 | G8 | full 1x write now. G8 on the full corpus is the binding gate | see the decision above |
| 20:50 | GV-3 | at G8 each pattern is also gated pooled across strata (lift over 1.5, Bonferroni-corrected binomial p < 0.05, 3 storylines) | round 16 passed the strata only for lack of power ("the figure", "the date" in 11.3 % of evidence against 2.6 % of background) |

Other rulings of the day, on the generator and the questions:

- **12:56** Zoom transcripts are named by their start time, as zoom-cli reads them and as Zoom's own local folders
  do.
- **16:35** after review 1: recurring meetings at about 50 % of instances, a full pilot rewrite, and a ready marker
  before any check or review reads the pilot.
- **19:53** the key audit gets the round's "today" (it had used its own clock), questions use no relative seasons
  ("last autumn"), and look-alike projects are checked against the records by script.
- **19:57** one ask per question. The design's 5 % of two-ask questions is dropped, and list or multi-hop questions
  keep one key that covers the whole answer.
- **20:13** the corpus writer is blind to whether a fact is a key: one code path writes key and background facts,
  and tags come only after writing. This is what the grep and classifier gates test.

### Amendments after the full 1x write

G8 failed on two full corpora: `652009a6` on 2026-12-04 (GV-3 69 failing patterns, GV-1 0.872), then `d4cfe590` on
2026-12-05 00:05 (GV-3 51, GV-1 0.836). Rulings that followed, from the round's decision log:

| Time (CET) | Ruling | Reason |
|---|---|---|
| 2026-12-05 00:33 | owner: GV-1 is report-only, measured and published per kind, never blocks. GV-3 blocks only structural shortcuts a search can use cheaply (a kind, sender, chat, payee type or calendar-title form that is nearly evidence-only, and template words only in evidence). Value forms, wording style and topic are reported. Still blocking: answer leak, the BM25 keyword gate, key audit, A1, PII and store coverage | owner: records with facts will always differ from noise, and the gates had become too complex |
| 2026-12-05 01:11 | background facts dropped from what chats, mail and transcripts must say (key facts only, free text otherwise). A3 report-only | same ruling |
| 2026-12-05 02:58 | the checks config encodes it: blocking = answer leak, BM25, key audit, A1, PII, store coverage, GV-3 structural. Report-only = GV-1, GV-3 value forms and floors, GV-2, A3, R4, R6, fact shapes. GV-3 structural compares evidence with every non-evidence record | lead ruling, approved by the coordinator 03:00 |
| 2026-12-05 12:04 | final corpus `v3-rw`: 0 of 18 blocking checks fail | see above |

## Changes from the pre-registered plan

The plan of 2026-12-04 was written before any data. What ran differs in these points, each decided before the data
it affects:

| Plan | What ran | When and why |
|---|---|---|
| held-out batch 1 = 40 answerable, batch 2 = 20 | heldout-1 39, heldout-2 14 after the key audits, and a third set heldout-3 (37) | heldout-3 ordered 2026-12-05 20:02 so that wcat fixes made from heldout-1 and -2 had questions they never saw |
| prompt r3-1 asked for a source | prompt B, the plain-user prompt. The careful prompt became a side test | owner rule 2026-12-05 16:40: the main condition is the one closest to a real user, decided on a dev pilot |
| 4 free calls, the 11th refused | one silent guard at 30 calls for every row, calls counted from the transcript | 2026-12-05 15:51, before heldout-1 |
| 3 runs per question, exact McNemar wcat against Mem0 as the primary test | 1 run, Wilson intervals, paired bootstrap; a repeat of 20 questions on two rows measures the spread | the change was not logged with a time or a reason. The held-out sets ran once per row to save the answering agent's quota as rows were added |
| rows wcat, Mem0, Memory Bank, OpenViking, ceiling | plus qmd, Basic Memory and MemPalace, as shipped | 2026-12-05 17:53 |
| keys with alternates | KEYS-LATEST: the latest record stating a current value wins | owner correction 2026-12-05 16:33, before any held-out answer was judged |
| Claude judge Opus | Claude judge Haiku | 2026-12-05, the owner's Claude usage limit, before held-out judging |
| a split = one judge "correct" | every disagreement goes to a third reader | 2026-12-06, a harness bug fixed on every row |
| control rows gate-key and gate-none, trivial rows empty-store and trivial-idk | not run. An empty-store store was built, with no sessions on it | not logged |
| easy stratum of 15 gate-removed questions | not run | not logged |
| owner grades 10 blind judge items | not run. The judge checks that ran: 115 of 116 planted wrong answers caught, and judge agreement kappa 0.941 on 75 verdicts | not logged |
| accuracy by BM25 rank bucket of the evidence | computed per stage (`by_overlap` in each stage's `tables.json`), not reported here | not logged |
| right within 5 and 2 calls, evidence seen by call 5, stale given | computed per stage from the transcripts (`tables.json`), not shown on this page | not logged |

## WireCat findings found while building

Found while importing the corpus into the pinned CLIs on 2026-12-04, before any session. Later fixes are in the
separate page on wcat's changes.

| Finding | Seen in | Status on 2026-12-04 |
|---|---|---|
| `wcat search all` did not search Slack ("not searched: unknown provider"), and `--source slack` refused | wirecat 3.10.21 (cli-core 3.12.4) | fixed in 3.10.24 (cli-core 3.12.10), checked by a probe on the export |
| Bank and card transactions were searched by their import time. The statement date was only in the title | wirecat 3.10.21 | fixed in 3.10.24: the search time is the statement date at 12:00 UTC, checked by a probe |
| Cancelled calendar events were dropped on import, one expected miss per size | wirecat 3.10.21 | fixed in 3.10.23 (cli-core 3.12.8), checked by the import check |
| files-cli could not read `.xlsx` written by openpyxl (valid files, absolute relationship targets) | files-cli 0.6.6 | reported fixed in 0.6.8, not checked here: the exporter now writes `.xlsx` with XlsxWriter, as Excel does |
| Offline, every PDF is skipped ("needs unpdf, which is not installed") unless the engine was installed online beforehand | wirecat 3.10.21 and later | open. The store build copies a pre-installed engine in |
| `slk … conversations rebuild` hit the CLI's time limit (exit 9) once. The rerun took 2.6 s | slack-cli 0.8.1 | open. The build retries a timed-out rebuild |
| Word search does not find cancelled calendar events. `wcat events list` does | wirecat 3.10.23 | open, a known limit |
| zoom-cli refuses real Zoom download names (`GMT…_Recording.transcript.vtt`) | zoom-cli 0.86.7, 0.86.8 | open. Files use zoom-cli's own naming, by start time |
| An all-day event is stored at midnight in the machine's time zone | wirecat 3.10.21 | open. Sessions run with `TZ=Europe/London` |
| Imports build no conversations. A messenger profile needs `conversations rebuild` | wirecat 3.10.21 | open. The build runs the rebuild for every Telegram and Slack profile |
| Mail PDF attachments are indexed: search finds text that is only in the attachment | wirecat 3.10.21 | works. Attachment-only evidence is allowed |

## What was not measured

- **Other people's archives.** One UK office worker with a family, written by language models from one world plan.
  Held-out questions guard against tuning to the questions, not against tuning to how this generator writes facts.
  Another person's archive has another life and other mess, and these numbers do not say how any tool does on one.
- **More than one run per row.** Only Memory Bank and the ceiling ran 20 questions twice.
- **10x.** Only 1x ran.
- **Memory Bank with only its curated files.** They hold the evidence for none of the questions, so it would mostly
  answer "not found".
- **A control row with the ceiling over the Markdown copy** that qmd, Basic Memory and MemPalace read.
- **MCP.** MemPalace ran through its CLI, and no row ran through MCP.
- **The careful prompt on heldout-3 for Memory Bank and the ceiling**, to save the answering agent's quota.
- **Another agent or model.** Hermes with gpt-5.6-terra only.
- **Time on a quiet machine.** Times above were measured while other runs shared the machine. A quiet rerun follows.
- **Hindsight, Graphiti and Zep.** They did not join this round.
- **Russian.** English only.
- **No scanned PDFs, images, voice notes or video**, only their file names.
