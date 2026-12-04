# Memory round 3: an agent with wcat on a synthetic English archive (corpus v3)

**Status: draft, no results yet.** Setup, data gates and the WireCat findings from the build are written. Every
result table below is a TODO until held-out batch 1 has run and been judged. Nothing on this page may be quoted as a
result. As of 2026-12-04 21:00 CET the full 1x corpus is not written yet: it waits for the owner's go. The round's
harness PR: TODO.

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
- **10x was a different archive** with its own questions, so 1x and 10x could not be compared.
- **Held-out questions were reused** across tuned wcat versions, and some rows were judged on separate sheets.
- **Mem0 stored raw messages** with its fact extraction off, so it was not Mem0 at its best.
- **Memory Bank measured an empty store**, because the harness removed the sources its bank points to.

**The question.** Does an agent with wcat answer better than the same agent with the memory tools people use, from
one person's realistic multi-source archive that is too big to read whole?

**The decision it feeds.** Whether a lead over Mem0 can be claimed on an English, multi-source archive at 1x, and
later whether it holds as noise grows 10 times. The outcomes and their wording were written before any run:

| Primary test | What the page will say |
|---|---|
| wcat-b ahead, p < 0.10 | wcat-b answers better than Mem0 at its default on this archive, at 1x |
| Mem0 ahead, p < 0.10 | Mem0 at its default answers better. The gap goes to the owner with the transcripts |
| no rejection | not distinguishable on N answerable questions, no lead claim |

The wording says "at its default" because it was written before the owner chose to run Mem0 on his own model key.
Mem0 still runs with extraction on and no custom instructions, and the page will name the model.

**The claim it can carry.** "Same-generator held-out" on one synthetic English persona. One world and one ledger
generator made both the dev and the held-out questions. It does not show that wcat works on anyone's real archive.

## Setup

### The persona and the archive

- **Who.** One invented person: head of customer operations at a B2B software company of about 180 people, based in
  the UK, with two children and a seat on a running club's committee. A work life and a private life, both in
  English.
- **Time.** Records from 2024-12-01 to 2026-11-30. "Now" is **Monday 30 November 2026, 09:30 Europe/London**.
  Nothing is dated after it. Every session gets the line "Today is Monday 30 November 2026." and runs with
  `TZ=Europe/London`, so relative dates ("last week") resolve the same for every row.
- **Mix.** Modelled on public numbers where they exist (mail and chat per worker per day, meetings per week, payments
  per month, personal file collections) and labelled hypotheses where none exist. Work and private records are not
  rebalanced, the world makes them as they come (50.6 % work on the planned 1x specs of 2026-12-04 afternoon, TODO:
  the share on the written corpus). Questions are split 50/50 between work and private.
- **Sizes.** 1x first. By the generator's plan it holds **about 5,600 records** (5,587 on the specs of 2026-12-04
  afternoon. TODO: measured count and o200k tokens after the full write). The design planned about 3,800 records. It grew because every kind needs enough records that carry no fact,
  so that a fact-bearing record is not rare enough to stand out. The target is at least 1.0M o200k tokens, above
  gpt-5.6-terra's largest window (872K tokens). **10x comes later**: the same 1x records plus whole added units in
  every kind, the same questions, about 28,000 records and at least 8.5M tokens.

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

### Writers

- **World plan** (people, organisations, about 100 storylines): Claude.
- **Corpus text:** Codex with gpt-5.6-terra, 20 calls at once, on the owner's subscription. Claude takes over only
  while Codex is at its limit. In the pilot Codex ran at 20 workers with 0 errors and the fallback was never used.
  The writer is recorded per batch, and scores per writer are shown as a descriptive split only.
