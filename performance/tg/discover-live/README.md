# Finding public Telegram chats without joining them

## Why it was run

WireCat wants to find public Telegram channels and groups for outreach, without joining them. tg 0.149.1 shipped
`tg discover chats` and `tg discover messages` ([tg-cli #1021](https://github.com/WireCatLabs/tg-cli/pull/1021)).
tg 0.149.2 fixed their ranking ([tg-cli #1023](https://github.com/WireCatLabs/tg-cli/pull/1023)).

The questions:

1. Does Telegram's `contacts.search` return chats the account is not in?
2. Can the history of a public channel be read without joining it?
3. Can `channels.searchPosts` be used, and what is its free quota?
4. How many public @name lookups can run in a row before Telegram asks for a wait over 60 s?

The answers fed two decisions: whether `discover` can rely on these sources, and its default pace between calls
(3 s ±25%).

## Setup

- Date: 2026-12-14. Machine: a Linux x64 laptop.
- tg 0.149.1, then 0.149.2 for the ranking fixes.
- Accounts: a second test account (no Premium), and the owner's main account (Premium).
- Topic: the Russian word for "designer", plus 4 extra words in Russian and English.
- Real accounts and real public chats. This page gives totals only. No chat names, @names or message texts.

The lookup count came from [`resolve-count.sh`](resolve-count.sh). It reads the @names that `discover chats` saved
but has not resolved yet, and runs `tg <profile> chats inspect https://t.me/<name> --json` for each one. It waits
2.25–3.75 s between calls and stops at the first flood wait. It writes one CSV row per name and skips names already
in the CSV on a restart. The CSV holds @names, so keep it private.

```sh
performance/tg/discover-live/resolve-count.sh <profile> <path to discovery.db> <scratch>/resolve.csv
```

The other results came from `tg <profile> discover chats` and `tg <profile> discover messages` on the topic above.

## Results

| Question | Result |
|---|---|
| 1. `contacts.search` returns chats the account is not in | Yes: 42 such chats in one run |
| 2. Read a public channel without joining | Yes: its 100 latest messages in 0.9 s, into a temporary store |
| 3. `channels.searchPosts` | Needs Premium. Works on the Premium account, 10 free searches a day |
| 4. @name lookups in a row | 122 with no flood wait. Where the wait starts was not found |

### Post search (`channels.searchPosts`)

- On the account without Premium, Telegram refuses the search ("needs Premium"). Yet `checkSearchPostsFlood`
  still reports 10 free searches a day for it.
- On the Premium account it works.
- tg 0.149.1 read one page: 50 posts. 46 of them were copies of one ad from 3 channels, so only 4 distinct texts.
- tg 0.149.2 reads up to 3 pages and collapses copies. Next pages of the same search are free, as
  [Telegram's search docs](https://core.telegram.org/api/search) describe. Result: 150 posts, 61 distinct texts.
  The ad is shown once, with 92 copies in 3 chats.
- The quota line: 0.149.1 read the quota before the search and showed 10 of 10 left. 0.149.2 reads it after the
  search and shows 9 of 10.

### @name lookups

- 122 lookups in a row, one every 2.25–3.75 s, about 8 minutes in all. No flood wait.
- 31 were channels or groups, 84 were users or bots, 7 were unknown.
- So most @names mentioned on `t.me/s` pages are people or bots, not chats.

### `discover chats`

| Account | tg | Rows | What the rows were |
|---|---|---:|---|
| Test account (no Premium) | 0.149.x | 205 | 90 s, 15 Telegram calls, 20 `t.me` previews |
| Premium account | 0.149.1 | 640 | From row 21 down, mostly people's @names from the owner's chats |
| Premium account | 0.149.2 | 508 | Top 100 all channels or groups (94 channels, 6 groups); 166 rows marked `maybe_person`, at the bottom |

Recommendations from Telegram: 27 rows on the test account, 243 on the Premium account.

## What it showed

- `discover` can rely on `contacts.search`, reading public channels without joining, and Telegram's recommendations.
- Post search needs a Premium account. Each of the 10 free searches a day can read 3 pages, because next
  pages are free.
- The 3 s ±25% pace held for 122 lookups. Keep it as the default.
- An account with many chats of its own leaks people's @names into the results. 0.149.2 pushes them down and marks
  them `maybe_person`.
- Open issue: a spam ad with many copies still ranks first in `discover messages`. It is one row now, not 46.

## Not measured

- The lookup limit itself: where Telegram starts to ask for a wait.
- Paid searches (Telegram Stars) after the free quota.
- The content of groups' messages.
- Precision checked by hand beyond the top 40 rows.
