# How long the people kinds pass holds the write lock

Part of the bounded write lock work in cli-core ([lock-hold](../README.md), 2026-12-09).

## Why it was run

On the owner's machine the `wcat-import` timer logs every write that holds the store's write lock for 1 s or more
(`WIRECAT_LOCK_SLOW_MS=1000`). With wcat 3.12.0 on cli-core 3.20.1 it logged one write of 18.9 s on 2026-12-09, all of
it in the body: `storeKinds < notByNameOf < scanMatches`. Earlier builds (cli-core 3.16 to 3.18) logged the same
caller at up to 3.3 s. `storeKinds` works out each person's kind (person, organization, automated, a sender bot) after
a sync or an import clears it. Another process waits 5 s for the lock and then fails with "database is locked".

Reading the code showed two ways it held the lock: up to 5,000 cleared people were worked out inside the write, and
more were worked out outside it but kept in one write. That write moved every new newsletter sender onto a bot, and a
trigger then clears the type of each of that sender's mails, so its rows grow with the mail of the senders.

The question: does working out without the lock, then keeping at most 500 people and about 5,000 rows of bot moves per
write, keep every write short? The answer fed cli-core's `storeKinds` (`src/store/sqlite/people-list.ts`).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0. Other sessions ran builds and tests
  on the same machine at the time.
- Code: before, cli-core 3.20.2 as installed from npm (its `storeKinds` is the same as `main` at `c88ee80d8`). After,
  branch `fix/store-kinds-lock-hold` at `07c04653f`, built with `pnpm build`.
- Data: synthetic only, in a fresh temp store. 60,002 people: 40,000 chat people in 200 groups with 120,000 messages
  and 2,000 dialogs the owner answered, and 20,000 mail senders at 700 invented company domains with 200,000 emails, a
  third of the senders sending list mail only (6,667 become newsletter bots). Every email has a mail type, as the
  search upkeep leaves it.
- [`run.ts`](run.ts) opens the store through the build's own `openStore`, watches every committed write
  (`watchWrites`) and runs `people list`, which runs the same kinds pass as the people matcher. Rounds, in order:
  the first pass over everyone, a pass with nothing changed, 100 new mails from newsletter bots, an import of 5,000
  new list senders with 20 mails each, then 4,900, 30,000 and 60,000 people cleared at random.

```sh
DBUS_SESSION_BUS_ADDRESS=disabled: node run.ts <cli-core checkout or package with dist>
```

## Results

One run each, ms. "Longest" is the longest single write of the kinds pass, "total" all its writes together.

| round | before: writes | before: longest | before: total | after: writes | after: longest | after: total |
|---|---|---|---|---|---|---|
| first pass over everyone | 3 | 2,199 | 2,214 | 155 | 107 | 3,556 |
| nothing changed | 0 | 0 | 0 | 0 | 0 | 0 |
| 100 new mails from newsletter bots | 1 | 51 | 51 | 1 | 1 | 1 |
| import of 5,000 list senders, 20 mails each | 2 | 1,871 | 2,263 | 32 | 327 | 1,639 |
| 4,900 people cleared | 1 | 748 | 748 | 9 | 27 | 132 |
| 30,000 people cleared | 2 | 611 | 620 | 50 | 51 | 689 |
| 60,000 people cleared | 2 | 1,050 | 1,065 | 99 | 36 | 1,280 |

Rows of the longest write: before 214,742 on the first pass and 140,301 on the import, after at most 4,814. Raw
results: [`before.json`](before.json), [`after.json`](after.json).

## What it showed

- Before, the longest write grows with what a pass has to do: 1.9 s for the import and 2.2 s for the first pass on
  this store, with over 100,000 rows each. The owner's 18.9 s is the same write on a larger store with more mail per
  sender.
- With 4,900 people cleared the old pass worked them out inside the write: 748 ms for 4,029 rows. After, the work
  runs without the lock and that write takes 27 ms.
- After, no write of the pass held the lock for more than 327 ms. The longest are writes of the import that make new
  organizations: each looks for other people at the new domains.
- The lock is held longer in total on the first pass (3.6 s over 155 writes against 2.2 s), and the pass takes longer.
  Another process waits at most one write.
- A first version kept 500 people per write without a row budget and read the organizations by domain in each write:
  writes of 300 to 600 ms with 500 rows each. Reading the organizations once per pass, without the lock, brought them
  to 27 to 51 ms.

## Not measured

- The owner's real store: only synthetic data was used. The share of senders with years of mail is a guess.
- A second process waiting for the lock during the pass: the hold of each write was measured, not anyone's wait.
- A pass cut by another process's write between two parts: covered by cli-core's test
  `src/store/people-kinds-write-budget.test.ts`, not timed here.
