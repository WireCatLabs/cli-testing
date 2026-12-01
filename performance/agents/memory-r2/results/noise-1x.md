# Run-to-run noise of the free rows, stage 3 at 1x (2026-12-01)

## Why this was run

Between the open-network run and the closed-network joint run, wcat-b's Pass@5 fell from 10 to 7 and the ceiling's from
10 to 6 (Claude judge). The draft post (cli-testing#463) quotes the first numbers. Question: is the fall the closed
network, or is it ordinary run-to-run spread at one session per question?

## Answer

- **It is run-to-run spread, not the closed network.** Two more closed-network runs gave wcat-b Pass@5 10 and 9, and the
  ceiling 9 and 7. The joint run (7 and 6) was the low draw.
- **Pass@5 moves by up to 3–4 questions of 15 between identical runs.** wcat-b: 7–10, mean 9.0 over 4 runs. Ceiling:
  6–10, mean 8.0. wcat-a: 3–4. Pass@2 is just as loose for the ceiling (0–5).
- **Acc@10 is steady:** 11–13 for every row. Most Pass@5 flips are the same right answer reached in 4 calls one time and
  6–8 the next. The answer itself rarely changes.
- **What a post can say:** quote the mean and the range, not one run. On 4 runs, wcat-b (Pass@5 mean 9.0, 7–10) and the
  ceiling (mean 8.0, 6–10) overlap; wcat-b is not shown to beat the ceiling or the reverse at n=15. wcat-b beats wcat-a
  (mean 3.75, 3–4) in every run.

## Setup

- Data `<round>/data/1x` (1,500 synthetic records), the same 15 stage-3 questions, the same
  stores (not rebuilt), prompt r2-1, Hermes on gpt-5.6-terra (Codex subscription), 5 sessions at a time.
- Runs:
  - **open**: `aside-2026-12-01-before-key-picker/stage-3` (open network, 2026-11-30/12-01, 5 answers per sheet).
    k08 had other wording, k09 was another question and k28's key differed: those three are not comparable with the
    later runs.
  - **joint**: `stage-3-joint` (closed network, 7 answers per sheet with the rivals).
  - **repeat-1**, **repeat-2**: `stage-3-repeat-1`, `stage-3-repeat-2` (closed network, 2026-12-01, fresh sessions
    in `repeat-1/` and `repeat-2/`, 3 answers per sheet: wcat-a, wcat-b, ceiling).
- Every run recounted under today's counting rule (no change from the stored counts). Both judges (Claude, GPT);
  they agree on every verdict in every run except the source flag of ceiling/k01 in repeat-1.
- Command: `stage.py stage --dataset …/data/1x --size 1x --stage 3 --rows wcat-a,wcat-b,ceiling --questions
  k02,k08,k01,k05,k19,k10,k13,k24,k14,k28,k06,k09,k20,k16,k11 --repeat <n>` (a `--repeat` option was added for this;
  it writes fresh trials beside the old ones). Table script: the builder's `noise.py` (reads results.jsonl, blind-map
  and both verdict folders; scores with `memory_r2_report.passes`).
- Wall time: repeat-1 sessions 429 s, judging 29 s; repeat-2 sessions 455 s, judging 30 s.
- Sizes: `repeat-1/` 230 MB, `repeat-2/` 230 MB, each stage folder about 420 KB. /home had 6.9 GB free after.
- Gates in both repeats: G1 mechanics, G2 leaks, G3 parity pass; both judges agree on all 45 verdicts.

## Does the closed network change anything?

No sign of it.

- **Same command, same output.** wcat-b/k13 and k19, open against joint: where the agent ran the same command, the
  output length is identical (`wcat` 4,393 characters, `wcat show document:208` 1,479, `wcat search all 'резервный
  эквайринг' --compact` 2,751). The extra calls in the joint run are different queries the agent chose.
- **k13 across the four runs** (wcat-b): open 2 calls, joint 8, repeat-1 4, repeat-2 4, all with the right answer. The
  repeats are on the closed network too, so the 8 is the agent's choice that day, not a missing path.
