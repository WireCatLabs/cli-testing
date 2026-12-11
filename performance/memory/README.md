# Memory

Measurements of what WireCat hands an agent about facts that change over time.

- [stale-facts](stale-facts/DESIGN.md): when a fact was replaced later in the data, how often `wcat search all` and
  `wcat search memories` give the old fact, or both, with nothing marking the old one. Pilot run twice and
  reviewed twice ([results](stale-facts/README.md)); not ready for the full set: chain records still stand out by
  writing style. Graphiti on the Codex subscription: not run, too slow (2026-11-30).
- [stale-facts/simple-check](stale-facts/simple-check/README.md): the simple version the owner asked for instead of
  the design above. One LifeBench persona (fenghaoran), 10 replaced and 10 unchanged facts, 40 queries, `wcat search
  all` at top 5 and top 10 against an rg ceiling (2026-11-30).
- [stale-facts/later](stale-facts/later/README.md): `later` under the first `search all` hits, the newer records that
  may correct each one. Agent 2 of 3 replaced facts without it, 3 of 3 with it; at most 12 SQL statements, +1 to 4 ms,
  output +0 to 25%. Shipped on by default (2026-11-30).
- [stale-facts/later-gate](stale-facts/later-gate/README.md): when to show a chat's next message under a hit. "1:1, a
  small group, or a reply to the hit, its sender or the owner" lost none of the 7 answers found only in a later line on
  the owner's benchmark. A group with no member count is small when its last 20 messages have at most 10 senders
  (ruling C). It hid 1.3% of those pages and 13% to 37% of a synthetic job-group page; the size query costs about
  0.01 ms (2026-12-11).
- [stale-facts/person](stale-facts/person/README.md): a person named in the question puts the first hits of their
  private chat on top. The 4 questions whose fact and correction were not in the top 50 now show both at rank 1 or 2;
  about 170 to 290 more SQL statements and up to 160 ms per named person (2026-11-30). Follow-ups cut a search all
  from about 1,000 statements to 360 to 550 with the same answers (cli-core 3.8.4 and 3.8.6, 2026-12-01).
- [people-across-sources](people-across-sources/README.md): one person in Telegram and in mail was two people. The
  people scan now joins one first and last name without asking (the owner's ruling): all 52 (1x) and 132 (10x)
  merged on the first scan, none wrongly, each undoable. The world has no namesakes; cli-core's tests cover how
  namesakes join and undo (2026-12-03).
- [memory round 3](../agents/memory-r3/README.md): an agent with wcat and six rival memory tools on a synthetic
  archive of 9,778 records where the latest record wins. It lives under `agents/` beside round 2 (2026-12-06).
