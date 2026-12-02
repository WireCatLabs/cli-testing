# Newer memory benchmarks (2025–2026)

Checked 2026-11-29 and 2026-12-02. Each item says how deeply it was read.

## Call budget (2605.07313)

[arXiv 2605.07313](https://arxiv.org/html/2605.07313). Verified, full text.

- **The only memory benchmark we found that sets a call budget.** It counts memory calls per question, with **B = 2**
  as the main setting and B = 3 and B = 5 as checks. The budget is applied after the run, so the run is not cut short.
  An answer that is correct but used more calls fails.
- **Scale.** Scale is tested by growing the noise from 4.2k to 1.03M tokens and keeping the evidence fixed. Whole
  conversations serve as noise.
- **Judge.** gpt-4o-mini at temperature 0. It sees only the question, the gold answer and the response.
- **Metrics.**
  - Pass@B;
  - P90 calls per question;
  - a failure split: over budget against wrong within budget.
- **Its claim.** The same score can hide different failures. A claim must name the agent, the interface, the scale
  range and the budget.
- **What we took.** Our Pass@2 and Pass@5 with source come from here. Our hard stop at 10 calls only caps cost.

## Recall to Forgetting (2604.20006)

[arXiv 2604.20006](https://arxiv.org/html/2604.20006v1), v1 2026-04-21. Verified, full text. It has the strongest
judge design we found.

- **Judges.** Three judges from three vendors, GPT-4.1, Claude Haiku 4.5 and Gemini 2.5 Flash. Each gives yes or no
  per criterion, and the majority decides. Temperature is 0. Failed parses are retried. If all judges fail, the answer
  counts as incorrect.
- **Criteria.** Every question has atomic criteria of two kinds: facts that must appear and outdated facts that must
  not appear.
- **Partial credit.** `FAMA = max(0, MPA − λ·(1 − FAA))`, with λ set per question.
- **Human check.** 3 annotators labelled 100 criteria, sampled by judge-vote pattern. The judges agreed with them
  88.3% on average: 96.0% where all judges said yes, down to 82.7% where they split. The humans agreed with each other
  93–95% (κ 0.86–0.90). The judges agreed with each other at κ > 0.80.
- **What we took.** Required and forbidden parts in every key. Sample human checks where the judges disagree.

## Ground Truth First (2607.21962)

[arXiv 2607.21962](https://arxiv.org/abs/2607.21962), 2026-07. Read as an abstract only.

- **Facts come first.** The text is rendered from the facts, so "gold answers are script-valid by construction and
  separately validated for answerability". A "fidelity verifier confirms every planted fact".
- **Reruns and judging.** Three replicates, with "complete cross-family re-judging", reported with an exact p = 0.031.
- **Controls.** A no-memory control and a full-history baseline.
- **Rankings flip with history length.** The best system at three weeks is not the best at nine.
- **What we took.** It supports our event ledger, where keys are picked after the text is written, and our reporting
  of each size separately.

## AMA-Bench (2602.22769)

[arXiv 2602.22769](https://arxiv.org/html/2602.22769v4). Verified in part.

- **Gold check.** "each annotated trajectory undergoes a cross-review sanity check by a second annotator".
- **Judge.** Qwen3-32B, cross-checked against several closed models in App. C, which we did not read. The 92.67%
  agreement on 300 samples was seen in a search snippet only.
- **Baselines.** They use their authors' default settings, and "the memory state is not updated across queries".

## Judge checks in other 2026 papers

These were seen in search snippets only. Read the paper before quoting.

- IFCMemoryBench ([2607.26072](https://arxiv.org/html/2607.26072)): 38 of 40 agreement, κ = 0.90.
- APDMem ([2610.02472](https://arxiv.org/pdf/2610.02472)): it re-checked the LongMemEval judge at 119 of 120, κ = 0.98.
- PersistBench ([2602.01146](https://arxiv.org/html/2602.01146v2)): about 100 human-annotated samples.

## ConvoMem (2511.10523)

[arXiv 2511.10523](https://arxiv.org/abs/2511.10523). Verified, abstract.

- Full context "excels for the first 30 conversations, remains viable … up to 150". Below that size, a memory layer
  must beat plain long context to matter.

## Memory Tax (2610.34073)

[arXiv 2610.34073](https://arxiv.org/abs/2610.34073), 2026-10. Verified for the abstract claim only.

- Many memory systems do worse than naive RAG, because their processing removes evidence. Keep a plain search
  baseline in every comparison.

## LazyMem audit (2607.22690)

[arXiv 2607.22690](https://arxiv.org/html/2607.22690), App. F.2. Verified.

- 3 experts audited 5,068 judge labels. On LoCoMo the judge agreed 92.2%, with 293 false negatives against 1 false
  positive. On LongMemEval it agreed 97.4%, balanced. The audit also found 19 LoCoMo gold errors in 314 questions.
- It shows that a strict judge and a lenient judge fail in opposite directions, so test both.
