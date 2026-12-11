# `later:` under a hit: when to show a chat's next message

Run 2026-12-11. It follows [later](../later/README.md), which put `later` under the first `search all` hits.

## Why it was run

Under each of the first 5 hits, `wcat search all --compact` prints the next newer message of the hit's chat as a
`later:` line. The line exists because the next message in a 1:1 chat or a small group often holds the answer or a
correction ("latest record wins").

In an outreach test on the owner's store, agents searched big public Telegram groups for people who need a service
("ищу дизайнера"). There the next message was mostly unrelated: an advert posted right after a job post.

**The question.** Which rule shows the next message only where it can matter, without losing a case where the answer
or the correction is in the `later:` line only?

**The decision it fed.** Which gate to build in cli-core's `later` (local branch `feat/later-gate`, on #3918). Rule of
acceptance, set before the counts: zero lost "answer only in a later line" cases on every benchmark, then bytes saved
on group-heavy queries.

## Rules evaluated

The gate applies only to the "next message in the chat" source of `later`. Records that share rare words with the
hit, the last mail of its thread and the newest document under its title are not touched.

A next message is shown when:
- **always (today)**;
- **1:1**: the chat is a dialog or the owner's saved messages;
- **(a)**: it replies to the hit;
- **(b)**: it comes from the hit's sender;
- **(c)**: it comes from the owner;
- **(d) N min**: it came within N minutes of the hit;
- **group ≤ K**: the chat is a group of at most K members.

## Setup

- **Scripts**, all in this folder:
  - [gate.py](gate.py) reads saved `--compact` pages and the store (read-only, `immutable=1`). It finds which
    `later:` lines are the chat's next message, and which hold an answer that is not also a hit. Then it counts what
    each rule would hide. stdout gives totals only; the per-line rows go to a private file (mode 600).
  - [pages.py](pages.py) saves one page per question. It runs on a store copy, with no network (`bwrap
    --unshare-net`) and no D-Bus.
  - [compare.py](compare.py) compares page folders: bytes, `later:` lines, and whether the hits come back in the same
    order.
  - [r3_keys.py](r3_keys.py) and [sf_keys.py](sf_keys.py) map a set's evidence to store refs.
  - [fixture.ts](fixture.ts) and [fixture-questions.json](fixture-questions.json) build the job-group fixture and
    hold its 5 queries.
- **Builds.** "Before" is wcat on cli-core #3918's head (`3c26f87`), the page agents get now. "After" is the same
  install with cli-core's `dist` replaced by the `feat/later-gate` build (`0e878e4`, based on `3c26f87`).
- **Query.** The question as written, `wcat search all '<question>' --compact`, default page (20 hits). Agents type
  their own queries, not the question; this check does the same as the owner's earlier page checks.
- **Machine.** Linux, AMD Ryzen AI 9 HX 470, 59 GB RAM, shared with another benchmark run.

### Data

| Set | What | Questions | Answer keys used |
| --- | --- | ---: | --- |
| Owner's real benchmark (private) | Telegram store, 954,242 messages in 376 chats | 65 | answer messages, resolved before this run |
| memory-r3 held-out 1–3 ([round 3](../../../agents/memory-r3/README.md)) | synthetic: Slack, WhatsApp, Telegram, mail, notes | 99 | 78 of 81 message and mail sources found in the store |
| Replaced-facts pilot ([stale-facts](../README.md)) | synthetic: 4 chains in chats and mail | 10 | the 6 records that replaced the old fact |
| Job-group fixture ([fixture.ts](fixture.ts)) | synthetic: one group of 48,000 members with 40 job posts, each followed by an advert, a reply or the poster's own line; one 1:1 chat where the next message is the answer | 5 | none: bytes only |

The owner's data stays on this machine. The saved pages and per-line rows are private. Only the totals below are
published.

The stale-facts [simple check](../simple-check/README.md) was not rerun: its store is gone. All its chats are 1:1
SMS chats, so the gate keeps every one of their next-message lines.

