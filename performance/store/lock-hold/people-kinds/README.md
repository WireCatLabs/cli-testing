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
write, keep every write short, and does the pass still finish while other processes write? The answer fed cli-core's
`storeKinds` (`src/store/sqlite/people-list.ts`).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0. Other sessions ran builds and tests
  on the same machine at the time.
- Code: before, cli-core 3.20.2 as installed from npm (its `storeKinds` is the same as `main` at `c88ee80d8`). After,
  branch `fix/store-kinds-lock-hold` at `dc9c5da6b`, built with `pnpm build`.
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
| first pass over everyone | 3 | 2,199 | 2,214 | 155 | 124 | 3,988 |
| nothing changed | 0 | 0 | 0 | 0 | 0 | 0 |
| 100 new mails from newsletter bots | 1 | 51 | 51 | 1 | 2 | 2 |
| import of 5,000 list senders, 20 mails each | 2 | 1,871 | 2,263 | 32 | 522 | 3,611 |
| 4,900 people cleared | 1 | 748 | 748 | 8 | 104 | 419 |
| 30,000 people cleared | 2 | 611 | 620 | 50 | 83 | 1,341 |
| 60,000 people cleared | 2 | 1,050 | 1,065 | 99 | 127 | 4,033 |

Rows of the longest write: before 214,742 on the first pass and 140,301 on the import, after at most 5,652. Raw
results: [`before.json`](before.json), [`after.json`](after.json).

### A store other processes write to all the time

[`busy/run.ts`](busy/run.ts) builds 30,002 people, then [`busy/writer.ts`](busy/writer.ts) commits one row every 300
or 50 ms from a second process while the pass runs. The first version of the fix kept a part only while no other
process had written since the read, and its read took longer than the gap between two foreign writes:

| writer every | people cleared | first version: people left after 6 passes | final: passes until none left |
|---|---|---|---|
| 300 ms | 4,900 | 0 | 1 |
| 300 ms | 30,000 | 30,000 (nothing kept) | 1 |
| 50 ms | 4,900 | 4,400 | 1 |
| 50 ms | 30,000 | 30,000 (nothing kept) | 1 |

The final version falls back to working out 200 people per write under the lock when a read kept nothing. With the
writer every 50 ms its 123 writes held the lock at most 46 ms each (`WIRECAT_LOCK_SLOW_MS=20`).

## What it showed

- Before, the longest write grows with what a pass has to do: 1.9 s for the import and 2.2 s for the first pass on
  this store, with over 100,000 rows each. The owner's 18.9 s is most likely the same write on a larger store with
  more mail per sender. That is inferred, not measured on the owner's store.
- With 4,900 people cleared the old pass worked them out inside the write: 748 ms for 4,029 rows. After, the work
  runs without the lock and the longest write takes 104 ms.
- After, no write of the pass held the lock for more than 522 ms. The longest are writes of the import that make new
  organizations: each looks for other people at the new domains.
- The lock is held longer in total (4.0 s over 155 writes against 2.2 s on the first pass), and the pass takes
  longer. Another process waits at most one write.
- Keeping a part only while nothing else was written is not enough on its own: on a busy store the pass kept nothing.
  The fallback to small slices under the lock finishes in one pass.
- Reading the organizations by domain in each write cost 100 to 270 ms per write. They are read once per pass,
  without the lock, and kept up to date by the writes.

## Not measured

- The owner's real store: only synthetic data was used. The share of senders with years of mail is a guess.
- A second process's wait for the lock: the hold of each write was measured, not anyone's wait.
- One run per build and round, on a machine where other sessions ran builds: single numbers vary by tens of percent.
