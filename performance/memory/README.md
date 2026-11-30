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
