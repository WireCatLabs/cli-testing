# Merge rule for the full-name round (written 2026-12-04 00:25 CET, before any variant replay)

Sets: 31 questions at 1x and 10x (q1x.json 593 queries, q10x.json 482), dev set at 1x and 10x (u1x.json 69,
u10x.json 60). Unanswerable questions skipped. Fresh copies of stores/<size>/wcat-3.10.17, the same sandbox (ww),
`wcat search all <query> --json --limit 10`. Scores from score.py: key in top 5, key at #1, mean recall@5.
"Before" is the replay of the same build with the variant off.

A variant merges only if all four hold:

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

A full name is a `persons.name` of 2 or 3 words, every word of which is in the query (letter case and accents folded).

The variants are fixed before any variant total is seen:

- **V1, surname out:** when the query holds a known person's full name, the meaning lane embeds the query with the
  name's other words removed and the given name kept. Words lanes and the person-chat hits are unchanged.
- **V2, name out:** the same, with every word of the name removed.

A pass here does not show that agents word their queries the same way after the change: the replay uses the queries
they already typed.
