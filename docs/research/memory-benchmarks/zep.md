# Zep's evaluations

Checked 2026-11-29 and 2026-12-02. The paper and the GitHub issue were verified. The blog is opinion.

- Paper: Rasmussen et al., "Zep: A Temporal Knowledge Graph Architecture for Agent Memory",
  [arXiv 2501.13956](https://arxiv.org/html/2501.13956) (2025-01)
- Blog: [Lies, Damn Lies, & Statistics: Is Mem0 Really SOTA in Agent Memory?](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/),
  published 2025-05-06, updated 2026-06-03 (opinion)
- Issue: [getzep/zep-papers#5](https://github.com/getzep/zep-papers/issues/5)

## The paper

- **What it measures.**
  - DMR, taken from MemGPT: 500 conversations of 5 sessions with up to 12 messages each, single fact retrieval.
  - [LongMemEval](longmemeval.md) S. Example items are on that page.
- **Zep criticises its own DMR set.** "each conversation contains only 60 messages", and it uses "single-turn,
  fact-retrieval questions".
- **Judge.** GPT-4o with LongMemEval's per-type prompts on LongMemEval. The DMR judge is not named.
- **Cost reported.** Mean latency, its interquartile range (the spread of the middle half) and context tokens: about
  115k for full context against about 1.6k for Zep. Latency was measured from "a consumer laptop from a residential
  location in Boston, MA".
- **Runs.** The run count is not stated. The top-10 and top-20 retrieval settings conflict inside the paper.
- **Rivals.** MemGPT could not be reproduced ("insufficient methodological details") and could not run on
  LongMemEval at all.

## The rebuttal of Mem0 and its correction

- **Claim.** Mem0's paper configured Zep wrong in three ways:
  - both speakers were sent with the user role;
  - timestamps went into the message text instead of the `created_at` field;
  - searches ran in sequence instead of in parallel, which inflated latency.
- **Correction.** Zep first claimed 84%. In [zep-papers#5](https://github.com/getzep/zep-papers/issues/5) on
  2025-05-08, Mem0's CTO showed that the 84% included the adversarial category, and gave 58.44% ± 0.20 for
  categories 1–4. Zep admitted the error. Its post now reads: "Zep's corrected result is 75.14% +/- 0.17, with Zep
  outperforming Mem0 by 10%". The issue was closed for inactivity after Zep asked Mem0 to share its data.
- **A half-done fix.** The post's subtitle still says "24%" while the body says 10% (checked 2026-12-02).
- **Caveats in the post.** One reads: "Zep's latency was measured from AWS us-west-2 with transit through a NAT setup".
  The post also admits that one latency comparison "isn't an apples-to-apples comparison".

## What we took from it

- **Every number gets its run count and spread.** Zep's ± 0.17 over 10 runs is the right form.
- **Run each rival as its docs say.** Roles, timestamps in the right field, and parallel calls where the client allows
  them.
- **A correction is visible and complete.** Fix the headline too, not only the body.
