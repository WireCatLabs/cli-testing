# `later:` under a hit: when to show a chat's next message

Run 2026-12-11. It follows [later](../later/README.md), which put `later` under the first `search all` hits.

**Where it ended.** The owner chose ruling C for groups whose member count is unknown: size the group by the senders
of its last 20 messages up to the hit. See [Ruling C](#ruling-c-size-a-group-by-its-recent-senders). It loses no
answer on any set, shows the small group's unmarked correction, still gates a big job group, and its query costs
about 0.01 ms. The rest of this page is the first round, which gated every group of unknown size.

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
    hold its 5 queries. `--no-count` builds the group with no member count, for ruling C.
  - [size_cost.py](size_cost.py) times ruling C's size query on a store (read-only) and prints totals only.
  - [paired_time.py](paired_time.py) times two builds' searches, paired per question.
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

A line the gate hides can still read like a correction. In memory-r3's trail-running group, another member's
"Wasn't it 35?" comes with no reply mark. **Correction (2026-12-11):** an earlier version said it follows "Parking is
£37". On the page it sits under "Sounds like a calf strain to me." (question qdd78b0f0); "Parking is £37" comes two
messages later. No question needed it, but the gate hides that kind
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
   - **The owner chose C**: estimate the size from the store. See [Ruling C](#ruling-c-size-a-group-by-its-recent-senders).

## What was not measured

- **Agents.** No agent answered from the gated pages. The count is whether the answer is on the page, not whether an
  agent uses it.
- **Few positive cases.** The owner's benchmark has 7 questions whose answer is only in a later line, and the
  synthetic sets have 1. Zero loss on 8 is not a rate.
- **A correction from another member without a reply mark.** In a large group, the gate hides it. No benchmark
  question needed one, but they exist (see "Wasn't it 35?" above). Under ruling C a group of unknown size with few
  recent senders shows it.
- **Agents' own queries.** Every page was searched with the question as written.
- **memory-r2.** Its store was not kept, so it was not rerun.
- **Big real groups with replies.** The owner's benchmark has no question about a big public group. The job-group
  fixture is synthetic, written for this check.
- **Rare-word `later:` lines.** These can be noise in big groups too. They were left alone, because they carry the
  corrections the first `later` check was built for.

## Ruling C: size a group by its recent senders

Run 2026-12-11, after the owner's ruling. The first round gated every group of unknown size. That hides a member's
correction without a reply mark in a small supergroup, and Telegram supergroups usually have no stored member count.
The owner chose C: when the member count is unknown, estimate the size from the store.

### The rule, written before the measurement

Written before any window count was read on the owner's store or around a benchmark hit. Already seen at that point:
the senders among the latest 20, 50, 100 and 200 messages of each memory-r3 group (the trail-running group: 6, 11,
21, 35).

The next message in the hit's chat stays when any of these holds:
1. the chat is a dialog or the owner's saved messages;
2. the chat is a group with a stored member count of at most 10;
3. the chat is a group with no stored member count, and its last N messages up to the hit come from at most 10
   senders. The size is read once per chat per page, at that chat's best-ranked hit;
4. it replies to the hit, comes from the hit's sender, or comes from the owner.

Channels and chats of unknown kind keep rule 4 only. A channel's posts all have one sender, so a sender count would
call every channel small.

- **Fixed in advance:** the threshold is 10, the member-count threshold, not tuned. N is 20, 30 or 50 messages. A
  window in days was not a candidate, because its cost grows with the group's traffic.
- **Gates, all must hold:**
  - G1: no lost "answer only in a later line" on every set;
  - G2: memory-r3's "Wasn't it 35?" is shown;
  - G3: the job group with no member count stays gated;
  - G4: the query costs at most 1 ms, and search time is not noticeably worse.
- **Pick:** the largest N that passes, because it is closest to the group's real size.

### The pick: N = 20

| N | senders at the "Wasn't it 35?" hit | G2 |
| ---: | ---: | --- |
| 20 | 8 | shown |
| 30 | 11 | hidden |
| 50 | 14 | hidden |

So 20 is the only candidate that passes G2. The margin is 2 senders.

### Results with N = 20

**Lines hidden.** A next message is hidden only when rules 1 to 4 all fail. Computed with [gate.py](gate.py)
`--window`:

| Set | next-message lines | hidden, first round | hidden, C | of page bytes, C | answer-only lines | lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Owner's 65 pages (#3918, `3c26f87`) | 294 | 148 | 43 | 1.3% | 9 | 0 |
| Owner's 1,276 saved pages of every build | 5,748 | 2,897 | 828 | 2.0% | 167 | 0 |
| memory-r3 held-out, 99 pages (`3c26f87`) | 100 | 40 | 2 | 0.0% | 1 | 0 |
| Replaced-facts pilot, 10 pages | 21 | 7 | 0 | 0% | 0 | 0 |

With N = 30 the owner's 65 pages would hide 84 lines (2.7%), and with N = 50, 114 lines (3.6%).

**Observed with the C build.** These pages were run with the C build and with #3918's current head (`8f4d9fa`):

| Set | pages | `later:` lines, base | C | bytes change | same hits in order | answer-only lines lost |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Owner's 65 questions, real store | 65 | 298 | 255 | -1.3% | 65 of 65 | 0 of 9 |
| memory-r3 held-out | 99 | 99 | 98 | -0.0% | 99 of 99 | 0 of 0 |
| Job group with no member count | 5 | 25 | 5 | -15.7% | 5 of 5 | - |

- **Owner's pages.** The C pages hid exactly the 43 lines (10,321 bytes) the computation predicted.
- **memory-r3.** Same 99 questions, but the hits differ from the first round's pages on most of them. The base build,
  the store copy or the models could each explain that; the cause was not checked. So both columns here are from this
  round. The C build hid 1 line, as predicted, in a group whose last 20 messages had 11 senders. "Wasn't it 35?" is a
  `later:` line under "Sounds like a calf strain to me." on the C page.
- **Job group.** The group has no member count. Its last 20 messages have about 20 senders, so it is gated as in the
  first round. Under the five queries, `later:` lines dropped from 25 to 5. The one line left on each page is the 1:1
  chat's answer.

**Why no answer can be lost by construction.** For each hit, C shows the next message or hides it. So each hit's
`later:` list is either the list without any gate or the first round's list. Neither lost an answer-only line.

### Cost

- **The query.** It is one SELECT on the `messages_by_time (chat_id, sent_at desc)` index. It reads at most 20 index
  rows and runs only when a next message fails rule 4 in a group with no member count. On the owner's store copy,
  [size_cost.py](size_cost.py) timed it for the 258 top-5 hits in such groups on the 65 pages. The first call took
  0.013 ms median and 0.047 ms at most. Warm calls took 0.007 ms median. A page runs it at most 5 times.
- **Search time.** It was not noticeably worse. Each of the first 20 owner questions ran #3918's head, C, C and
  #3918's head back to back. Each run was in its own jail: the store copy through a throwaway overlay, and no network.
  - A page took 7.20 s median with #3918's head.
  - C minus base: -0.017 s median, +0.021 s mean.
  - The same build twice: +0.006 s median, -0.153 s mean. So the difference is inside the noise.

  The four passes of all 65 questions first ran one after another, and C looked 0.68 s slower. The base build run
  last was also slower than the base build run first. The machine's load rose from about 3 to 7 during those passes,
  so the paired run above is the one to read. The harness scripts stay with the owner's data, because they hold its
  paths. On the synthetic memory-r3 store, [paired_time.py](paired_time.py) over 10 questions gave +0.006 s with
  `later` on and -0.034 s with `--no-later`.

### What C showed

1. **C keeps more and loses nothing.** On the owner's pages it hides 43 next-message lines instead of 148: 1.3% of the
   page instead of 4.7%. The trade is about 3.4% more page bytes for showing more group talk.
2. **The small-group correction is back.** "Wasn't it 35?" is shown, with a margin of 2 senders under the threshold.
3. **A big public group is still gated with no member count.** In the job group, the last 20 messages have about 20
   senders.
4. **The window is short on purpose.** The trail-running group has 53 senders over its whole history. Any window
   long enough to see that also hides the correction. So C sizes the talk around the hit, not the whole group.

### What C did not measure

- **A big group with a quiet stretch.** A big group where only a few people posted just before the hit counts as
  small, and its next message is shown. That costs bytes, not answers.
- **Senders not stored.** A message with no stored sender does not count as a sender, so such a group can look small.
  This is also a byte cost.
- **A live supergroup.** The owner's benchmark store has no member counts, and the synthetic groups are invented. No
  live tg-cli store was checked.
- **Two hits in one group.** The size is read at the group's best-ranked hit and reused for its other hits on the
  page. A later hit in a different stretch of the same group could get a different verdict.

