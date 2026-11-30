# Memory

Measurements of what WireCat hands an agent about facts that change over time.

- [stale-facts](stale-facts/DESIGN.md): when a fact was replaced later in the data, how often `wcat search all` and
  `wcat search memories` give the old fact, or both, with nothing marking the old one. Pilot run and reviewed
  ([results](stale-facts/README.md)); the full run waits for new background data and the owner's ruling on archive
  size. Graphiti on the Codex subscription: not run, too slow (2026-11-30).
