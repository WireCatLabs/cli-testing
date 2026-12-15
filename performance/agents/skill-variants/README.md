# Which wcat skill text makes the agent read on: eleven variants, two sessions each

Run 2026-12-13 to 2026-12-14 on the owner's real Telegram archive, the same store, keys, agent and judges as
[memory-real-r1](../memory-real-r1/README.md). Totals only: questions, keys, chats and per-question rows stay in the
owner's private repository.

## Summary

**Note 2026-12-15: the keys are under review** (an explicit accept rule per question). The totals below are the
current numbers until every round is recounted after the review. The "underspecified" re-score published earlier
the same day is withdrawn (see the note in
[its section](#question-audit-and-the-keys-v3-re-score-2026-12-15)).

- **A skill that tells the agent to write every search and read itself beat the shipped skill.** Both judges said
  correct in 8 of 12 sessions for the best text, against 4 of 12 for the shipped wcat 3.14.1 skill on the same
  questions. Paired by question and repeat it gained 4 and lost 0 (exact McNemar p = 0.125).
- **The four session sets that used this "NEVER wait for wcat" text scored 28 of 48 together**, across two rounds,
  with and without the printed reading hints. Every other text scored 4 to 6 of 12, except a minimal skill (2).
- **Running the printed hint is not the same as answering right.** A skill that said ALWAYS run the printed command
  got it run in 10 of 12 sessions (shipped skill: 6), but scored 5 of 12. A step list got the command run 3 to 7 times
  and scored 4 to 6.
- **The hidden `--chat` filter added nothing measurable.** The NEVER text without it scored 8; with it 6 and 7.
- **On untouched questions the winner has not shown a gain yet.** After two batches of the follow-up test (below,
  20 questions not used to pick it, reranking build) it scored 17 of 20 against the shipped skill's 18.

## Follow-up: the winner in batches on untouched questions (from 2026-12-14)

**Why.** The tournament picked the winner (W4: the NEVER text without `--chat`, reading hints off) on 6 questions,
so those 6 cannot confirm it. The owner asked for a test in batches of 10 on the other questions, stopping after
each batch, so a full run is not spent if W4 is worse.

**Setup.** Both arms run on the coming default build: cli-core PR #3964's head (reranking on by default) with wcat
3.15.0. The control is the shipped skill with the shipped page. W4 differs only in its skill text and in the page's
reading steps being off. A free page check showed the control's page equals the reranker study's build on all 10
first-batch questions, and W4's page differs from it only in the `# next:` lines. Questions: the 59 keyed questions
the tournament did not use, in a random order fixed by a written seed ([w4-batches.json](../memory-real-r1/harness/w4-batches.json)),
then the 14 unanswerable ones. One Codex gpt-5.6-terra session per question per arm; correct = both judges.

Each row is one arm, running totals over the finished batches.

"Answer's chat opened" counts sessions that opened the chat holding the answer by any command (a read, a listing, a
search scoped to that chat), out of sessions whose question has an answer.

| Batches | Arm | Both judges correct | Either judge correct | Answer's chat opened | Input mean |
|---|---|---:|---:|---:|---:|
| 1 | Control, shipped skill and page | 9 of 10 | 9 of 10 | 9 of 10 | 49.1k |
| 1 | W4 | 8 of 10 | 8 of 10 | 7 of 10 | 44.1k |
| 1–2 | Control, shipped skill and page | 18 of 20 | 18 of 20 | 18 of 20 | 42.6k |
| 1–2 | W4 | 17 of 20 | 17 of 20 | 16 of 20 | 40.9k |

Paired by question over batches 1–2: W4 alone correct on 0, the control alone on 1 (exact McNemar p = 1.0). On that
question W4 ran 12 searches and opened no conversation, so the answer message never reached it; the control opened
the answer's chat three times with its own command. Batch 2 alone was a tie, 9 of 10 each, with the same question
missed by both. The stop rule (W4 behind by 2 or more) is not hit.

**Stopped after two batches (2026-12-14), superseded.** The owner stopped the batch test here: W4 showed no gain
on untouched questions, so the next step refines W4 by question type in small runs instead of a full run.

## Refinement: one hypothesis per variant, by question type (2026-12-14)

**Why.** W4 won the tournament but not the first 20 untouched questions. The owner asked where the NEVER texts win
and lose, by question type, and for a few variants that each test one fix, in small runs.

**Question types**, by a rule on the question and its key only, written before outcomes were read
([w4_types.py](../memory-real-r1/harness/w4_types.py)): (a) read on, 2+ answer messages in one chat; (b) the
question names a period or asks when; (c) direct lookup, one answer message; (d) spread, answer messages in 2+
chats; (e) unanswerable.

**Free analysis of every earlier session (no model calls).** In the tournament the NEVER texts won on period
questions (13 of 16 sessions both correct, control 1 of 4) and spread questions (7 of 16, control 1 of 4). On the
reranking build, W4 ran no date-limited search on period questions (control: 7) and lost one spread question where
it opened no conversation.

**Variants.** Each adds one sentence to W4, except X4:

| Variant | Page | Change | Hypothesis |
|---|---|---|---|
| X1 W4 + open | hints off | "Before you answer, open the conversation of your best hit that way, even when the hit already looks like the answer: the lines around it may change or complete it." | W4 loses when it answers from search pages without reading |
| X2 W4 + dates | hints off | "The question names a period (a month, a season, "last week") or asks when: your second search keeps the words and adds that period as a window, `date:[2026-07-01 TO 2026-07-31]`; then read that chat to the period's end." | period questions need a date window |
| X4 shipped + NEVER | hints as shipped | the shipped skill, step 3 opened by "NEVER wait for wcat to tell you what to run next: write every search and read yourself." | the NEVER rule alone lifts the shipped skill |

**Setup.** The same reranking build. 10 questions: per type one hard (most failures over earlier sessions) and one
easy guard, one more spread question (W4's batch loss) and one unanswerable. One Codex gpt-5.6-terra session per
question per arm. The control's and W4's batch sessions on five of the questions were reused. 40 new sessions,
2.36M input. Correct = both judges.

Each row is one arm, 10 questions. "Answer's chat opened" is out of the 9 answerable ones.

| Arm | Both judges correct | Answer's chat opened | Date-limited searches | Input mean |
|---|---:|---:|---:|---:|
| Control, shipped skill and page | 6 | 8 | 7 | 73.4k |
| W4 | 7 | 6 | 0 | 60.4k |
| X1 W4 + open | 6 | 7 | 4 | 59.6k |
| X2 W4 + dates | 7 | 8 | 8 | 64.4k |
| X4 shipped + NEVER | 4 | 8 | 9 | 54.3k |

**What it showed.**

- **The date rule worked as aimed.** X2 ran date-limited searches 8 times where W4 ran none, opened the answer's
  chat as often as the control, and on the hard period question gave a partial answer like the control where W4
  had no answer.
- **Opening the conversation is not enough on spread questions.** On the spread question only the control
  answered: X1 opened the answer's chat three times, but its windows sat around other hits and the answer message
  never reached its output.
- **The NEVER rule on the shipped page with hints on scored worst** (4 of 10).
- Every difference is one question with one session each. No variant beats the control clearly; X2 is the best
  candidate for the next small round, with W4 second.

**Caveats (added after an independent review).**

- **X2's example window was July, and the hard period question asks about July.** The shipped skill's example is
  August. X2 never typed the example range: on that question it used a July window of its own, because the question
  names July. The example may still have helped, so the next round set it back to August.
- **Fresh and reused sessions differ.** On five of the ten questions the control's and W4's rows are reused batch
  sessions, and those questions were picked as hard partly because of them. On the five questions where every arm
  ran fresh, both judges correct: W4 5, X2 5, X1 4, control 3, X4 2. On the five with reused rows: control 3, every
  other arm 2.
- **The spread finding rests on one session.** The control's correct answer on that spread question is the only
  correct answer in four sessions on it before this round, so it does not show that the control handles spread
  questions better.

## Round y: the date rule with and without the shipped hints (2026-12-14)

**Why.** The refinement round left X2 (W4 plus a date-window rule) as the best candidate. This round checks it with
the example window set back to August, and whether the shipped reading hints help or hurt on top of it.

**Arms.** The control (shipped skill, shipped page). X2a: X2 with the August example, reading hints off. X2h: the
same skill with the shipped hints on. Same reranking build as before.

**Setup.** The refinement round's 10 questions plus the 2 hardest period questions not in it, by the same rule. All
36 sessions fresh, one per question per arm, Codex gpt-5.6-terra. 2.17M input. Correct = both judges.

Each row is one arm over 12 questions. "Answer's chat opened" is out of the 11 answerable ones.

| Arm | Both judges correct | Either judge correct | Answer's chat opened | Date-limited searches | Input mean |
|---|---:|---:|---:|---:|---:|
| Control | 5 | 5 | 10 | 6 | 61.3k |
| X2a, date rule, hints off | 5 | 7 | 9 | 13 | 64.8k |
| X2h, date rule, hints on | 6 | 6 | 10 | 10 | 55.1k |

By question type, both judges correct:

| Type | Control | X2a | X2h |
|---|---:|---:|---:|
| Read on (2) | 1 | 1 | 1 |
| Period (4) | 2 | 1 | 2 |
| Direct lookup (2) | 1 | 1 | 1 |
| Spread (3) | 1 | 2 | 2 |
| Unanswerable (1) | 0 | 0 | 0 |

**What it showed.**

- **No arm beats the control by more than one question.** The arms differ on two questions: one spread question
  both X2 arms got right and the control did not, and one period question where X2a's judges split.
- **The date rule changes behaviour, not verdicts.** X2a and X2h ran date-limited searches 13 and 10 times against
  the control's 6, without a period question turning correct.
- **The shipped hints did not hurt the date rule** (X2h 6, X2a 5) and cost less input.
- **Repeat noise is as large as the effects.** Two questions answered right in earlier sessions were wrong in all
  three arms this time.
- **The remaining misses are about composing the answer.** On three of them every arm had the answer message in
  its output and the answer's chat open, and still answered partially or wrongly.

**Not measured.** More than one session per question and arm; other agents; questions outside these 12.

## Misses where the agent had the answer (2026-12-15)

**Why.** Round y ended the skill-text rounds: the arms stayed within one question of the control, and several misses
happened with the answer in front of the agent. This study asks why, from the transcripts alone, with no model calls,
so the next change targets the real cause.

**Scope.** Every session of the tournament, the batches, round x and round y (260) whose verdict was not "correct"
from both judges, on an answerable question, where a key message reached a tool output or the key's chat was opened:
104 sessions on 9 questions. The tournament's 79 of them ran on an older page.

**Method.** A script (`miss_study.py`) records per miss where the first key appeared (call, page rank, whole or cut
text), how many key messages reached the agent, and what the answer cites. I then read each question's key, the
answers and the stored judge notes, and labelled what the agent did. Every miss keeps what the agent did; a
questionable key or grading is a flag column, like the judge split, so no miss is set aside. The rule was written
before labelling with "key questionable" as the first cause; the first-match view with it is in the script's
output. A new cause was added after reading: the answer holds the key's facts and one judge disagreed.

Each cause counts sessions of 104 (95% Wilson interval) and distinct questions of 9. The intervals treat sessions
as independent; they cluster on 9 questions, so the real spread is wider.

| Cause | What could fix it | Sessions | Interval | Questions | Key questioned | Decided by a judge split |
|---|---|---:|---:|---:|---:|---:|
| Partial: stopped before the rest of the key | output format or skill | 46 | 35–54% | 4 | 0 | 7 |
| Built on a different message | skill or model | 38 | 28–46% | 4 | 26 | 22 |
| Answer holds the key's facts, one judge disagreed | the key or grading | 10 | 5–17% | 1 | 10 | 10 |
| Answer's chat opened, no key message shown | output format or skill | 5 | 2–11% | 1 | 0 | 0 |
| Key used, a detail mixed up | model | 4 | 2–9% | 2 | 0 | 0 |
| Key shown whole and ignored | model or skill | 1 | 0–5% | 1 | 0 | 0 |
| Key text cut, or shown only as a reference | output format | 0 | 0–4% | 0 | 0 | 0 |

**What it showed.**

- **The agent did not read on.** In 62 of 104 sessions (6 of 9 questions), a key message the agent never saw sat
  later in a chat whose earlier key message it had been shown. It answered from the first turn of the conversation.
  In one question, every session saw the question message and never the reply under it.
- **Existing reading lines are seen and used, but stop short.** On the current page (rounds x and y, hints on, 14
  of these sessions), a fold, thread or `later:` line pointed at the answer's chat or message in 12, and the agent
  ran it in 8. What those lines opened did not reach the later turn.
- **No key the agent was shown was cut on every copy or reduced to a bare reference** (0 of 104).
- **Key or grading questioned in 36 of 104 sessions (3 questions)**, 32 of them decided by one judge saying correct
  and the other not. These are kept in the table under what the agent did.

**What comes next (proposed).** A free output check first: for the 62 sessions that did not read on, replay with no
model the exact fold, thread or `later:` command the page offered and the agent's own last read, and count how often
the missing later message is in that output and how far past the window's end it sits. If the windows stop short, try
a general change: a read that runs to the chat's latest message matching the question's words, instead of a fixed
count around the hit, checked with the free page proof on these 6 questions before any paid round. The questioned
keys go to a key review.

**Not measured.** Misses with no key in any output (out of scope); other agents; whether a longer read helps an agent
(needs a paid round after the free check).

### Free replay of the reads (2026-12-15)

**Why.** The study found 62 sessions where the agent did not read on to the message that settles the answer. Before
any page change, this replays their reads with no model, to see where the reads stop.

**Setup.** The pinned build, in a jail with no network, over a throwaway copy of the bench store. The 62 sessions on
6 questions. For each session, the reads the page offered for the answer's chat (a `# next:` thread line or a
`later:` reference) and the agent's own last read there; 83 distinct reads. Then two fix ideas tried with today's
commands, and the control page of the 6 questions checked.

| What was run | Sessions with it | Missing later message in the output |
|---|---:|---:|
| Read the page offered | 56 of 62 | 0 |
| The agent's own last read in that chat | 59 of 62 | 0 |
| Same search words, narrowed to that chat | 62 of 62 | 2 (newest hit: 0) |
| 30 messages forward from the last key message the agent saw | 62 of 62 | 39 (the chat's last key message: 26) |

**What it showed.**

- **Every read stopped short or sat elsewhere.** No offered and no own read held a missing later message. Where the
  read ended before it, the gap was a median 49 messages (8 days) for offered reads and 260 (10 days) for own ones.
- **"The latest message with the same words" does not work.** The later turn uses other words: the narrowed search
  found it in 2 of 62, and never as the newest hit.
- **Two groups.** In 26 sessions (4 questions) the chat's last key message sat within 10 messages of a key message the
  agent saw, the same day; in one question it is a direct reply to that hit. In 36 (3 questions, all private chats)
  it sat 56 to 1,144 messages and 9 to 68 days later.
- **The page skips the near reply.** On the 6 questions' pages, a `later:` line never points at a key message. Under
  the hit whose direct reply settles one question there is no `later:` line at all.

**Fix sketch (not built).** Under a hit, the `later:` line lists direct replies to that hit first, then the following
messages of the same exchange. The free check says this would have put the settling reply on the page for 2 of the 6
questions (24 of the 62 sessions). For the far group no general page change is proven yet; the read output already
says the chat continues.

**Not measured.** Whether an agent uses the new line (needs a paid round); other questions.

### Fix A built: what answers a hit, in its later line (2026-12-15)

**Why.** The replay above found the settling message close to a hit the agent saw in 26 sessions, and the page's
`later:` line skipped it. This builds the sketched fix and checks, with no model, that it puts those messages on the
page without losing anything on the 65 keyed questions, and what it costs in page size.

**Change** (local cli-core branch
[`bench/later-answers`](https://github.com/WireCatLabs/cli-core/tree/bench/later-answers), on the pinned build; not
merged, not released). In `search all`'s `later:` records:

- under each of the first 5 hits: the hit's direct replies first, then the next messages of its exchange (each within
  10 minutes of the one before, ending at the first that does not go with the hit by the existing group rule), then
  the rare-word records as before; still at most 2;
- hits ranked 6 to 30, which had no `later:` line, get one record: their first answer in the chat;
- a record already shown on the page is not repeated under hits 6 to 30.

**Setup.** Both builds' pages on the 65 keyed questions, in the jail over a throwaway store copy (store unchanged
after every run), the shipped hints on. The control is the pinned build, run the same day. Tokens counted with
gpt-tokenizer 4.1.0, o200k_base. No agent.

| Measure (65 questions) | Pinned build | Fix A |
|---|---:|---:|
| Key message on the page (as a hit or a `later:` record) | 56 of 65 | 57 of 65 |
| Key message first | 29 of 65 | 29 of 65 |
| Key message in the top 10 | 50 of 65 | 50 of 65 |
| Tokens per page, mean | 2,760 | 3,541 (+28%) |
| Characters per page, mean | 8,406 | 10,566 (+26%) |
| Lines per page, mean | 27.0 | 40.2 |
| `later:` records, all pages | 259 | 1,121 |
| `later:` records repeated within a page | 16 | 22 |

**What it showed.**

- **Nothing lost.** Key on the page, first and in the top 10 held; one more question has its key on the page, as a
  `later:` record.
- **The settling reply reaches the page.** Of the 32 distinct messages the 62 read-on sessions skipped, 2 are now on
  the page, each in a `later:` line under its question's key hit (2 of the 6 questions). That covers 21 of the 62
  sessions: 21 of the 26 near ones, 0 of the 36 far ones. 20 of the 21 are one reply on one question whose key is
  under review; that gain stands only if the review keeps it. **Correction 2026-12-15:** the owner ruled the agents'
  answer on that question correct and widened its key, so those 20 sessions now count as correct without fix A. Of
  the 42 read-on misses left, fix A puts the missed message on the page in 1.
- **Where the other near sessions stop:** 3 have the message 7 to 8 messages into one continuous exchange, past the
  cap of 2; in 2 no hit of that chat sits shortly before it on the page.
- **The cost** is about 28% more tokens per page, mostly from the one record under hits 6 to 30. No slowdown measured
  (6.97 s per page on the control, which ran first on a cold cache, 6.24 s on the fix).
- **A first build was on the wrong path:** it changed a follow-up feature `search all` turns off, and its 65 pages
  came out byte-identical to the control. It was removed.

**Far group, free check: dropped.** The read output already ends with "this chat has later messages, the next on …,
the last on …" and a ready command on plain reads (103 of 126 offered reads in the answer's chat), but the windowed
reads agents run do not print it (1 of their 35 last reads). Measured from the end of the agent's own last read, the
skipped message sat 20 to 2,981 messages on (median 260); one forward page of 30 reaches it in 1 of 35 sessions, 100
in 15 of 35. A "chat continues: N more" line with a next-page command would not reach it. (The 56 to 1,144 above is
measured from the last key message the agent saw.)

**Not measured.** Whether agents read the new records and answer better: no agent sessions ran; a paid round waits
for the owner. Other stores.

## Question audit and the keys-v3 re-score (2026-12-15)

**Withdrawn the same day.** The owner rejected this audit's rule: a missing person, year or chat does not make a
question unfair, because real users rarely name them; a question is bad only when nothing says what would count as an
answer. The 4-question cut and the re-scored totals below are not current. The keys are being reviewed per question
(an explicit accept rule each), and every round will be recounted after that. The two key rulings (the agents'
answer accepted on two questions) stand. Kept below as the record of what was done.

**Why.** The owner judged one held-out question bad: a few keywords with no person, year or chat, while its key
wanted one specific message. Such a question has no single right answer in a ten-year archive, so a miss on it says
nothing about memory. The owner also ruled that the agents' answer was correct on two questions the judges split
on. This audit asks which other keyed questions share the first problem, and what every result so far looks like
without them.

**Rule (written before any question was read).** A question is underspecified when both hold: its text lacks a
detail the key's answer depends on (a person, a time, a chat), and another message in the archive answers the text as
well, with a different answer. Not underspecified: the competitors give the same answer (the key is just narrow), or
a detail in the text rules them out. A question in the first person points to the owner's own messages.

**Method.** Free, no model calls in the decision. All 65 keyed questions (old 30, held 20, fresh 15); the 14
unanswerable questions have no key and were not audited. Evidence per question: its text, its key and the pinned
build's search page for the question text over a store copy (candidates come from that one page). Verdicts and judge
results were not looked at while deciding; the author had seen verdict summaries of 12 questions in earlier steps
(miss study and key review). A second opinion from a fresh Claude subagent, given the rule, the question, the key and
the full page but not the first verdict, read every flagged question, every borderline "not" and 10 drawn by seed.
Only questions both opinions flagged were moved; disagreements went to the owner.

| Set | Questions | First opinion flagged | Second opinion read | Second flagged | Moved | Disagreements |
|---|---:|---:|---:|---:|---:|---:|
| old | 30 | 3 | 12 | 3 | 2 | 2 |
| held | 20 | 4 | 7 | 2 | 2 | 2 |
| fresh | 15 | 0 | 3 | 0 | 0 | 0 |
| all | 65 | 7 | 22 | 5 | 4 | 4 |

Agreement: 4 of the 7 first-opinion flags; 14 of the 15 first-opinion "not" verdicts the second read (10 of 10 drawn,
4 of 5 borderline). The splits are mostly on whether one qualifier in the question text (a price word, a document
type, a kind of time) is enough to rule competitors out. The second opinion read the full page and the first only its top 10, which may
explain part of them.

**keys-v3.** The two keys the owner ruled on now accept the agents' answer; the 4 agreed questions move to a separate
`underspecified` set (main set: 61), kept for a later test of whether a model makes an answer up where none is
determined. Re-scoring needed no judge call: on the two widened questions a session counts correct when at least one
judge said correct (the owner sided with the judge who accepted it), and no session in the skill rounds had both
judges against it (3 in other runs, which stay not correct).

**Re-score, both judges correct.** "Widened" applies only the two rulings to the same sessions; "main" also drops the
moved questions. Moving them lowers totals, because agents mostly got them right.

| Round, arm | keys-v2 | Widened | keys-v3 main |
|---|---:|---:|---:|
| Round 1, shipped skill | 4 of 12 | 7 of 12 | 5 of 10 |
| Round 1, best text | 7 of 12 | 9 of 12 | 7 of 10 |
| Round 2, winner ("NEVER wait") | 8 of 12 | 10 of 12 | 8 of 10 |
| Round 2, runner-up on keys-v3 | 6 of 12 | 10 of 12 | 8 of 10 |
| Batches, shipped skill | 18 of 20 | 18 of 20 | 17 of 19 |
| Batches, winner | 17 of 20 | 17 of 20 | 16 of 19 |
| Round y, shipped skill | 5 of 12 | 5 of 12 | 5 of 11 |
| Round y, date rule, hints off | 5 of 12 | 6 of 12 | 6 of 11 |
| Round y, date rule, hints on | 6 of 12 | 6 of 12 | 6 of 11 |

- **Rankings by the written best-2 rule** (both correct, then either judge, then key in output, then fewer tokens):
  every round keeps its first place. The round 2 winner now ties another "NEVER wait" text on both correct and leads
  on either judge; round y's hints-on arm ties hints-off and leads on the tie-break, so "hints on helps" is no longer
  a both-correct difference.
- **The published full run** ([memory-real-r1](../memory-real-r1/README.md), 65 keyed + 14 unanswerable): wcat 58 → 54
  of 75, qmd 55 → 54 of 75, grep reference 43 → 43 of 75. All 4 moved questions were wcat correct (qmd 1), so wcat's
  3-question lead becomes a tie (paired: 9 only wcat, 9 only qmd).
- **Fix A's page check, main set:** key on the page 52 → 53 of 61, first 28 → 28, top 10 46 → 46, pinned build →
  fix A (the 4 moved questions: 4 of 4 on both).
- **The 62 read-on misses:** none on a moved question; 20 now count correct by the ruling; 42 remain.

**Not done.** The 4 disagreements stay in the main set until the owner rules. The underspecified set has no grading
yet. The 14 unanswerable questions were not audited.

## Why it was run

Earlier rounds put reading hints on wcat's search page: a `# next:` footer with the command that opens the best
chat around a hit, and one that narrows to a named period. A bundled change (a fold, an exact `not_shown:` command and
a skill rule) was then tested deeply: the agent ran 0 of 63 printed commands. The owner asked to test wide instead:
many really different skill texts with two sessions each, keep the best two, mix them, run once more. His words:
"play with completely different prompts: say ALWAYS do this, or NEVER do this, or decide yourself".

**The question.** Which skill text and page form make the agent read on in the right chat and answer right? **The
decision it feeds:** which variant gets the big test on the whole question set.

## Setup

- **Agent:** Codex gpt-5.6-terra through Hermes, on the subscription. One session per question and repeat, two
  repeats, at most two sessions at a time.
- **Build:** one local build of wirecat 3.14.1 on cli-core 3.21.5 with two bench-only additions: an output switch
  (`WIRECAT_EXPERIMENT_HINTS`: hints as shipped, `off`, or `inline` under the hit) and a hidden `--chat` filter (one
  chat's hits in the same ranked order). With the switch unset, the page equals npm's 3.14.1 on 65 of 65 questions,
  checked with no agent. Nothing was released or pushed to the product repositories.
- **Skill delivery:** each arm's `SKILL.md` was copied byte for byte into its own home. A transcript check showed
  every session opened its arm's skill and saw its arm's page form.
- **Questions:** 6 real questions, picked by a rule written before any run: the page held a reading hint that pointed
  at the answer chat, and earlier sessions missed the answer. A cost cut to stay under 4M input per round removed 4
  more. They favour arms that read on; the result holds for such questions only.
- **Correct:** both judges (Claude and GPT, frozen judge text) said correct against the extended keys.
- **The shared prompt** carries no search procedure; only the skill and wcat's output change.
- **Cost:** round 1 2,943,291 input tokens, round 2 2,963,940 (72 sessions each).

## The variants

All texts keep 3.14.1's front matter and are 878 to 3,617 characters (shipped: 3,936). V1 to V4 share a shorter core
(the checking and answering rules of 3.14.1). The full texts are in the private repository and on local wirecat
branches `bench/skill-*`.

| Variant | Page form | What its skill says about reading on |
|---|---|---|
| C, control | as 3.14.1 (`# next:` footer) | shipped 3.14.1 skill |
| V1 ALWAYS | inline hints | "ALWAYS, after every search and before anything else: run every command printed on a `conversation:` or `period:` line, exactly as printed. Do it even when a hit already looks like the answer." |
| V2 NEVER | hints off | "NEVER wait for wcat to tell you what to run next: write every search and every read yourself, in your own words. Found the chat the answer is in: read on in it to the end of the asked period, with `wcat messages show <msg:ref> --before-n 10 --after-n 10 --compact` around a hit, or that chat's hits for your words in the same order: `wcat search all '<words>' --chat <provider/account/chat> --limit 30 --compact`" |
| V3 DECIDE | inline hints | "The indented lines under a hit say what the page left out. You decide, for this question, whether to run their command", with one line per hint kind |
| V4 STEPS | as 3.14.1 | six numbered steps: search; open the best hit's conversation; run the `# next:` command again and again; check; no line found → search again (at most 8); answer |
| V5 MINIMAL | as 3.14.1 | five sentences: search, open a hit, answer only from a record, cite it, say "There is no record of …" |
| W1 steps + NEVER + chat | hints off | V4's steps opened by V2's NEVER sentence; step 3 reads on with `--chat` instead of `# next:` |
| W2 NEVER, hints shown | as 3.14.1 | V2's text unchanged |
| W3 steps + chat | as 3.14.1 | V4 with `--chat` offered beside `# next:` in step 3 |
| W4 NEVER without chat | hints off | V2 without the `--chat` sentence: read on "around a hit or `chat:"<title>" <word>`" |

Inline hints print under the hit, for example `conversation: N hits of this chat on <day> lie within H h; the
messages between them are not on this page: wcat messages show <ref> --before-n 10 --after-n 10 --compact`.

## Results

Each row is one variant in one round, 12 sessions (6 questions × 2 repeats). "Thread hint run" counts sessions
where the agent ran the printed chat-reading command, out of sessions where it was shown.

| Round | Variant | Both judges correct (of 12) | Either judge (of 12) | Thread hint run | `--chat` runs | Input mean | Calls mean |
|---|---|---:|---:|---|---:|---:|---:|
| 1 | C control | 4 | 7 | 6 of 12 | 0 | 38,660 | 4.1 |
| 1 | V1 ALWAYS | 5 | 8 | 10 of 12 | 0 | 52,018 | 5.6 |
| 1 | V2 NEVER | **7** | **10** | not shown | 10 | 37,930 | 4.3 |
| 1 | V3 DECIDE | 4 | 7 | 2 of 12 | 0 | 44,857 | 5.2 |
| 1 | V4 STEPS | 6 | 8 | 3 of 11 | 0 | 37,070 | 3.5 |
| 1 | V5 MINIMAL | 2 | 7 | 7 of 12 | 0 | 34,740 | 3.9 |
| 2 | V2 NEVER again | 6 | 9 | not shown | 9 | 45,258 | 4.8 |
| 2 | V4 STEPS again | 4 | 7 | 7 of 12 | 0 | 38,576 | 3.9 |
| 2 | W1 steps + NEVER + chat | 6 | 8 | not shown | 13 | 42,832 | 5.0 |
| 2 | W2 NEVER, hints shown | 7 | 9 | 6 of 12 | 4 | 43,740 | 4.8 |
| 2 | W3 steps + chat | 6 | 10 | 6 of 10 | 3 | 37,603 | 3.9 |
| 2 | W4 NEVER without chat | **8** | **11** | not shown | 0 | 38,986 | 4.8 |

Paired with the control (same question and repeat), exact McNemar: W4 gained 4, lost 0, p = 0.125; V2 round 1 4/1,
p = 0.375; W2 4/1, p = 0.375. With 12 sessions per row no single comparison is significant.

## What it showed

- **Observed:** the NEVER text won both rounds' ranking (V2 in round 1, W4 in round 2) and scored 28 of 48 over its
  four session sets; the control scored 4 of 12.
- **Observed:** making the agent run the printed hint (ALWAYS, STEPS) raised hint use but not correct answers.
- **Interpretation:** the gain comes from the skill text telling the agent to own its searches and read to the end of
  the asked period, not from the hints or from `--chat`: W2 (hints shown) and W4 (no `--chat`) match or beat V2.
- **Interpretation:** a minimal skill loses the checking rules and answers worst (2 of 12).

## What was not measured

- Questions where no reading on is needed: the set was picked for reading on. The big test on the whole set answers
  that.
- More than two repeats per variant; repeat noise is visible (V2 7 then 6, V4 6 then 4).
- Other agents and models.

## Files

The harness is in [memory-real-r1/harness](../memory-real-r1/harness/README.md): `sv_run.py` (arms, homes, the
estimate and the run), `sv_check.py` (which skill and page each session saw), `sv_table.py` (judging and the
table), `adopt_count.py` (hint shown, noticed and used), `miss_study.py` (the study of misses with the answer
shown), arms in `sv-arms.json`. The study's per-session labels stay private.
