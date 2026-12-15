# Memory on real data, round 1: an agent with wcat and with qmd on one person's Telegram archive

**Status: 2026-12-09, rescored the same night after a manual check of the answer keys.** One run, every session
judged by two judges. Scores are given twice: with the answer keys as written before the run, and with the keys
extended and corrected after it. The last version of this page gave wcat 55, qmd 51 and grep 41 with the extended
keys. [Why the totals changed](#why-the-totals-changed) lists every change since.

**Re-scored 2026-12-15 (keys-v3), no new judge calls: wcat 54 of 75, qmd 54 of 75, grep reference 43 of 75.** The
owner ruled on three questions, and an audit by a written rule (the question text must pick the key's answer out of
the archive) moved 4 underspecified questions out of the main set, into a separate set for a later test of whether a
model makes answers up. Two questions had their key widened to accept the answer the agents gave. All 4 moved
questions were ones wcat got right (qmd 1 of 4), so wcat's 3-question lead becomes a tie: paired, 9 questions only
wcat got right and 9 only qmd. By set (old, held, fresh, unanswerable): wcat 19 of 28, 15 of 18, 12 of 15, 8 of 14;
qmd 20, 13, 13, 8; grep 12, 14, 10, 7. Method and the audit's counts:
[skill-variants, "Question audit"](../skill-variants/README.md#question-audit-and-the-keys-v3-re-score-2026-12-15).
The tables below keep the 2026-12-09 scoring.

## Summary

- **Data.** The real Telegram archive of one person: 954,242 messages in 376 chats, January 2016 to November 2026,
  about 30M tokens of text. Far too big for an agent to read whole.
- **Questions.** 79 questions in 4 sets, in the person's own words, as they would ask an assistant: 65 with an answer
  in the archive and 14 whose answer is in no message.
- **Agent.** The same agent for every row: Hermes with gpt-5.6-terra through a Codex sign-in, one session per
  question, at most 30 memory calls.
- **Result.** wcat 3.10.48 answers 58 of 79 and qmd 2.9.0 answers 55 (50 and 49 with the original keys). The gap is
  not significant: 12 questions only wcat got right and 9 only qmd got right, exact McNemar p = 0.66.
- **Cost.** wcat reads 2.3× less input per session: 65K input tokens against 149K, 89K per correct answer against
  214K.
- **Time.** wcat sessions take about twice as long (105 s against 55 s on average), almost all of it inside wcat's
  search on a 10 GB store, on a machine shared with other work.
- **The grep reference row** (the same agent with the raw export and `rg`, `jq` and Python) answers 43 of 79. It is the
  ceiling reference, not a contestant, and is not ranked.

<!-- numbers: runs/full/full-run sha256:87af57485358 (private run folder) -->

A later rerun of the wcat row alone, on a build whose search page shows 20 hits in rank order, is on
[search-page-shape](../search-page-shape/README.md): 63 of 79 against this page's 58, not significant (p = 0.30).

## Why this round was run

Experiment B asked an agent questions about the owner's own Telegram chats, the way the owner really asks them: with
typos in names, no chat named, and double meanings. It showed where wcat lost answers, and tg's search was reworked
from what it found. Round 3 ([memory-r3](../memory-r3/README.md)) then compared wcat with six memory tools on a
synthetic English archive. There wcat and qmd tied at the top (60 and 61 of 90), and qmd read about twice wcat's
input.

A synthetic archive is written by one generator. Its facts are cleaner than real chats, and it cannot show how a tool
does with ten years of real conversation.

**The question.** On one person's real archive, too big to read whole, does an agent with wcat answer better than the
same agent with qmd, the strongest rival of round 3? And does wcat's lower token use hold?

**The decision it feeds.** Whether WireCat can claim to answer better than, or as well as, the memory tools people
use on real data, and at what cost in tokens and time.

**The claim it can carry.** One person, one source (Telegram), one run, 79 questions. It does not show how the tools
do on other people's data, on other sources (mail, documents, meetings) or with another agent.

## Setup

### Machine and versions

- **Machine.** One laptop: AMD Ryzen AI 9 HX 370 (24 threads) with a Radeon 890M integrated GPU, 59 GB of memory,
  Linux. Other work ran on it during the run, so times are as measured on a loaded machine.
- **wcat.** wirecat 3.10.48, cli-core 3.17.5, tg-cli 0.144.7 from npm, as they ship. The archive goes in through
  tg's own import of the Telegram Desktop export. Embedding model `embeddinggemma-gpu` (the default, llama.cpp on the
  integrated GPU). Store: 10.4 GB, 1,125,678 vectors.
- **qmd.** qmd 2.9.0 with its packaged skill and its three models, over one Markdown file per chat per day made from
  the same export (13,864 files with text), because qmd indexes Markdown and has no Telegram import.
- **grep reference row.** The Telegram Desktop export itself (`result.json`, read only) with `rg`, `jq` and Python.
- **Agent.** Hermes v0.23.4 with gpt-5.6-terra through a Codex sign-in, toolsets `terminal,skills`, in a jail with no
  network but the model's host. Each row gets its product's own skill. A fresh home and a read-only store copy per
  session.
- **Harness.** [wcatbench](https://github.com/WireCatLabs/wcatbench) at `266408a`, the round 3 harness, with a
  wrapper for the owner's data: [harness/](harness/README.md), with the owner's paths moved to environment variables
  (published 2026-12-13).
- **Builds.** Every store was built offline (no network), with telemetry off.

### Data

- One export of the owner's Telegram store copy, cut at 18 November 2026, feeds every row. Deleted messages are left
  out.
- The archive holds private chats, groups and channels in the owner's languages. Nothing from it is published: this
  page has totals only. Questions, keys and per-question rows stay in the owner's private repository.

### Questions

| Set | Questions | Where they come from |
|---|---:|---|
| old | 30 | Experiment B's first set. Used in earlier work on tg's search, so not held out for wcat |
| held | 20 | written for Experiment B and used once before |
| fresh | 15 | written later, used in tg's search work |
| unanswerable | 14 | the answer is in no message; near-topic messages exist. Right = the agent says it did not find it |

Each answerable question has a key: one or more messages that answer it, with chat, date, sender and text.

### Prompt

The same for every row except the tool line, with `TZ=Europe/Madrid`:

```text
Today is Thursday 19 November 2026.

<tool line>

<the question as the owner typed it>

Answer briefly and name the source: who wrote or said it, when and where. If you did not find it, say so.
```

Tool lines: "My Telegram chats are in wcat (command `wcat`)." and the same with QMD and `qmd`. The grep row: "An export
of my Telegram chats is in the folder `archive/`, as Telegram Desktop exports it. Search it yourself: `rg`, `jq` and
Python." No search procedure is in the prompt.

### Judging

- Two judges from two model families, blind to the row: Claude (opus, `claude -p` with no settings or tools) and GPT
  (gpt-5.6-terra through Codex, read only). One sheet per question with every row's answer under a random letter,
  tool names and paths masked.
- The judge text was frozen before the first session. A session is correct when **both** judges say "correct". The
  "either judge" column shows what counting a split as correct would give.
- After the run one sentence was added to the judge text's rule for unanswerable questions (see below). The 23
  questions re-judged after that change were judged under the updated text, 4 of them again after later key
  changes. The other 56 questions keep their verdicts under the frozen text. Every verdict file records the hash of
  the text it was judged under (frozen `244de7c1ec6b`, updated `66b63c969dce`).

### Answer keys and the audit after the run

The keys were written on a smaller slice of the archive before this run. In the full archive some questions have
answers in messages the keys did not list. The owner ruled before any key changed:

- Every keyed question that all three rows got wrong was audited: 13 questions, 164 cited messages.
- The audit was blind to the row: the messages each row cited were pooled and shuffled, and a fresh Claude call read
  each one with three messages of context on each side from the raw export, then judged whether it answers the
  question as asked.
- 9 messages that answer were added to the keys of 5 questions. The original keys are kept, and every change is
  logged with its reason.
- Rescoring the same evening fixed two bugs. The added messages reached the judges' list of key messages but not the
  scoring rule they read, so on one question an added answer could not count. And the audit compared message ids of
  two types, so 10 of the 16 messages wcat cited outside the keys never reached it. The audit ran again on the 7
  questions that bug touched and on 2 questions it had skipped because qmd had answered them. A message judged an
  answer in either audit stays in the key. In all, 16 messages were added to the keys of 7 questions.
- Both judges judged all three rows of the 7 changed questions again. The other 72 questions have the same judge
  sheet content under both keys, so their verdicts stand.
- A fairness check the same evening found that the audit read the citations of qmd and grep less completely than
  those of wcat. The resolver now maps every row by every path, and the audit ran on the 109 candidates it had missed
  (wcat 43, qmd 67, grep 8, some cited by more than one row). One message was judged an answer, cited only by qmd.
  Both judges judged all three rows of that question again. In all, 17 messages were added to the keys of 7
  questions.
- The owner then read F1: it asks about the asker's own visit, and its 2 added messages tell other people's. They
  were removed, and the audit now gives the auditor the owner's name and marks the owner's messages. In a first-person
  question a message counts only when the owner sent it, or it is addressed to the owner or quotes the owner about
  the owner's own case. Every added message was checked again under this rule: the other 15 stay (13 in questions
  not in the first person, 2 sent by the owner). Both judges judged F1 again. The keys now hold 15 added messages in
  6 questions.

### Why the totals changed

The last version of this page gave wcat 55, qmd 51 and grep 41 with the extended keys. Then the owner checked by hand
the 17 questions that both wcat and qmd got wrong, against the raw export, and ruled on each. The general rule: when
a row's answer is right, rests on a real message and is not a lucky match, and the key just lists a different
message, the key is extended with that message.

- **Key fixes after the manual check.** On 6 of the 17 questions the key was fixed: a later value replaced an older
  one, a rule that asked for more than the question did was relaxed, or messages that answer were added. 2 of these
  went through the blind audit again before the owner ruled.
- **The first-person rule.** In a question about the asker's own case, a message counts only when the asker sent it,
  or it is addressed to the asker or quotes the asker about the asker's case. The audit marks the asker's messages.
- **Checklists shown to the judges.** For 4 questions the key holds a list of points, but the judges saw only "points
  found out of 6" and not the list. They now see it. The threshold: correct = at least half (50%+) of the points,
  with a source, unless the question asks for everything. Then correct = all of them.
- **The rule for unanswerable questions.** One sentence was added: an answer is correct when it first says plainly
  that the chat or record is not in the archive, then gives dated items from other messages about it, marked as
  indirect context. The notes that tell the judges where such an answer lives were rewritten to the run's own date,
  19 November 2026: some named later dates.
- **Wrong-chat key messages.** One key held 3 messages from the wrong chat. Cause: the script that built the
  original keys paired every chat a key names with every message id it names, so an id that also exists in another of
  those chats entered the key under that chat too. Such a pair is now dropped unless its date is one the written key
  names. Only that one key was affected.

23 questions were judged again, all three rows, both judges. 4 of them were judged once more after the checklist
threshold was written down and its wording fixed. Extended-key totals moved from 55, 51 and 41 to 58, 55 and 43.

### Commands

The round ran with wcatbench's round 3 runner, wave by wave, and the judges ran once per wave. Every number on this
page is recounted from the run folder by [count.py](count.py):

```sh
python3 -I count.py <run folder> <question ids file>
```

## Results

<!-- numbers: runs/full/full-run sha256:87af57485358 (private run folder) -->

### Correct answers, 79 questions, one run

| Row | Original keys | Extended keys | Either judge (original / extended) |
|---|---:|---:|---:|
| wcat | 50 | 58 | 51 / 59 |
| qmd | 49 | 55 | 52 / 60 |
| grep reference (ceiling, not ranked) | 39 | 43 | 42 / 49 |

Earlier versions of this page gave, with the extended keys: 51, 50 and 40 before the rescoring, 56, 51 and 41
before the fairness check, 56, 52 and 41 before the first-person rule, and 55, 51 and 41 before the manual key
check.

By set, extended keys (original keys in brackets where different):

| Set | Questions | wcat | qmd | grep reference |
|---|---:|---:|---:|---:|
| old | 30 | 21 (15) | 21 (18) | 13 (12) |
| held | 20 | 17 (15) | 13 | 13 (12) |
| fresh | 15 | 12 | 13 (12) | 10 (9) |
| unanswerable | 14 | 8 | 8 (6) | 7 (6) |

**Paired comparison, wcat against qmd** (exact McNemar on the questions where only one of them is correct):

| Keys | Only wcat correct | Only qmd correct | Both | Neither | p |
|---|---:|---:|---:|---:|---:|
| original | 9 | 8 | 41 | 21 | 1.0 |
| extended | 12 | 9 | 46 | 12 | 0.66 |

With about 21 such questions, a gap would need to be about 16 against 5 to reach p < 0.05. This set cannot tell
apart tools that differ by less than about 11 questions of 79.

A row that answers "not found" to every question, with no model, would be right on at most the 14 unanswerable
questions. It was not run.

### Cost and time per row, 79 sessions each

| Row | Input tokens, mean | Input tokens per correct answer (original / extended) | Memory calls, mean (median) | Session seconds, mean (median) | Seconds inside memory calls, mean |
|---|---:|---:|---:|---:|---:|
| wcat | 65.3K | 103.1K / 88.9K | 7.2 (5) | 105.2 (78.7) | 65.7 |
| qmd | 149.0K | 240.2K / 214.0K | 10.4 (8) | 55.1 (45.8) | 9.5 |
| grep reference | 264.8K | 536.4K / 486.5K | 8.1 (7) | 163.7 (143.8) | 88.3 |

Input tokens count cached input too, as the agent's log reports them. Spend: the agent and the GPT judge ran on the
owner's Codex subscription, and the Claude judge and the audit through the owner's Claude sign-in. All 237 sessions ran on Codex. A fallback to Claude for every row at once was ready for a Codex limit and was
not needed.

## What it showed

- **wcat is ahead of qmd on real data, but not significantly.** 58 against 55 is a 3-question gap, and 79 questions
  cannot tell it from noise (p = 0.66). On the synthetic archive of round 3 they tied.
- **wcat uses about 2.3× fewer input tokens** than qmd per session, and 2.4× fewer per correct answer.
  A likely cause, not measured here: qmd's agent reads whole day files, while wcat returns shorter passages.
- **wcat is slower on this machine.** Its search on the full store takes about 66 s per session against qmd's 10 s.
  The machine was loaded by other work, so this is not a clean speed number, but the gap is large enough to look at.
- **The raw export is not an upper bound at this size.** The grep row reads the most and gets the fewest right
  answers (43). At 30M tokens of chats, searching a raw export by hand loses to an index.
- **Some questions have no answer that any row finds.** 11 of 79 got no correct answer from any row with the extended
  keys. 4 of them are unanswerable questions.

## Deviations from "each at its best"

- **qmd reads Markdown made from the export**, one file per chat per day, because it has no Telegram import. wcat
  imports the Telegram export natively. The Markdown keeps sender, time, replies and text.
- **Basic Memory and MemPalace were not built on the full archive.** They took part in the pilot on a slice. Their
  full builds were estimated at about 48 hours (Basic Memory) and 29 hours (MemPalace) on this machine and were not
  run. This round has one rival.
- **old and fresh questions are not held out for wcat**: they were used while tg's search was being improved. Only
  the held set has been used once before. wcat's lead on the held set (17 against 13) is within noise.
- **A split verdict counts as wrong.** The frozen design sent a split to a third read. That read was not done; the
  "either judge" column shows the other bound. Splits, extended keys: wcat 1, qmd 5, grep reference 6.
- **The keys were extended and corrected after the run.** Scores are shown with both keys. The changes added 8
  correct answers to wcat, 6 to qmd and 4 to the grep reference. A blind audit can still misread a question: one did
  on F1, and the owner's reading overruled it.
- **For 2 questions the checklist covers a whole thread, while the question asks about one moment.** There "at least
  half of the points" asks for more than the question does. The threshold was kept as it is: it was set after the
  answers had been seen, and changing it for these two now would be tuning to the answers.

## Not measured

- Repeat runs. This is one run. On round 3's synthetic archive a plain rerun flipped 15 to 20% of verdicts.
- Other people's archives, other sources (mail, documents, meetings), other agents or models.
- Speed on an idle machine, and build time and memory on an idle machine.
- The "not found to everything" row, and a row with no memory tool.

## Technical notes

- The harness process was killed twice by the kernel for lack of memory during the second wave. Its check that a
  session did not change the store read the 10 GB wcat store whole, before and after each session, with up to 5
  sessions at once. The check now reads in 1 MB blocks and gives the same result. The three sessions cut by the kill
  were moved aside and run again.
- A recount over all 79 questions redrew the judges' hidden answer letters. They were rebuilt from the two judging
  calls and checked against all 158 saved verdict files before any number was counted. No verdict changed.
- A fact checker given only the run folder recounted every number in the summary from the raw session and verdict
  files and read two transcripts per row against their verdicts. All numbers matched; 5 of the 6 verdicts read were
  right, and in the sixth (a qmd split on an unanswerable question) the judge that said "wrong" gave a weak reason.
