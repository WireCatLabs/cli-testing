# People across sources: one person in Telegram and in mail

2026-12-03. cli-core [#3656](https://github.com/WireCatLabs/cli-core/pull/3656), not yet on npm.

## Why it was run

In the memory round 2 benchmark (synthetic data), Mem0 answered questions that wcat missed. One cause was a split
person. Of the people whose name appears in both Telegram and mail, 52 of 53 (1x) and 132 of 133 (10x) were two
separate people in wcat. For one lost question (1x u08), only the mail-side person view listed the key mail.

Question: does the new people-scan rule join those people, and does it join anyone wrongly?

Decision it fed: whether to merge #3656. The rule proposes a same full name in two sources to the owner and never
merges by name alone.

## Setup

- Linux, Node 24.19, cli-core at the #3656 merge (`934477766`), built with `pnpm build`.
- Copies of the benchmark stores built by wcat 3.10.11: 1x (1,500 records) and 10x (15,000 records). The data is
  synthetic (seed 20261201). Telegram people have only a name. Mail people have a name and an address.
- Ground truth: the world file of the set. Each person has one world name, and the names are unique.
  [bench-truth.py](bench-truth.py) maps each identity to a world person by its name, and checks each mail address
  against the world key where the address spells one.

```sh
export CLI_CORE_BUNDLE=<cli-core>/dist/bundle/index.js
DB=<copy>/home/.local/share/WireCat/wirecat.db
python3 -I bench-truth.py "$DB" <set>/data/world/world.json        # before
HOME=<copy>/home DBUS_SESSION_BUS_ADDRESS=disabled: node bench-scan.mjs "$DB" scan.json confirm
python3 -I bench-truth.py "$DB" <set>/data/world/world.json        # after
HOME=<copy>/home DBUS_SESSION_BUS_ADDRESS=disabled: node bench-view.mjs "$DB" "<name>" "<mail subject>" <telegram id>
```

[bench-scan.mjs](bench-scan.mjs) runs `people scan` once and lists the proposals. With `confirm`, it confirms every
proposal as the owner would.

## Results

| Store | People split before | Automatic merges | Proposals | New joins after confirming all | Wrong joins | Still split |
|---|---|---|---|---|---|---|
| 1x | 52 | 0 | 52, all score 0.4 | 52 | 0 | 0 |
| 10x | 132 | 0 | 132, all score 0.4 | 132 | 0 | 0 |

In both stores the 53rd (or 133rd) person was the owner, who was one person already. All proposals scored 0.4 because
each mail address spells its owner's name. No mail address spells a different world person than its name.

After the merge, the 1x u08 person view (`person:<id>` history and the `telegram:<name>` context) holds the key mail.
Before, only the mail-side person had it.

## What it showed

- The rule finds every split person in these stores, and nothing joins until the owner confirms.
- On the store as built, an agent still sees two people. The benchmark's scores change only after the owner (or the
  harness) confirms the proposals.

## What was not measured

- **Namesakes.** The world has no two people with one name, so "0 wrong" here says nothing about namesake safety.
  The cli-core tests cover that: a name with three holders, relatives with one surname, near names, a first name
  alone, two accounts in one source, and pairs the owner rejected or undid.
- **Answers.** Benchmark questions were not run again.
- **Person-first search.** It still adds only messenger dialogs. The merged person's mail reaches search only through
  `wcat context`.
- **Real data.** Not tried.