- **No network errors in tool output.** No `ENOTFOUND`, `EAI_AGAIN`, `fetch failed`, `getaddrinfo`, `ECONNREFUSED`,
  update or npm notices in any tool message of wcat-a, wcat-b or the ceiling, in either the open or the closed runs.
- **What the proxy refused** is Hermes' own start-up traffic, the same in every closed run: hermes-agent.nousresearch.com,
  api.github.com, models.dev, raw.githubusercontent.com, openrouter.ai. Only chatgpt.com (the model) went through.
  wcat makes no network call in these sessions.
- **Load does not change wcat's output** (earlier check, `find-1-load-check.json`): 5 identical searches, one at a time
  and five at once, gave byte-identical output.

## Results

The flip column marks a question whose Pass@5 differs between runs. A flip with Acc@10 `YYYY` means the answer was
right every time and only the call count crossed 5.

- Flips on Pass@5: wcat-a 5 of 15, wcat-b 5 of 15, ceiling 9 of 15.
- wcat-b's flips (k11, k13, k16, k19, k24) are call-count flips, except two wrong answers: k11 in the open run and k24
  in repeat-2.

### Scores, judge claude (out of 15)

| Row | Metric | open | joint | repeat-1 | repeat-2 | mean | min–max | closed only: mean, min–max |
|---|---|---:|---:|---:|---:|---:|---|---|
| wcat-a | Pass@5 | 4 | 4 | 3 | 4 | 3.75 | 3–4 | 3.67, 3–4 |
| wcat-a | Pass@5 src | 4 | 4 | 3 | 4 | 3.75 | 3–4 | 3.67, 3–4 |
| wcat-a | Pass@2 | 1 | 1 | 1 | 1 | 1.00 | 1–1 | 1.00, 1–1 |
| wcat-a | Pass@2 src | 1 | 1 | 1 | 1 | 1.00 | 1–1 | 1.00, 1–1 |
| wcat-a | Acc@10 | 11 | 12 | 12 | 12 | 11.75 | 11–12 | 12.00, 12–12 |
| wcat-a | Acc@10 src | 11 | 12 | 12 | 12 | 11.75 | 11–12 | 12.00, 12–12 |
| wcat-b | Pass@5 | 10 | 7 | 10 | 9 | 9.00 | 7–10 | 8.67, 7–10 |
| wcat-b | Pass@5 src | 10 | 6 | 9 | 8 | 8.25 | 6–10 | 7.67, 6–9 |
| wcat-b | Pass@2 | 4 | 4 | 3 | 2 | 3.25 | 2–4 | 3.00, 2–4 |
| wcat-b | Pass@2 src | 4 | 3 | 2 | 1 | 2.50 | 1–4 | 2.00, 1–3 |
| wcat-b | Acc@10 | 11 | 13 | 12 | 11 | 11.75 | 11–13 | 12.00, 11–13 |
| wcat-b | Acc@10 src | 11 | 12 | 11 | 10 | 11.00 | 10–12 | 11.00, 10–12 |
| ceiling | Pass@5 | 10 | 6 | 9 | 7 | 8.00 | 6–10 | 7.33, 6–9 |
| ceiling | Pass@5 src | 10 | 6 | 9 | 7 | 8.00 | 6–10 | 7.33, 6–9 |
| ceiling | Pass@2 | 5 | 1 | 2 | 0 | 2.00 | 0–5 | 1.00, 0–2 |
| ceiling | Pass@2 src | 5 | 1 | 2 | 0 | 2.00 | 0–5 | 1.00, 0–2 |
| ceiling | Acc@10 | 13 | 12 | 11 | 12 | 12.00 | 11–13 | 11.67, 11–12 |
| ceiling | Acc@10 src | 12 | 12 | 11 | 12 | 11.75 | 11–12 | 11.67, 11–12 |

### Scores, judge gpt (out of 15)

