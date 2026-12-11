# Coverage notes and the next page in `wcat search all --compact`

## Why this was run

The owner tried wcat for outreach: a wide recall pass over people to write to. On his store every dated query
(`'<words> date>=2025-12-10' --compact`) printed about 14 `# missing: coverage:` lines, one per messenger and mail
account, about a quarter of the output. They named accounts never set up, mailboxes with nothing synced, and accounts
no hit came from. One line was also self-contradictory: a Telegram account holding messages from 2016 was said to
start after the period asked, because one chat synced in part only reached back a week. An agent pays tokens for
this on every query. The owner ruled it not needed: keep only notes that can change the answer for this query.

The same pass needed the next page of the same ranked list. `--limit` caps at 100, and the footer said
`# more: change the words`.

The question: how much shorter does the answer get, and does the footer now give a runnable next page? It fed two
pull requests: cli-core (which coverage notes `search all` keeps) and wirecat (`wcat search all --page`).

## Setup

- Laptop, Linux, Node 24.19. Store: a copy of the owner's store (about 10 GB, 692,000 messages in 2,656 chats, 14
  messenger and mail accounts), made with `sqlite3 <db> ".backup <copy>"` and deleted after the run.
- Before: the installed `wcat` 3.12.2 (cli-core 3.20.x).
- After: the wirecat branch `feat/search-all-cursor` built against the cli-core branch
  `feat/search-lean-coverage-paging`, linked in place of the pinned package.
- Command: [`measure.sh`](measure.sh), with `STORE`, `BEFORE` and `AFTER` set. It prints bytes, lines and counted
  footer lines only: the output holds the owner's messages and is never kept.

## Results

| Query | Bytes before → after | Lines before → after | Coverage lines before → after |
|---|---:|---:|---:|
| `meeting date>=2025-12-10` | 9,634 → 6,481 (−33 %) | 27 → 13 | 14 → 0 |
| `invoice date>=2025-12-10` | 8,114 → 5,113 (−37 %) | 26 → 13 | 14 → 0 |
| `price` (no date) | 3,792 → 3,827 | 13 → 13 | 0 → 0 |
| a word held nowhere, `date>=2025-12-10` | 6,431 → 5,982 | 26 → 24 | 14 → 12 |

- Hits on the page, dated query: no coverage line is left. The hits came from accounts whose held period covers the
  period asked, or whose only gap was chats synced in part.
- No query word found anywhere (meaning's neighbours only): every account that holds something is still named, so
  an empty answer never reads as proof. The two accounts that hold nothing dropped out.
- `--source email` on the same dated query keeps the four mailboxes that start after the period asked, the empty
  one included: an account the query targets is always named.
- `# more:` before: `change the words` on all three queries with hits. After: `wcat search all "<query>" --page 2
  --limit 10 --compact`. Run as printed, page 2 gave 10 hits, none of them on page 1, and its own `# more:` for
  page 3. `price` grew 35 bytes: that longer footer line.

## What was not measured

- Ranking: page 2 is read with a deeper window than page 1, as cli-core's `--page` always did; a hit near the cut can
  move between pages. Not measured here.
- Agent answers: whether fewer lines changes what an agent answers. The rule kept is that a gap is named when it can
  hide a hit (the hits' account, or one `--source` names) and on every empty answer.
- `tg search all`, which uses the same cli-core notes: not run on this store.
