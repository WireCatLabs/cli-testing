# Merge rule for the 2026-12-03 round (written before any "after" replay)

Sets: 31 questions at 1x and 10x (q1x.json, q10x.json), dev set at 1x and 10x (u1x.json, u10x.json; agent queries
from the unseen runs and the retests' dev runs only). Same store copies (from stores/<size>/wcat-3.10.17), same
sandbox (ww), `wcat search all <query> --json --limit 10`. Scores from score.py: key in top 5, key at #1, mean
recall@5.

A change merges only if both hold:

1. **Totals.** On each of the four sets, no total (top 5, #1, recall@5) falls, and at least one total rises on at least
   one set.
2. **No big loss.** No question loses big. A question loses big when the count of its queries with a key in the top 5,
   or with a key at #1, drops by max(2, 10 % of its queries), or its mean recall@5 drops by 0.05 or more over 5 or more
   queries. (The merge-sources gate, word for word.)

## Scope note, 2026-12-03 23:24 (before any "after" replay)

No search change passed the single-query probes (any-word OR, two-word groups, surname left out), so none is built.
The only change is the skill's step 3 (search again when the lines answer only part of the question). The replay
cannot see skill text: its totals are equal by construction, so the "totals rise" condition cannot be met by this
change and is not claimed. The skill change is judged by the watcher's agent retest of the next wirecat instead.
Keep-or-revert rule for that retest (numbers from runs/RETEST-3.10.17.md, Claude judge): keep if dev 10x Acc@10 stays
at 5 or more and set2 10x Pass@5 mean stays at 11 or more (now 12.0); otherwise revert in the next patch.
