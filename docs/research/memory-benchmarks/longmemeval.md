# LongMemEval

Checked 2026-11-29 and 2026-12-02. Everything here is verified unless a line says otherwise.

- Paper: Wu et al., "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory", ICLR 2025,
  [arXiv 2410.10813](https://arxiv.org/html/2410.10813)
- Code: [xiaowu0162/LongMemEval](https://github.com/xiaowu0162/LongMemEval)
- Data: [longmemeval-cleaned on Hugging Face](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned)
- Project page: [xiaowu0162.github.io/long-mem-eval](https://xiaowu0162.github.io/long-mem-eval/)

## What it measures

It tests whether a chat assistant remembers what a user told it across many past sessions. Five abilities are tested:

- information extraction;
- multi-session reasoning;
- temporal reasoning;
- knowledge updates;
- abstention, which means saying the answer is not there.

## Data

- **500 questions in seven types.** The counts, confirmed by counting `longmemeval_oracle.json` on 2026-12-02, are 70 single-session-user, 56 single-session-assistant, 30
  single-session-preference, 133 multi-session, 78 knowledge-update and 133 temporal-reasoning. 30 of them are
  abstention variants, marked `_abs`.
- **Three haystack sizes.**
  - S has about 115k tokens and about 40 sessions per question.
  - M has 500 sessions and about 1.5M tokens.
  - Oracle has only the evidence sessions.
- **How the sessions were written.**
  - User facts come from attribute lists.
  - Evidence sessions were written by self-chat, with the user stating the fact **indirectly**.
  - The evidence was inserted among filler: 25% ShareGPT, 25% UltraChat and 50% simulated sessions. The filler looks
    like the evidence but does not contradict it.
- **The 2025-09 cleanup.** The authors "further cleaned up the history sessions to prevent interference on answer
  correctness". The cleaned set is on Hugging Face, with a linked change log.

## Example items

These come from `longmemeval_oracle.json` in the cleaned dataset, read on 2026-12-02. Ids are given so you can find
them.

| Type | Id | Question | Answer | `question_date` |
|---|---|---|---|---|
| single-session-user | `e47becba` | What degree did I graduate with? | Business Administration | 2023/05/23 (Tue) 19:11 |
| knowledge-update | `6a1eabeb` | What was my personal best time in the charity 5K run? | 25 minutes and 50 seconds (or 25:50) | 2023/06/01 (Thu) 00:58 |
| multi-session | `0a995998` | How many items of clothing do I need to pick up or return from a store? | 3 | 2023/02/15 (Wed) 19:47 |
| temporal-reasoning | `gpt4_2655b836` | What was the first issue I had with my new car after its first service? | GPS system not functioning correctly | 2023/04/10 (Mon) 23:07 |
| abstention | `0862e8bf_abs` | What is the name of my hamster? | You did not mention this information. You mentioned your cat Luna but not your hamster. | 2023/05/22 (Mon) 13:42 |

## Scoring and judges

- **The judge.** It is gpt-4o-2024-08-06, and it answers yes or no. Each type has its own prompt
  ([evaluate_qa.py](https://github.com/xiaowu0162/LongMemEval/blob/main/src/evaluation/evaluate_qa.py)):
  - Default: "If the response only contains a subset of the information required by the answer, answer no." So there
    is no partial credit.
  - Temporal: "do not penalize off-by-one errors for the number of days".
  - Knowledge update: correct "as long as the updated answer is the required answer".
  - Preference: graded against a rubric, and "The model does not need to reflect all the points in the rubric."
  - Abstention: correct if the model "correctly identifies the question as unanswerable".
- **Agreement with humans.** The judge was checked against experts on 30 questions per type, for two answer models.
  Average agreement is 0.98 on GPT-4o answers and 0.97 on Llama-3.1-8B answers (paper, Table 6). The weakest types are
  preference and abstention, both 0.90 on Llama answers.
- **Retrieval metrics.** Recall@k and NDCG@k are measured at k = 5 and 10, separately from QA accuracy.

## How it checks itself

- Experts filtered and rewrote all the questions. About 5% of the LLM-proposed candidates were kept.
- About 70% of sessions were human-edited. The edits checked three things: the evidence is present, no other evidence
  leaks in, and the session ends cleanly. Three NLP researchers did this, for about 400 hours.
- **Every question has a date.** `question_date` is later than the last session. The reading prompt puts
  `Current Date: {question_date}` before the question, and each history block starts with `Session Date:`
  ([run_generation.py](https://github.com/xiaowu0162/LongMemEval/blob/main/src/generation/run_generation.py)).
- **The oracle set is the ceiling.** GPT-4o scores 0.870 on it, and 0.924 with Chain-of-Note, a prompt that first
  writes notes on each session.
- **Not reported:** agreement between annotators on the gold answers, variance across runs, contamination, and cost.

## Known criticism

- An independent audit by LazyMem had 3 experts check judge labels
  ([arXiv 2607.22690, App. F.2](https://arxiv.org/html/2607.22690)). On LongMemEval the judge agreed 97.4%, with false
  positives and false negatives balanced.
- APDMem re-checked the judge: 119 of 120, κ = 0.98, on a sample loaded with cases the judge marked wrong
  ([2610.02472](https://arxiv.org/pdf/2610.02472)). Secondary: seen in a snippet only.
- Zep prefers LongMemEval to LoCoMo because it has knowledge-update and temporal questions
  ([Zep post](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/), opinion).

## Results worth knowing

- Long-context models lose 30% to 60% going from oracle to S. Commercial assistants reach only 30% to 70% (project
  page).
- Session decomposition, fact-augmented keys and time-aware query expansion each help retrieval (paper, findings 1–4).

## What we took from it

- The date on every question, given to the agent ([validation practices](validation-practices.md#data-and-gold-answers)).
- A strict default judge, where a subset of the answer is wrong and the latest value wins for updates. Our judge rules
  follow it.
- The oracle row, which is our "answer handed over" gate.
