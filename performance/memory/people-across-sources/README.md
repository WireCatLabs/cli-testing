# People across sources: one person in Telegram and in mail

2026-12-03. cli-core [#3656](https://github.com/WireCatLabs/cli-core/pull/3656) (a proposal), then the name merge
that replaced it the same day. Neither is on npm yet.

## Why it was run

In the memory round 2 benchmark (synthetic data), Mem0 answered questions that wcat missed. One cause was a split
person. Of the people whose name appears in both Telegram and mail, 52 of 53 (1x) and 132 of 133 (10x) were two
separate people in wcat. For one lost question (1x u08), only the mail-side person view listed the key mail.

Question: does the people scan join those people, and does it join anyone wrongly?

Decisions it fed:

1. Merge #3656, which proposed a same full name in two sources to the owner.
2. The owner's ruling the same day: a false merge costs less than a missed one. One first and last name now joins
   people automatically, in one source or across sources and namesakes too. Each join is recorded, and
   `wcat people unmerge` undoes it. The second run below measures that rule.

## Setup

- Linux, Node 24.19. cli-core at the #3656 merge (`934477766`) for the first run, and the
  [#3660](https://github.com/WireCatLabs/cli-core/pull/3660) branch for the second. Both built with `pnpm build`.
- Copies of the benchmark stores built by wcat 3.10.11: 1x (1,500 records) and 10x (15,000 records). The data is
  synthetic (seed 20261201). Telegram people have only a name. Mail people have a name and an address.
- Ground truth: the world file of the set. Each person has one world name, and the names are unique.
  [bench-truth.py](bench-truth.py) maps each identity to a world person by its name, and checks each mail address
  against the world key where the address spells one.

```sh
export CLI_CORE_BUNDLE=<cli-core>/dist/bundle/index.js
DB=<copy>/home/.local/share/WireCat/wirecat.db
python3 -I bench-truth.py "$DB" <set>/data/world/world.json        # before
HOME=<copy>/home DBUS_SESSION_BUS_ADDRESS=disabled: node bench-scan.mjs "$DB" scan.json [confirm]
python3 -I bench-truth.py "$DB" <set>/data/world/world.json        # after
HOME=<copy>/home DBUS_SESSION_BUS_ADDRESS=disabled: node bench-view.mjs "$DB" "<name>" "<mail subject>" <telegram id>
```

[bench-scan.mjs](bench-scan.mjs) runs `people scan` once and lists what it merged and proposed. With `confirm`, it
also confirms every proposal as the owner would (the first run only).

## Results

Name merge (the current rule), one `people scan`, nothing confirmed:

| Store | People split before | Merged by name | Proposals | Wrong joins | Still split |
|---|---|---|---|---|---|
| 1x | 52 | 52 (`same-name`) | 0 | 0 | 0 |
| 10x | 132 | 132 (`same-name`) | 0 | 0 | 0 |

First run, the proposal rule of #3656, with every proposal confirmed:

| Store | Automatic merges | Proposals | New joins after confirming all | Wrong joins | Still split |
|---|---|---|---|---|---|
| 1x | 0 | 52, all score 0.4 | 52 | 0 | 0 |
| 10x | 0 | 132, all score 0.4 | 132 | 0 | 0 |

In both stores the 53rd (or 133rd) person was the owner, who was one person already. No group of namesakes exists
in these worlds, so no merge was recorded as `same-name-namesakes`. No mail address spells a different world
person than its name.

After the merge, the 1x u08 person view (`person:<id>` history and the `telegram:<name>` context) holds the key mail.
Before, only the mail-side person had it.

## What it showed

- The name merge joins every split person in these stores on the first scan, with no confirmation. An agent now sees
  one person.
- Every join is a rule merge that `wcat people show` and `wcat context` mark as made by name only, with the
  `wcat people unmerge` that undoes it.

## What was not measured

- **Namesakes.** The world has no two people with one name, so "0 wrong" here says nothing about wrong joins of
  namesakes. Under the ruling they are joined on purpose. The cli-core tests check how: namesakes in three sources
  all join, are recorded as namesakes, and each undo restores the people exactly. A first name alone, `Саша`,
  relatives with one surname, near names, and a pair the owner rejected stay apart.
- **Answers.** Benchmark questions were not run again.
- **Person-first search.** It still adds only messenger dialogs. The merged person's mail reaches search only through
  `wcat context`.
- **Real data.** Not tried.
