# Mem0's evaluations

Checked 2026-11-29 and 2026-12-02. The paper and the harness were verified. Vendor pages are opinion.

- Paper: Chhikara et al., "Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory",
  [arXiv 2504.19413](https://arxiv.org/html/2504.19413) (2025-04)
- Harness: [mem0ai/memory-benchmarks](https://github.com/mem0ai/memory-benchmarks), with prompts in
  [prompts.py at 4b61c5d](https://github.com/mem0ai/memory-benchmarks/blob/4b61c5d31b9c668a12b4f5e78064248a02c82d2b/benchmarks/locomo/prompts.py)
- Research page: [mem0.ai/research](https://mem0.ai/research) (opinion)
- Advice page: [How to read memory benchmarks](https://mem0.ai/library/agent-memory/how-to-read-memory-benchmarks),
  2026-10-08 (opinion)

## The paper

- **What it measures.** [LoCoMo](locomo.md) (example items there) without the adversarial category, which was dropped because "ground truth answers were
  unavailable".
- **Rivals.** Full context, RAG at k = 1 or 2, OpenAI memory, Zep, LangMem and MemGPT.
- **Judge.** An LLM judge adapted from the MemGPT paper. The prompt says: "you should be generous with your grading".
  The judge model is not named.
- **Runs.** "10 independent runs for each method on the entire dataset", reported as mean ± 1 standard deviation, at
  temperature 0.
- **Cost reported.**
  - Latency at p50 and p95, split into search and total. Mem0 search is 0.148 / 0.200 s, total 0.708 / 1.440 s.
    Full-context total is 9.870 / 17.117 s.
  - Tokens per question, counted with tiktoken `cl100k_base`: Mem0 about 1.8k against about 26k for full context.
- **Results worth knowing.** Full context reaches J 72.90%, and Mem0 66.88%. The paper's own data shows that LoCoMo
  fits in context.
- **How rivals were set up.** The authors set up every rival themselves, without the vendors.
  - OpenAI memory was given "intentionally granting the OpenAI approach privileged access".
  - Zep is described only as run on "their platform version".
  - The paper says Zep's immediate retrieval "often failed" and worked better hours later. This hints at asynchronous
    ingestion, which the paper did not test.

## The public harness

- The answer prompt says "NEVER say "not specified", "not mentioned", "no record"". It also says "All events occurred
  in 2022-2024 ... Never output 2025 or 2026". These are dataset facts placed in the prompt.
- The judge is lenient:
  - "If the generated answer includes AT LEAST ONE correct item from the gold answer's list, mark CORRECT".
  - "Dates within 14 days of each other are CORRECT. Durations within 50% are CORRECT".
  - With evidence, it may accept an answer that "diverges from the gold answer".
- Retrieval uses top-k 200, with cutoffs at 10, 20, 50 and 200.
- The same harness is used for LongMemEval and BEAM numbers on the research page.

## 2026 numbers and advice

- The research page claims 92.5 on LoCoMo and 94.4 on LongMemEval, at "~6,900" tokens against "25,000+" for full
  context. The page has no setup details and no caveats.
- The advice page asks readers to do the following:
  - "Run two judge models and treat answers they disagree on as uncertain";
  - "Break the reference into atomic facts";
  - "run more than once, and report the spread rather than the best run";
  - use McNemar, a paired test on the same questions;
  - "Compare scores only within one setup".
- The same page describes its own LoCoMo 92.5% as a "single pass", with a gpt-4o answerer and judge at top-200
  retrieval.

## Disputes

- **Zep against Mem0 (2025-05).** Zep says Mem0 ran Zep wrong: both speakers went in as "user", timestamps went into
  the text instead of `created_at`, and searches ran in sequence. Mem0's CTO answered in
  [zep-papers#5](https://github.com/getzep/zep-papers/issues/5) that Zep's own 84% included the adversarial category.
  Zep corrected its number to 75.14% ± 0.17 over 10 runs. Details are in [Zep](zep.md).
- **Letta against Mem0 (2025-08).** Letta "was unable to determine a way to backfill LoCoMo data into MemGPT/Letta
  without significant refactoring", and Mem0 "did not respond" ([Letta](letta.md), opinion).
- **The platform stored the wrong dates (2026).** In [mem0#3944](https://github.com/mem0ai/mem0/issues/3944), opened
  2026-01-28, a user got an "LLM score is around 0.20" on LoCoMo, because the stored memories were dated "early
  January 2026" instead of the dataset dates. The issue was closed 2026-03-27 with "this issue is fixed now", and no
  fix is described.

## What we took from it

- Never copy a lenient judge or put dataset facts in a prompt.
- **Check that a memory stored the record dates, not the build date.** This is on our list
  ([validation practices](validation-practices.md#contestant-health-and-configuration)).
- **Mem0's add is "ADD-only; memories accumulate"**
  ([docs](https://docs.mem0.ai/core-concepts/memory-operations/add), read 2026-11-30). So a benchmark must not expect
  Mem0 to resolve conflicts when records are added.
- Report latency and tokens per question next to accuracy, as the paper does.
