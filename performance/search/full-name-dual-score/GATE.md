# Merge rule for the full-name dual-score round (written 2026-12-04, before any replay)

Sets: 31 questions at 1x and 10x (q1x.json 593 queries, q10x.json 482), dev set at 1x and 10x (u1x.json 69,
u10x.json 60). Unanswerable questions skipped. The held-out set is not opened. Fresh copies of
stores/<size>/wcat-3.10.17, the same sandbox (ww), `wcat search all <query> --json --limit 10`. Scores from score.py:
key in top 5, key at #1, mean recall@5. "Before" is the replay of the same build with the variant off.

A variant merges only if all five hold. Clauses 1 to 4 are those of
[full-name-query/GATE.md](../full-name-query/GATE.md), word for word.

1. **Totals.** On each of the four sets, no total (top 5, #1, recall@5) falls.
2. **The dev set rises.** Key in top 5 rises on the dev set at 1x or at 10x.
3. **No big loss per question.** A question loses big when the count of its queries with a key in the top 5, or with a
   key at #1, drops by max(2, 10 % of its queries), or its mean recall@5 drops by 0.05 or more over 5 or more queries.
   (The merge-sources gate, word for word.)
4. **No category and no person loses.**
   - By the key's `type` (single, cancel, nearname, lookalike, update, temporal, multisource, aggregation), summed over
     the four sets: no type's top-5 count drops by more than max(2, 10 % of its queries).
   - The queries that hold a known person's full name (52, 59, 22 and 25 on the four sets): top 5 and #1 do not fall.
   - The subset of those whose question has a key record sent by the named person ("what did this person say": 20,
     17, 8 and 6 queries): top 5 does not fall.
5. **The named-sender subset does not fall.** On each of the four sets, the queries of clause 4's last subset (a key
   record sent by the named person) keep their top 5, #1 and recall@5: none of the three falls.

Note, added before any replay: `queries_unseen.py` now finds 71 and 64 dev queries (69 and 60 last round), because
more dev sessions ran since. The sets are those it gives today. The subset sizes in clause 4 are last round's, and
gate.py reports today's.

A full name is a `persons.name` of 2 or 3 words, every word of which is in the query (the Cyrillic letter yo read as е).

One variant, fixed before any replay:

- **D, dual score:** when the meaning text holds a known person's full name, the meaning lane of messages and mail
  embeds two texts, the query as it is and the query with every word of the name removed (the V2 text of the last
  round). Each record is scored against both, and keeps the higher cosine. Words lanes, the person-chat hits and the
  notes lane are unchanged. Queries without a full name are unchanged.

If D passes, it ships in cli-core, and the watcher's retest keeps it only if dev 10x Acc@10 is 7 or more and set-2
10x Pass@5 is 12 or more. Below either, it is reverted.

A pass here does not show that agents word their queries the same way after the change: the replay uses the queries
they already typed.
