# Letta's evaluations

Checked 2026-11-29 and 2026-12-02. Letta's posts are vendor posts, so treat their claims as opinion. The facts about
what the posts say were verified on the pages.

## Benchmarking AI Agent Memory: Is a Filesystem All You Need? (2025-08-12)

[letta.com/blog/benchmarking-ai-agent-memory](https://www.letta.com/blog/benchmarking-ai-agent-memory)

- **What it measures.** [LoCoMo](locomo.md) (example items there), answered by **an agent** with file tools over
  one file that holds the conversation history. The tools are `grep`, `search_files`, `open`, `close` and `answer_question`.
- **Rules.** "The agent must start by calling search_files", then keep searching until it answers. There is no call
  budget.
- **Result.** 74.0% with gpt-4o-mini, against Mem0's reported 68.5%. This is self-reported, with "minimal prompt
  tuning".
- **Claim.** "current memory benchmarks may not be very meaningful", and memory is "more about how agents manage
  context than the exact retrieval mechanism used".
- **On Mem0's MemGPT numbers.** Letta "was unable to determine a way to backfill LoCoMo data into MemGPT/Letta without
  significant refactoring", and Mem0 "did not respond".
- **What we took.**
  - A raw export searched with grep is a strong baseline. We keep it as the **ceiling row**, never ranked.
  - The archive must be big enough that reading everything is not possible.

## Letta Leaderboard (2025-05-29)

[letta.com/blog/letta-leaderboard](https://www.letta.com/blog/letta-leaderboard)

- **What it measures.** How well a model manages memory inside Letta, in three tasks: memory read (core and archival),
  write and update.
- **Data.** The questions "are completely fictional, thus not available to the agent otherwise". That rules out
  contamination by design.
- **Judge.** "a prompted GPT-4.1 to grade the agent response and the ground-truth answer, following SimpleQA". "We add
  a penalty for extraneous memory operations."
- **Cost reported.** A score-versus-cost chart, in dollars per model.
- **Not reported:** reruns and judge agreement.
- **What we took.** Fictional data against contamination. Count extra memory operations against the score, which our
  call budget does.

## FrontierMemory (2026)

[letta-ai/frontiermemory](https://github.com/letta-ai/frontiermemory). Secondary for the details below.

- **What it measures.** 800 agent trajectories over 15 tasks adapted from public coding and knowledge-work tasks.
  A memory agent writes a folder of memory over 6 hours. Tasks are graded by verifiers against a no-memory control.
- **Versioning.** Two third-party pages, [The New Stack](https://thenewstack.io/letta-frontiermemory-agent-harness-benchmark/)
  and [BenchLM](https://benchlm.ai/benchmarks/frontiermemory), report two things. The corpus changed on 2026-10-29, so
  v1.0 and v1.1 scores are not comparable. The score is averaged over 3 runs. We have not checked either point against
  Letta's own pages.
- **What we took.** Version the question set, and never compare scores across versions.
