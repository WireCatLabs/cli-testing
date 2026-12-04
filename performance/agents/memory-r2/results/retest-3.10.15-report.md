# Retest of wcat 3.10.15 (AM-21), 2026-12-03

wcat-b 3.10.15 against mem0-b, and against wcat-b 3.10.11 where it ran, on the same questions. Counts of
questions: the dev set has 8, set 2 has 8 at 1x and 16 at 10x.
Pass@5 with source, big-output form, then Acc@10 with source; mean (min–max) over runs. The other rows are
their own sessions, judged on their own sheets. Runs: this version / mem0-b / 3.10.11.

| Set | Size | Judge | Pass@5 | mem0-b | 3.10.11 | Acc@10 | mem0-b | 3.10.11 | runs |
|---|---|---|---|---|---|---|---|---|---|
| dev | 1x | claude | 5 | 5.3 (5–6) | 4.3 (4–5) | 6 | 6.3 (5–7) | 4.7 (4–5) | 1 / 3 / 3 |
| dev | 1x | gpt | 5 | 5.0 (4–6) | 4.0 (3–5) | 6 | 6.0 (5–7) | 4.0 (3–5) | 1 / 3 / 3 |
| dev | 10x | claude | 5 | 5.3 (4–6) | 4.0 (4–4) | 5 | 6.0 (6–6) | 5.0 (5–5) | 1 / 3 / 3 |
| dev | 10x | gpt | 5 | 5.7 (4–7) | 3.3 (3–4) | 5 | 6.3 (6–7) | 4.3 (4–5) | 1 / 3 / 3 |
| set2 | 1x | claude | 6.0 (6–6) | 6.0 (5–7) | - | 6.3 (6–7) | 7.0 (7–7) | - | 3 / 3 / 0 |
| set2 | 1x | gpt | 6.0 (6–6) | 5.7 (5–6) | - | 6.3 (6–7) | 6.7 (6–7) | - | 3 / 3 / 0 |
| set2 | 10x | claude | 12.0 (11–13) | 9.7 (9–10) | - | 13.3 (13–14) | 13.3 (13–14) | - | 3 / 3 / 0 |
| set2 | 10x | gpt | 12.3 (12–13) | 10.0 (9–11) | - | 13.7 (13–14) | 14.0 (14–14) | - | 3 / 3 / 0 |