| Row | Metric | open | joint | repeat-1 | repeat-2 | mean | min–max | closed only: mean, min–max |
|---|---|---:|---:|---:|---:|---:|---|---|
| wcat-a | Pass@5 | 4 | 4 | 3 | 4 | 3.75 | 3–4 | 3.67, 3–4 |
| wcat-a | Pass@5 src | 4 | 4 | 3 | 4 | 3.75 | 3–4 | 3.67, 3–4 |
| wcat-a | Pass@2 | 1 | 1 | 1 | 1 | 1.00 | 1–1 | 1.00, 1–1 |
| wcat-a | Pass@2 src | 1 | 1 | 1 | 1 | 1.00 | 1–1 | 1.00, 1–1 |
| wcat-a | Acc@10 | 11 | 12 | 12 | 12 | 11.75 | 11–12 | 12.00, 12–12 |
| wcat-a | Acc@10 src | 11 | 12 | 12 | 12 | 11.75 | 11–12 | 12.00, 12–12 |
| wcat-b | Pass@5 | 10 | 7 | 10 | 9 | 9.00 | 7–10 | 8.67, 7–10 |
| wcat-b | Pass@5 src | 10 | 6 | 9 | 8 | 8.25 | 6–10 | 7.67, 6–9 |
| wcat-b | Pass@2 | 4 | 4 | 3 | 2 | 3.25 | 2–4 | 3.00, 2–4 |
| wcat-b | Pass@2 src | 4 | 3 | 2 | 1 | 2.50 | 1–4 | 2.00, 1–3 |
| wcat-b | Acc@10 | 11 | 13 | 12 | 11 | 11.75 | 11–13 | 12.00, 11–13 |
| wcat-b | Acc@10 src | 11 | 12 | 11 | 10 | 11.00 | 10–12 | 11.00, 10–12 |
| ceiling | Pass@5 | 10 | 6 | 9 | 7 | 8.00 | 6–10 | 7.33, 6–9 |
| ceiling | Pass@5 src | 10 | 6 | 8 | 7 | 7.75 | 6–10 | 7.00, 6–8 |
| ceiling | Pass@2 | 5 | 1 | 2 | 0 | 2.00 | 0–5 | 1.00, 0–2 |
| ceiling | Pass@2 src | 5 | 1 | 2 | 0 | 2.00 | 0–5 | 1.00, 0–2 |
| ceiling | Acc@10 | 13 | 12 | 11 | 12 | 12.00 | 11–13 | 11.67, 11–12 |
| ceiling | Acc@10 src | 12 | 12 | 10 | 12 | 11.50 | 10–12 | 11.33, 10–12 |

### Median counted memory calls per session

| Row | open | joint | repeat-1 | repeat-2 |
|---|---:|---:|---:|---:|
| wcat-a | 7 | 6 | 7 | 8 |
| wcat-b | 3 | 5 | 4 | 4 |
| ceiling | 5 | 6 | 4 | 6 |

### Per question, Claude judge (Y = passes, . = fails; order open, joint, repeat-1, repeat-2)