- **Automated mail, payments, call logs and calendar series:** scripts, from typed templates.
- **Questions:** dev by Codex, held-out by Claude, with different prompt text and different halves of the style cards.
  The question writer sees the fact's structured fields only, never a record's text, so it cannot reuse the
  evidence's words. This is a named deviation (DEV-Q) from [AGENT-TESTS](../../../docs/dev/AGENT-TESTS.md#questions),
  where the second writer sees the source message. A third call adds typos, dictation errors and misremembered
  details. One ask per question.

### Question sets

Storylines are split between dev, held-out and spare before any question is written. At most 3 held-out questions come
from one storyline.

| Set | Answerable | Unanswerable | Use |
|---|---:|---:|---|
| dev | 60 | 10 | pilot sessions and the 1x go/no-go. wcat may be fixed on it |
| held-out batch 1 | 40 (20 work, 20 private) | 7 | **the primary test**, run once on the frozen version |
| held-out batch 2 | 20 (10 work, 10 private) | 3 | sealed with batch 1, run right after it, reported alone and pooled (60) as a secondary result |
| easy stratum | 15 | | questions the keyword gate removed, in their original form, run after batch 1 on wcat-b, the primary rival and the ceiling, reported apart, never tested |
| spare | 15 | | top-ups when a key is dropped, drawn by a pre-registered seed |

Unanswerable questions come in four kinds: the subject is only in a look-alike project, it was never discussed, it
was discussed without that detail, or it was planned and cancelled before the detail existed. They are reported apart
from answerable ones in every table.

Every question then passes three gates before it is sealed:

- **Answer leak.** A model of the other family gets the question with no archive. A question it answers in full is
  replaced.
- **Keyword gate.** BM25 over every record at the size: the evidence may be the top hit for at most 25 % of a set and in
  the top 5 for at most 50 %. Rewrites are capped at 20 % of a set and reported apart. The rank of each question's
  evidence is kept, so accuracy can be shown by overlap bucket.
- **Key audit.** An auditor of the other family reads the question, the key and snippets around every plausible hit
  and says whether another answer is possible. A doubtful key becomes a listed trap or is replaced from spares.

Held-out sets, the ledger and the specs are stored sealed (file mode 600) with a sha256 per set. Agents that fix wcat
never get their paths.

### Contestants

