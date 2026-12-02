Runs: 3. Numbers out of 31 per run; with more than one run, mean (min–max).

### Scores, judge claude

| Row | Pass@5 src | Pass@5 | Pass@2 src | Pass@2 | Acc@10 src | Acc@10 |
|---|---|---|---|---|---|---|
| wcat-a | 10.0 (8–12) | 10.3 (9–12) | 3.0 (2–4) | 3.3 (2–4) | 26.7 (25–28) | 27.0 (26–28) |
| wcat-b | 18.3 (17–20) | 19.3 (18–21) | 5.7 (5–6) | 6.7 (6–7) | 26.7 (25–28) | 27.7 (26–29) |
| ceiling | 14.7 (13–17) | 14.7 (13–17) | 3.0 (2–4) | 3.0 (2–4) | 25.0 (24–26) | 26.0 (25–27) |
| gate-key | 31.0 (31–31) | 31.0 (31–31) | 28.3 (28–29) | 28.3 (28–29) | 31.0 (31–31) | 31.0 (31–31) |
| gate-none | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) |
| mem0-b | 21.3 (20–22) | 21.3 (20–22) | 9.3 (8–11) | 9.3 (8–11) | 28.0 (28–28) | 28.0 (28–28) |
| openviking-b | 12.7 (11–14) | 12.7 (11–14) | 1.0 (1–1) | 1.0 (1–1) | 27.3 (26–28) | 27.7 (27–28) |

### Scores, judge gpt

| Row | Pass@5 src | Pass@5 | Pass@2 src | Pass@2 | Acc@10 src | Acc@10 |
|---|---|---|---|---|---|---|
| wcat-a | 10.0 (8–12) | 10.3 (9–12) | 3.0 (2–4) | 3.3 (2–4) | 26.7 (25–28) | 27.0 (26–28) |
| wcat-b | 18.3 (17–20) | 19.3 (18–21) | 5.7 (5–6) | 6.7 (6–7) | 26.7 (25–28) | 27.7 (26–29) |
| ceiling | 14.7 (13–17) | 14.7 (13–17) | 3.0 (2–4) | 3.0 (2–4) | 25.0 (24–26) | 26.0 (25–27) |
| gate-key | 30.7 (30–31) | 31.0 (31–31) | 28.0 (27–29) | 28.3 (28–29) | 30.7 (30–31) | 31.0 (31–31) |
| gate-none | 4.7 (4–5) | 4.7 (4–5) | 4.7 (4–5) | 4.7 (4–5) | 4.7 (4–5) | 4.7 (4–5) |
| mem0-b | 21.3 (20–22) | 21.3 (20–22) | 9.3 (8–11) | 9.3 (8–11) | 28.0 (28–28) | 28.0 (28–28) |
| openviking-b | 12.7 (11–14) | 12.7 (11–14) | 1.0 (1–1) | 1.0 (1–1) | 27.3 (26–28) | 27.7 (27–28) |

### Behaviour per question (medians over all sessions of all runs)

| Row | Sessions | Memory calls | Input tokens | Output tokens | Seconds |
|---|---:|---:|---:|---:|---:|
| wcat-a | 93 | 7 | 59672 | 663 | 55.9 |
| wcat-b | 93 | 4 | 34010 | 351 | 38.6 |
| ceiling | 93 | 6 | 95032 | 739 | 38.8 |
| gate-key | 93 | 1 | 9303 | 159 | 20.8 |
| gate-none | 93 | 0 | 13547 | 242 | 23.6 |
| mem0-b | 93 | 3 | 36903 | 296 | 31.7 |
| openviking-b | 93 | 6 | 95948 | 740 | 42.4 |

### Pass@5 with source by question type (Claude judge; passes summed over runs / sessions)

| Type | Questions | wcat-b | ceiling | mem0-b | openviking-b | wcat-a |
|---|---:|---:|---:|---:|---:|---:|
| single | 7 | 18/21 | 20/21 | 18/21 | 15/21 | 12/21 |
| update | 3 | 6/9 | 5/9 | 7/9 | 4/9 | 3/9 |
| cancel | 3 | 6/9 | 3/9 | 4/9 | 1/9 | 4/9 |
| lookalike | 4 | 8/12 | 7/12 | 12/12 | 6/12 | 3/12 |
| nearname | 3 | 5/9 | 4/9 | 9/9 | 3/9 | 6/9 |
| temporal | 3 | 3/9 | 1/9 | 7/9 | 5/9 | 0/9 |
| aggregation | 1 | 3/3 | 3/3 | 2/3 | 0/3 | 2/3 |
| multisource | 2 | 0/6 | 1/6 | 3/6 | 4/6 | 0/6 |
| unanswerable | 5 | 6/15 | 0/15 | 2/15 | 0/15 | 0/15 |

### Acc@10 with source by question type (Claude judge)

| Type | Questions | wcat-b | ceiling | mem0-b | openviking-b | wcat-a |
|---|---:|---:|---:|---:|---:|---:|
| single | 7 | 18/21 | 20/21 | 18/21 | 19/21 | 17/21 |
| update | 3 | 9/9 | 9/9 | 9/9 | 6/9 | 8/9 |
| cancel | 3 | 8/9 | 6/9 | 7/9 | 9/9 | 8/9 |
| lookalike | 4 | 12/12 | 10/12 | 12/12 | 12/12 | 11/12 |
| nearname | 3 | 6/9 | 7/9 | 9/9 | 7/9 | 7/9 |
| temporal | 3 | 6/9 | 7/9 | 8/9 | 8/9 | 6/9 |
| aggregation | 1 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 |
| multisource | 2 | 4/6 | 4/6 | 6/6 | 6/6 | 6/6 |
| unanswerable | 5 | 14/15 | 9/15 | 12/15 | 13/15 | 14/15 |

### wcat-b questions failed in every run

- not Acc@10 with source in any run: k08, k10, k28
- not Pass@5 with source in any run: k03, k05, k06, k08, k10, k12, k17, k18, k24, k28

### Cost of these runs (sum over their sessions and sheets, as the tools recorded them)

- full31-run-1: 217 sessions; agent (Codex) {'input_tokens': 12229036, 'cache_read_tokens': 8117760, 'output_tokens': 115099}; judges {'claude': {'input': 62, 'cached': 49755, 'output': 20245}, 'gpt': {'input': 306294, 'cached': 169728, 'output': 14154}}
- full31-run-2: 217 sessions; agent (Codex) {'input_tokens': 12533199, 'cache_read_tokens': 8573440, 'output_tokens': 113398}; judges {'claude': {'input': 62, 'cached': 49755, 'output': 20034}, 'gpt': {'input': 305901, 'cached': 172544, 'output': 15209}}
- full31-run-3: 217 sessions; agent (Codex) {'input_tokens': 13000167, 'cache_read_tokens': 8962048, 'output_tokens': 110540}; judges {'claude': {'input': 62, 'cached': 49755, 'output': 20165}, 'gpt': {'input': 306026, 'cached': 170752, 'output': 14679}}
