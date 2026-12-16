# Testing agents on real data

How to test an AI agent that answers from the owner's messages, mail or notes, with WireCat or with a rival. Read it
before you design such a test, and check the list again before you score one. How to run the round (pricing,
pilot, independent review, gates) is in [BENCHMARK-RUNBOOK.md](BENCHMARK-RUNBOOK.md). The checklists for each step are in
[BENCHMARK-CHECKLISTS.md](BENCHMARK-CHECKLISTS.md).

## Why this page exists

Experiment B ([source-coverage](../../performance/agents/source-coverage/README.md), 2026-11-12..13) compared WireCat,
a Telegram MCP server and a plain Telegram export on one real account. Its first two rounds concluded "a plain export
read with grep answers as well as WireCat". The owner disagreed, and the setup proved him right: the test was simpler
than real use in five ways, and four of them worked against WireCat.

| What the test did | What real use looks like |
| --- | --- |
| Clean questions written by Claude, with exact names and keywords | A dictated sentence, unsure ("кажется, я ему скидывал…"), a misspelled name, a speech-to-text error |
| Every question named the chat | The owner often does not remember where it was |
| 10 hand-picked chats | The whole account: 1,421 chats in the owner's store |
| WireCat without vectors: 0 chunks embedded | Search by meaning is part of WireCat |
| No question needed typo-tolerant search (`--discover`) | Typos are the normal case |

A result is only as wide as its questions and data. Each rule below comes from one of these mistakes.

## Questions

- **Write them the way the user asks.** Take the style from the user's real prompts (for the owner: Claude Code
  sessions), not from the source message: a full sentence, often unsure, often asking for a judgement on top of the
  fact.
- **Keep the key writer's words out.** One agent picks the source message and writes the key; a second agent, which
  sees only the source message and the style samples, writes the question; a third adds errors. The owner rejects any
  that do not sound like him.
- **Cover the hard cases on purpose.** In every set:
  - questions that do not name the chat, the person or the source;
  - typos and speech-to-text errors, above all in proper names: a name close to another one in the data (two
    Sergeys, Стёпа and Степан) and a name mangled beyond resemblance;
  - words with two meanings, where the wrong meaning also occurs in the data;
  - a detail the user misremembers (the wrong month or person);
  - tasks that need many messages, across chats;
  - questions with no answer in the data, so a made-up answer shows as confidently wrong.
- **Vary the form, not only the content.** Users type 3 keywords, a vague list of fragments, a long dictation
  without punctuation, a mix of languages, as well as full sentences. A set written in one form measures one habit.
  Give every question a form before it is written, and keep each form to a few questions.
- **Two asks in one question are their own case.** Use them on purpose in a few questions, not by habit in most: a
  contestant that answers one half is scored on that.
- **Ask some facts in 2 or 3 wordings.** The same fact asked as keywords, as a sentence and in English shows whether a
  hit depends on the wording. Score the variants apart from the main set.
- **Never only direct questions.** A question that shares its rare words with the answer measures keyword search, and
  every rival has one.

### Answer shape (2026-12-16)

- **Every question has an accept rule, written before the data is read:** one message, any of several, the latest
  value, a share of a list (all of it is 100%), several explanations, or no answer in the data. List every valid
  message for it, by two independent opinions; a message only one opinion found waits for the owner.
- **The wording matches the rule.** A question scored as "the latest" says latest or now; a full list says all or
  every; "any" asks for one example. A user who asks for "the sum" and is scored on all payments was asked a different
  question.
- **A missing chat, year or person is normal.** Users rarely name them, and the hard-case list above asks for such
  questions. Remove a question only when its answer is undefined: two readers of the data cannot agree what counts.
- **Balance the shapes.** A set of mostly one-message questions measures lookup. Keep a few each of latest, full list,
  "when" and several explanations next to a realistic share of one and any.
- **The search bench is separate from the agent bench.** A search bench sends each question to each tool once, with
  no agent and no model, and scores by script whether the valid messages are on the first page (L1) and in the reads
  that page offers (L2). It is free and finds where search fails to return what matches. The agent bench scores the
  answer an agent writes. Fix what the search bench finds before a paid agent round.

## Data

- **Use the scope the user has.** The whole account, or say which part and why. A small scope favours plain files and
  grep; write who the scope favours next to the result.
- **Do not reduce the data to make the run cheaper without saying so.** WireCat's store had at most 20,000 messages per
  chat in Experiment B; the export had all of them.
- **Make the archive too big to read whole.** Report its size in records and in tokens, and say whether it fits in the
  agent model's context window. If it fits, a memory-call budget and no access to raw files must stop the agent from
  reading it all, or the test measures reading, not memory. The full-use round's 180 records (31 KB) fit easily.
- **Data checks are code, run before every stage, and a failure stops the stage.**
  - Each answer appears only in its evidence records, so a hit elsewhere cannot be scored as right by luck.
  - Evidence does not stand out from noise by kind, length, time of day, thread shape or style. A ranker or an agent
    that learns the difference finds the answer without memory.
  - Rare kinds (payments, tasks) have enough noise of their own, so one search on the kind does not return only the
    evidence.
  - Totals of the owner's own archive, used to model the mix of kinds, are read only through the CLI's read-only
    totals, never by opening the store file.
- **Keep the data for the next test.** Real data stays outside git, in a private run folder (Experiment B:
  `~/.cache/wirecat-experiment-b/`, described in its `notes/README.md`). Reuse it instead of exporting or syncing
  again.

## Every contestant at its best

- **WireCat with what it ships:** vectors built for the chats in scope (`tg <profile> conversations status`: `current`
  above 0), conversations built, the default skill, no hint or search procedure in the prompt
  ([runbook](BENCHMARK-RUNBOOK.md#1-before-any-data)).
- **A rival with the tools a real user would allow it:** an export in its real format (Telegram Desktop writes JSON
  with one field per line), `grep`, `jq` and Python for an agent that reads files.
- **Read two transcripts of every contestant before you score.** Look for refused commands, permission prompts, a tool
  that returned nothing. A run that failed on the setup is reported and rerun, never scored.
- **Check that each contestant's store holds the answers before any session.** The runbook's
  [setup gates](BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored) stop a contestant whose store holds
  too few of the answer values or too little text, and a full run whose pilot has no GO review.

## Scoring

- **Blind**, with [score.sh](../../performance/agents/source-coverage/score.sh): a random letter per sheet, a separate
  agent, the key, and one rule for every contestant. When one answer is scored for one contestant, score the same
  answer the same way for all.
- Count correct with source, confidently wrong, time, cost and tool calls.
- **Count memory calls from the agent's own tool calls in the transcript, not from processes.** The `wcat` launcher
  starts `wcat-wirecat`, so a process count doubles every call. Pipes, `awk`, `sqlite3` and absolute paths escape a
  wrapper around the binary. A wrapper may time calls and enforce a hard stop, but the transcript gives the count.
- Check the path as well as the answer: `cli-testing agent trajectory` checks each transcript's tool calls, their
  order and count, the same way for every contestant ([TRAJECTORY.md](TRAJECTORY.md)).
- **Write the thresholds before the run**, and the decision for each outcome.
- One run on one account is noise at 1 or 2 answers of 20. Say so instead of drawing a claim.

## Conclusions

- State the scope with every conclusion: "on clean questions naming the chat, over 10 chats…", not "an export answers
  as well".
- When the owner's experience contradicts the result, check the setup against this page first.
- Real data publishes totals only; queries, names and per-question rows go to cli-private.