## Results

### The owner's real benchmark (totals only)

On the 65 pages saved with the #3918 build there are 298 `later:` lines. 294 of them are the chat's next message:
- 249 in groups;
- 42 in dialogs;
- 3 in channels.

The answer was in a `later:` line only, and not a hit, on 9 lines of 7 questions. All 9 were the chat's next message:
- 7 in dialogs (5 of them the owner's own message);
- 1 in a group that replied to the hit;
- 1 in a group from the hit's own sender.

| Rule: the next message shows when | lines hidden | bytes hidden | of page bytes | answer-only lines lost |
| --- | ---: | ---: | ---: | ---: |
| always (today) | 0 | 0 | 0% | 0 |
| 1:1 or (a) or (b) or (c) | 148 | 37,568 | 4.7% | 0 |
| 1:1 or (a)(b)(c) or (d) 5 min | 67 | 18,494 | 2.3% | 0 |
| 1:1 or (a)(b)(c) or (d) 15 min | 43 | 11,454 | 1.4% | 0 |
| 1:1 or (a)(b)(c) or (d) 60 min | 20 | 5,378 | 0.7% | 0 |
| 1:1 or group ≤ 10 senders or (a)(b)(c) | 145 | 36,381 | 4.5% | 0 |
| 1:1 or group ≤ 50 senders or (a)(b)(c) | 139 | 34,081 | 4.3% | 0 |

The pages total 801,591 bytes.

**Over every saved page.** 1,276 pages of every build in that benchmark folder, the same 65 questions, show the same
picture:
- 5,848 `later:` lines, 5,748 of them next messages;
- 167 answer-only line instances, all on the same 7 questions;
- "1:1 or (a)(b)(c)" loses none of them and hides 2,897 lines (7.3% of page bytes).

**Group size is unknown here.** The store knows no member count for any of its 376 chats, so "group ≤ K" used the
count of distinct senders stored. With that count, a K from 3 to 50 changes the bytes saved by at most 0.4 points and
loses nothing.

**These numbers are computed from the saved pages, not observed with the gate.** gate.py takes the #3918 pages and
removes the lines each rule hides. The owner's pages were not run again with the gate build.

When the gate hides a next message, another `later` record could take its place, because the cap is 2 per hit. The
computation ignores that. On the synthetic sets, the rerun with the gate build lost exactly the lines gate.py
predicted: 129 `later:` lines became 89, the 40 hidden. So the computed numbers are likely exact.

### Synthetic sets, before and after the gate build

| Set | pages | answer only in a later line, before | after | bytes before | bytes after | change | same hits in order |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| memory-r3 held-out | 99 | 1 | 1 | 924,734 | 918,991 | -0.6% | 99 of 99 |
| replaced-facts pilot | 10 | 0 | 0 | 44,636 | 43,734 | -2.0% | 10 of 10 |
| job-group fixture | 5 | - | - | 27,587 | 23,203 | -15.9% | 5 of 5 |

memory-r3 has 100 next-message lines on its pages: 45 in dialogs and 55 in groups. The gate hides 40 of the group
lines. Its one answer-only line is in a dialog, and the gate keeps it. The replaced-facts pilot has 21 next-message
lines, and the gate hides 7.

The synthetic groups are small: from 4 to 53 distinct senders. So a size rule changes more here than on the owner's
store:

| Rule (size = distinct senders stored) | memory-r3 lines hidden | of page bytes | replaced-facts lines hidden |
| --- | ---: | ---: | ---: |
| 1:1 or (a)(b)(c), size unknown gated (built) | 40 | 0.6% | 7 |
| 1:1 or group ≤ 5 or (a)(b)(c) | 36 | 0.5% | 0 |
| 1:1 or group ≤ 10 or (a)(b)(c) | 26 | 0.4% | 0 |
| 1:1 or group ≤ 20 or (a)(b)(c) | 8 | 0.1% | 0 |

None of these rules lost an answer-only line.

A line the gate hides can still read like a correction. In memory-r3's trail-running group, "Parking is £37" is
followed by another member's "Wasn't it 35?", with no reply mark. No question needed it, but the gate hides that kind
of line in any group of unknown size.

The first 99-page run with the gate build was disturbed by the other benchmark on the machine:
- 3 pages were killed (exit 137);
- 3 pages took over 100 s and came back with other hits.

Those 6 pages were run again one at a time, and the table holds that rerun.

The first version of [gate.py](gate.py) did not decode escaped refs (`whatsapp%3A…`). It counted WhatsApp next
messages as "other" and missed one key. The numbers above are from the fixed script. The owner's Telegram refs have no
escapes, so the owner's numbers did not change.

The job-group fixture, query by query:

| Query | bytes before | bytes after | change | `later:` lines before | after |
| --- | ---: | ---: | ---: | ---: | ---: |
| ищу дизайнера | 6,247 | 5,371 | -14.0% | 5 | 1 |
| кто ищет дизайнера интерфейсов на приложение | 6,389 | 5,513 | -13.7% | 5 | 1 |
| дизайнер упаковки | 2,516 | 1,587 | -36.9% | 5 | 0 |
| дизайнер карточек товаров для маркетплейса | 6,188 | 5,361 | -13.4% | 5 | 1 |
| кого мне советовали как дизайнера для сайта студии | 6,247 | 5,371 | -14.0% | 5 | 1 |

The one line left is the 1:1 chat's answer ("Да, напиши Оле, @olya_design…"). It stays under its hit on every page
where that hit is in the top 5.

## What it showed

1. **The gate that passes is "1:1 or (a) or (b) or (c)".** Show the next message in a 1:1 chat. Elsewhere, show it
   only when it replies to the hit, comes from the hit's sender, or comes from the owner. It lost no answer on any
   benchmark.
2. **It saves little on a mixed page and more on a group page.**
   - The owner's pages: about half the next-message lines, 4.7% of page bytes.
   - Synthetic sets: 0.6% to 2%.
   - A job-group page: 14% to 37%.

   Only the first 5 hits get `later`, so a 20-hit page cannot lose more than 5 lines.
3. **(d) only gives savings back.** A time window kept lines no answer needed. In a busy group, a message 2 minutes
   later is still usually someone else's post.
4. **Group size could not be tested on real data.** The member count is unknown for every chat of the owner's
   benchmark store, which was built from an export.
   - **What the build does.** It shows every next message in a group known to have at most 10 members, because a
     family or team chat answers without replying. A group of unknown size is gated, because that is the case measured
     here with zero loss.
   - **What a live store holds (from the code, not measured).** tg-cli's chat list fills the count from the chat
     itself (`groupMembersCount` in `src/telegram/map.ts`). A basic group carries it. A supergroup usually does not; only
     its full info does. So a small basic group would be known and kept, and a big public supergroup would mostly be
     unknown and gated. A small supergroup would be gated too.
   - **Which way to go is the owner's call.**

## What was not measured

- **Agents.** No agent answered from the gated pages. The count is whether the answer is on the page, not whether an
  agent uses it.
- **Few positive cases.** The owner's benchmark has 7 questions whose answer is only in a later line, and the
  synthetic sets have 1. Zero loss on 8 is not a rate.
- **A correction from another member without a reply mark.** In a group of unknown or large size, the gate hides it.
  No benchmark question needed one, but they exist (see "Wasn't it 35?" above).
- **Agents' own queries.** Every page was searched with the question as written.
- **memory-r2.** Its store was not kept, so it was not rerun.
- **Big real groups with replies.** The owner's benchmark has no question about a big public group. The job-group
  fixture is synthetic, written for this check.
- **Rare-word `later:` lines.** These can be noise in big groups too. They were left alone, because they carry the
  corrections the first `later` check was built for.
