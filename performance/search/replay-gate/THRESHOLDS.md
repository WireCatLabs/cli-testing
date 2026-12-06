# Search replay gate: pass rule

Written on 2026-12-06 before the first run on the slice store. It changes only in its own pull request, with the
reason and the run that showed it. The numbers come from the full-store replay that found the regression (620
distinct calls on the whole v3 corpus: the agents' 519 and the import audit's 102, 2026-12-06), not from any run on
this slice.

## What one run compares

Two builds of wcat (or one wcat with a cli-core put in its place) replay the same calls on copies of one store:

- **baseline**: the last release, as npm has it;
- **candidate**: the build about to be released.

## Checks that fail the gate

| # | Check | Fails when |
|---|---|---|
| 1 | Pages with a person card the query did not name: a `person` hit on page 1 whose name shares no word of 3+ letters with the query | over 5% of the candidate's pages |
| 2 | Sessions with an answer record on a replayed page, per group | the candidate has more than 1 fewer than the baseline in any group |
| 3 | The same, all groups together | the candidate has fewer than the baseline |
| 4 | Calls that end in an error | the candidate has more than the baseline |
| 5 | `--compact` pages over 12,288 bytes | the candidate has more than the baseline |

Why these numbers:

- **Check 1:** on the full store, 3.10.31 had a person card the query did not name on 3 of 620 pages, wcat on
  cli-core 3.14.8 on 340 (55%), and cli-core PR #3772 on 5. 5% sits far from both sides.
- **Checks 2 and 3:** a group holds 8 to 51 sessions. One session that moves either way is within what a ranking
  change does to near ties, so one loss per group is allowed while the total must not fall. On the full store,
  PR #3772 lost one right held-out session and gained 12 others.
- **Check 5:** an absolute cap fails every build today: one page (a long note) is about 70 KB in each of them. The
  check stops it getting worse. The 12,288-byte cap itself is WC-SRCH-9.

## Reported, not gated

- Pages where one kind holds 6 or more of the 10 hit lines. A fair page may do that when only one kind is near the
  query, and wcat prints no score to tell the two apart. On the full store the fix raised this count (29 to 184)
  because mails took the places of short person, payment and event cards.
- Median characters and lines per page, median seconds per call. Call time on a shared CI runner is noise.

## Answer records

A session counts as seen when any of its calls prints a mark of one of its answer records:

- its file name, mail thread or message id (8+ characters), or its time to the minute when no other corpus record
  has that minute;
- or a run of 6 of its words that no other corpus record holds.

This is the strict "seen" of the v3 benchmark's harness (wcatbench `evidence_seen_strict`, on the v3 round's branch,
not yet on wcatbench `main`), with the marks worked out once and saved in `slice/answers.json`, so the gate needs no
corpus.

## Acceptance of the gate itself

Before it gates a release, on the slice store:

1. baseline wcat 3.10.31 (cli-core 3.14.5), candidate wcat 3.10.33 (cli-core 3.14.8): the gate must **fail**.
2. baseline wcat 3.10.33, candidate wcat 3.10.33 with cli-core PR #3772 (`7b31340e`) in place of 3.14.8: the gate
   must **pass**.

If run 1 passes, the slice is too small: grow it (2,000 records, then 4,000, then the whole 1x corpus) and write
down the size that made the regression show.

## Amendment 1 (2026-12-06, 04:55 CET): first calls and the newest record

Written after acceptance run 1 had run on checks 1 to 5, and before run 2 had any result. Two reasons from the same
night, both outside this gate's data:

- Counting an answer seen in *any* call of a session hid a real loss. cli-core 3.15.1 (#3772) pushed a short chat
  message that corrects an older mail off page 1 on broad queries, while the older mail stayed
  ([cli-core #3779](https://github.com/WireCatLabs/cli-core/issues/3779)). An agent that stops after two or three
  calls and follows "the latest record wins" then answers with the old version.
- Held-out sessions leave the published set. An agent's search often repeats its question's words, and held-out
  questions stay private. They still choose which records the slice holds. The groups are now dev-right, dev-wrong,
  audit-exact and audit-para.

New checks:

| # | Check | Fails when |
|---|---|---|
| 6 | Sessions with an answer record on page 1 of one of their first k calls (k = 1, 2, 3), all groups | the candidate has more than 1 fewer than the baseline, for any k |
| 7 | Sessions whose answer records have more than one timestamp, where the newest was on page 1 of one of the first 3 calls | the candidate loses any such session the baseline showed |

Check 7 allows no loss because a lost correction makes the agent's answer wrong, not later. It lists the session
ids it lost. The counts of the newest record within 1, 2 and 3 calls over all sessions are reported, not gated.