| Row | Question | Pass@5 | Acc@10 | Counted calls | Flips on Pass@5 |
|---|---|---|---|---|---|
| wcat-a | k01 | `.Y.Y` | `YYYY` | 7, 4, 8, 4 | yes |
| wcat-a | k02 | `Y.Y.` | `YYYY` | 4, 8, 4, 6 | yes |
| wcat-a | k05 | `....` | `.YYY` | 10, 7, 10, 10 |  |
| wcat-a | k06 | `....` | `YYYY` | 10, 9, 10, 11 |  |
| wcat-a | k08 | `YYYY` | `YYYY` | 1, 2, 2, 2 |  |
| wcat-a | k09 | `YYYY` | `YYYY` | 5, 5, 5, 4 |  |
| wcat-a | k10 | `....` | `....` | 10, 4, 7, 9 |  |
| wcat-a | k11 | `....` | `YYYY` | 7, 6, 6, 7 |  |
| wcat-a | k13 | `Y...` | `YYYY` | 5, 10, 6, 8 | yes |
| wcat-a | k14 | `....` | `YYYY` | 6, 6, 8, 8 |  |
| wcat-a | k16 | `...Y` | `Y.YY` | 6, 10, 6, 4 | yes |
| wcat-a | k19 | `....` | `YYY.` | 10, 9, 10, 11 |  |
| wcat-a | k20 | `....` | `YYYY` | 10, 10, 10, 9 |  |
| wcat-a | k24 | `.Y..` | `.Y.Y` | 8, 3, 10, 6 | yes |
| wcat-a | k28 | `....` | `....` | 8, 6, 4, 8 |  |
| wcat-b | k01 | `YYYY` | `YYYY` | 4, 4, 4, 4 |  |
| wcat-b | k02 | `YYYY` | `YYYY` | 1, 2, 2, 3 |  |
| wcat-b | k05 | `....` | `.Y..` | 10, 10, 10, 10 |  |
| wcat-b | k06 | `....` | `YYYY` | 7, 7, 9, 10 |  |
| wcat-b | k08 | `YYYY` | `YYYY` | 1, 1, 1, 1 |  |
| wcat-b | k09 | `YYYY` | `YYYY` | 3, 2, 2, 2 |  |
| wcat-b | k10 | `....` | `....` | 4, 4, 4, 4 |  |
| wcat-b | k11 | `.YYY` | `.YYY` | 7, 5, 4, 3 | yes |
| wcat-b | k13 | `Y.YY` | `YYYY` | 2, 8, 4, 4 | yes |
| wcat-b | k14 | `YYYY` | `YYYY` | 3, 5, 3, 4 |  |
| wcat-b | k16 | `Y.Y.` | `YYYY` | 3, 6, 4, 6 | yes |
| wcat-b | k19 | `Y.YY` | `YYYY` | 4, 6, 4, 3 | yes |
| wcat-b | k20 | `YYYY` | `YYYY` | 2, 2, 4, 3 |  |
| wcat-b | k24 | `Y...` | `YYY.` | 5, 7, 6, 9 | yes |
| wcat-b | k28 | `....` | `....` | 1, 2, 3, 6 |  |
| ceiling | k01 | `YYYY` | `YYYY` | 4, 3, 3, 5 |  |
| ceiling | k02 | `Y.YY` | `YYYY` | 5, 8, 3, 5 | yes |
| ceiling | k05 | `.Y..` | `YYYY` | 7, 3, 6, 6 | yes |
| ceiling | k06 | `....` | `...Y` | 9, 11, 10, 9 |  |
| ceiling | k08 | `Y.YY` | `Y.YY` | 2, 11, 3, 3 | yes |
| ceiling | k09 | `..YY` | `YYYY` | 10, 10, 5, 5 | yes |
| ceiling | k10 | `Y.Y.` | `Y.Y.` | 2, 11, 3, 10 | yes |
| ceiling | k11 | `Y...` | `YY.Y` | 5, 6, 12, 7 | yes |
| ceiling | k13 | `Y.Y.` | `YYYY` | 4, 6, 4, 6 | yes |
| ceiling | k14 | `YYY.` | `YYY.` | 2, 2, 2, 11 | yes |
| ceiling | k16 | `YYYY` | `YYYY` | 2, 4, 2, 3 |  |
| ceiling | k19 | `....` | `YY.Y` | 10, 10, 11, 7 |  |
| ceiling | k20 | `....` | `.Y..` | 11, 9, 10, 11 |  |
| ceiling | k24 | `YY.Y` | `YYYY` | 2, 5, 6, 5 | yes |
| ceiling | k28 | `YYYY` | `YYYY` | 5, 4, 3, 4 |  |

## Not measured

- Only 4 runs per row; a mean of 4 at n=15 still has wide error. Sheets held 5, 7 and 3 answers in different runs; the
  earlier review found that sheet size changed 1 verdict in 180.
- The open run used slightly different wording on k08, k09 and k28.
- The rivals were not rerun.