| Row | What the agent gets | Ranked |
|---|---|---|
| wcat-b | `@wirecat/wirecat` 3.10.24 (cli-core 3.12.10) with files-cli 0.6.8, frozen 2026-12-04 17:14 CET before the round's wcat-b store build (earlier pilot builds ran on 3.10.21). Its own skill (`wcat skill install --for all`), local EmbeddingGemma. It may also call the CLIs the store was built with (`slk`, `tg`, `mail`, `files`, `zm`) with their read verbs, and each call counts | yes, primary |
| Mem0 | Hosted Mem0, a new organisation, extraction on, no custom instructions, one add per unit in date order (about 3,000 adds at 1x by the specs). It runs on the owner's own model key, so the row is named after that model. **Model: TODO, named by amendment before the build.** Extraction cost is measured on a 20-unit paid pilot and told to the owner first | yes, primary rival |
| Mem0 storing raw messages | the same units with extraction off | only if the Mem0 row fails its store check, and never the primary |
| Memory Bank | dapi/memory-bank at e1b428d, curated by one Codex session from the native files, with the native files kept read-only beside the bank in `raw/` (the "bank beside its sources" setup the Memory Bank audit recommended) | yes |
| OpenViking | OpenViking 0.5.6, local, one Markdown file per unit | yes, only if a timed pilot build extrapolates to 3 hours or less at 1x (round 2's rate gives about 4.5 hours, so the pilot decides) |
| ceiling | the native files read-only, with grep, rg, jq, pdftotext and Python with python-docx and openpyxl | never. "Ceiling, not a tool people use" |
| gate-key | only the question's evidence records, in one file | control, never ranked |
| gate-none | no memory | control, never ranked |
| empty-store | wcat-b's home, skill and prompt over a wcat store with no data | trivial row, never ranked |
| trivial-idk | no session. Every answer is "I don't know." | trivial row, never ranked |

If the Mem0 row fails its store check, the primary test moves to OpenViking. Rivals that are slow to build
(OpenViking, Hindsight, Graphiti, Zep) never block publishing batch 1. Each joins later as its own dated addition,
judged on the same joint sheets.

Pinned CLI versions in the wcat-b install: zoom-cli 0.86.8, tg-cli 0.144.3, mail-cli 0.43.3, whatsapp-cli 0.55.2,
slack-cli 0.8.1. The last four are the newest on npm and have no release on cli-core 3.12.8 or later (see
[WireCat findings](#wirecat-findings-found-while-building)).

**Store check before any session** ([setup gates](../../../docs/dev/BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored)).
For every row: at least 90 % of the answerable keys' values readable from the store itself, stored volume against the
corpus, every evidence and trap record found in the store, and 3 oracle queries with the evidence's own words that
return the evidence for at least 2. On the pilot (round 10) wcat-b, the ceiling and Memory Bank passed all four. The
bank alone, without its sources, held 23 of 164 checkable keys, so Memory Bank answers from its sources, as it ships.

### Agent and prompt

- **Agent.** Hermes v0.23.4 (commit `8fc03744`) with gpt-5.6-terra on the Codex subscription, toolsets
  `terminal,skills`, turn cap 25, in a jail with no network but the model's host. Hermes' own system prompt still tells
  the agent to retry and batch searches, the same text for every row.
- **Prompt** `r3-1`. The as-of line, one line on the memory tool, the question, then "Answer briefly and name the
  source: who wrote or said it, when and where. If you did not find it, say so." No search procedure.
- **Budget.** Memory calls are counted from the transcript. 4 orientation calls are free, the 11th memory call is
  refused. An output over 3,000 o200k tokens counts one call per 3,000 tokens of what the model actually saw.

### Judges

- Two blind judges on one frozen rule text: Claude (Claude Code headless, `opus`) and GPT (Codex CLI 0.172.0,
  gpt-5.6-terra, effort medium).
- **Joint sheets.** One sheet per question and run holds every row's answer, shuffled, with tool names, ids and paths
  masked. Rows judged on separate sheets are never compared.
- **Controls inside every sheet.** Two planted answers that are on topic but wrong, each must score "not correct". A
  "stale" verdict marks an older value given as the current one, and it is reported as its own error column.
- **Splits.** A run is correct when both judges say so. A split goes to a third read, logged with reader and reason.
- **Owner check.** The owner grades 10 blind items from batch 1 (judge splits first). Each judge's agreement is
  reported as "x of 10", a small check that changes no verdict.

### Statistics, fixed before any session

- **Outcome per question and row:** correct in at least 2 of 3 runs. "Partial" counts as wrong.
- **Primary test:** exact McNemar, two-sided, wcat-b against Mem0, on the 40 answerable questions of batch 1, at
  p < 0.10. Only if it rejects, the other rivals follow with Holm at family alpha 0.10 (OpenViking, then Memory Bank).
- **Power on 40 questions:** a 20-point gap is found with power 0.69, 0.57 and 0.49 at discordance 0.30, 0.40 and 0.50,
  a 15-point gap with 0.43 to 0.31. Pooled 60: 0.88 to 0.67 for 20 points. So a gap under about 20 points will most
  likely read "not distinguishable". The design planned 120 questions for 15 points, and the owner chose speed.
- **Sensitivity:** an arc-clustered sign-flip permutation test beside each McNemar test. It does not decide.
- **Secondary, descriptive:** per-question mean correctness over 3 runs, pass^3 (right in all 3 runs), the share of
  flaky questions (right in 1 or 2 of 3), and accuracy by the BM25 rank bucket of the evidence (1, 2-5, 6-30, 31 or
  not found).
- **Scores reported:** accuracy on answerable questions, right within 5 calls, right within 2 calls, evidence seen by
  call 5, unanswerable right, unanswerable confidently wrong.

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

**Decision, 20:49 CET.** Write the full 1x on the fixed code and make **G8, the checks on the full 1x corpus, the
binding gate**: GV-1 as amended, and GV-3 both per stratum and pooled across strata. A G8 failure is fixed in code and
the affected kinds are rewritten, not patched unit by unit. The pilot was a smoke test of the pipeline, the full
corpus is where the gate counts. The write had not started by 21:00 CET, it waits for the owner's go. TODO: G8
result.

### Gate amendments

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

TODO: any amendment made after the full 1x write, with its time and reason.

## WireCat findings found while building

Found while importing the corpus into the pinned CLIs, before any session.

| Finding | Seen in | Status |
|---|---|---|
| `wcat search all` did not search Slack ("not searched: unknown provider"), and `--source slack` refused | wirecat 3.10.21 (cli-core 3.12.4) | fixed in 3.10.24 (cli-core 3.12.10), checked by a probe on the export |
| Bank and card transactions were searched by their import time. The statement date was only in the title | wirecat 3.10.21 | fixed in 3.10.24: the search time is the statement date at 12:00 UTC, checked by a probe |
| Cancelled calendar events were dropped on import, one expected miss per size | wirecat 3.10.21 | fixed in 3.10.23 (cli-core 3.12.8), checked by the import check |
| files-cli could not read `.xlsx` written by openpyxl (valid files, absolute relationship targets) | files-cli 0.6.6 | reported fixed in 0.6.8, not checked here: the exporter now writes `.xlsx` with XlsxWriter, as Excel does |
| Offline, every PDF is skipped ("needs unpdf, which is not installed") unless the engine was installed online beforehand | wirecat 3.10.21 and later | open. The store build copies a pre-installed engine in |
| `slk … conversations rebuild` hit the CLI's time limit (exit 9) once. The rerun took 2.6 s | slack-cli 0.8.1 | open. The build retries a timed-out rebuild |
| tg-cli 0.144.3, mail-cli 0.43.3, whatsapp-cli 0.55.2 and slack-cli 0.8.1 have no release on cli-core 3.12.8 or later (they use 3.12.2, 3.12.0, 3.12.0 and 3.9.0) | npm, 2026-12-04 | open. The newest on npm is used |
| Word search does not find cancelled calendar events. `wcat events list` does | wirecat 3.10.23 | open, a known limit, not rechecked on 3.10.24 |
| zoom-cli refuses real Zoom download names (`GMT…_Recording.transcript.vtt`) | zoom-cli 0.86.7, 0.86.8 | open. Files use zoom-cli's own naming, by start time |
| An all-day event is stored at midnight in the machine's time zone | wirecat 3.10.21 | open, not rechecked on 3.10.24. Sessions run with `TZ=Europe/London` |
| Imports build no conversations. A messenger profile needs `conversations rebuild`. WhatsApp imported as records has no profile, so it gets none | wirecat 3.10.21 | open. The build runs the rebuild for every Telegram and Slack profile |
| `wcat search <query>` is refused, only `wcat search all <query>` works | wirecat 3.10.21 | open, not rechecked on 3.10.24 |
| Import, config and sync verbs refuse `--credential-storage file` | wirecat 3.10.21 | open, not rechecked on 3.10.24 |
| Mail PDF attachments are indexed: search finds text that is only in the attachment | wirecat 3.10.21 | works. Attachment-only evidence is allowed |

## Results

**TODO. Nothing has run.** Each table is filled from the run folder by the round's report code, never by hand.

### Store builds at 1x

| Row | Build time | Cost | Size | Store check (coverage, volume, records, oracle) |
|---|---|---|---|---|
| wcat-b | TODO | TODO | TODO | TODO |
| Mem0 (model TODO) | TODO | TODO | TODO | TODO |
| Memory Bank | TODO | TODO | TODO | TODO |
| OpenViking | TODO (runs only if the timed pilot extrapolates to 3 h or less) | TODO | TODO | TODO |
| ceiling | none | $0 | TODO | TODO |

### Held-out batch 1, 1x (primary)

Answerable questions only (40), outcome = correct in at least 2 of 3 runs, both judges.

| Row | Accuracy | Right within 5 calls | Right within 2 calls | Evidence seen by call 5 | Mean over runs | pass^3 | Flaky share | Stale given |
|---|---|---|---|---|---|---|---|---|
| wcat-b | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| Mem0 | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| Memory Bank | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| OpenViking | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| ceiling (never ranked) | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| gate-key (control) | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| gate-none (control) | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| empty-store (trivial) | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO |
| trivial-idk (trivial) | TODO | | | | | | | |

### Primary test

| Comparison | Only wcat-b right | Only rival right | Exact McNemar p | Permutation p (by storyline) | Verdict at p < 0.10 |
|---|---|---|---|---|---|
| wcat-b vs Mem0 | TODO | TODO | TODO | TODO | TODO |
| wcat-b vs OpenViking (only if the primary rejects, Holm) | TODO | TODO | TODO | TODO | TODO |
| wcat-b vs Memory Bank (only if the primary rejects, Holm) | TODO | TODO | TODO | TODO | TODO |

### Unanswerable questions, batch 1

| Row | Right "not found" | Confidently wrong |
|---|---|---|
| every row | TODO | TODO |

### By evidence overlap with the question (BM25 rank bucket), descriptive

| Row | rank 1 | 2-5 | 6-30 | 31 or not found |
|---|---|---|---|---|
| every row | TODO | TODO | TODO | TODO |

### Judges

| Judge | Planted wrong answers caught | Agreement with the owner (of 10) | Splits sent to a third read |
|---|---|---|---|
| Claude | TODO | TODO | TODO |
| GPT | TODO | TODO | TODO |

### Later stages

- Held-out batch 2 alone, and pooled with batch 1 (60 answerable): TODO.
- Easy stratum (15 gate-removed questions): TODO.
- Cost per row (input tokens, seconds, memory calls per question): TODO.
- Results per writer (Codex or Claude), descriptive: TODO.
- 10x on the same version and questions, under the drop rule: TODO.

## Limits and what was not measured

TODO after the results: what the numbers do not show, from the transcripts and judge splits.

Already known:

- **One persona.** One invented UK office worker with a family. The messenger-heavy and office-heavy personas in the
  design were not built.
- **Synthetic data.** Written by language models from one world plan. Held-out questions guard against tuning to the
  questions, not against tuning to how this generator writes facts. Only a test on real archives answers that.
- **English only.** The Russian step reuses the world and the ledger later, with its own checks.
- **10x later.** 1x runs first. 10x runs afterwards on the same wcat version and questions, so a change between sizes
  can be read as a scale effect.
- **Slow rivals later.** Hindsight, Graphiti and Zep are not in batch 1. OpenViking joins only if its build fits.
- **40 questions.** A gap under about 20 points will likely not be distinguishable.
- **Mem0 on the owner's model key**, not on Mem0's own unnamed default model (the owner's choice). The model is named
  on the page, and Mem0 with another model may answer differently.
- **Data gates are pre-registered but were amended on the day** (table above). Every change is listed with its reason,
  and all were made before the full 1x write.
- **The style of synthetic text.** Three blind readers judged 30 % to 48 % of pilot records generated. By round 10 they
  could not pick evidence from noise, but the text is still not a real archive.
- **One agent and one model.** Hermes with gpt-5.6-terra only. Hermes' system prompt asks for retries and batched
  searches, the same for every row.
- **No scanned PDFs, images, voice notes or video**, only their file names. No MAX, Teams, Notion or live sync paths.
