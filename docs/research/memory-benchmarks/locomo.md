# LoCoMo

Checked 2026-11-29 and 2026-12-02. Everything here is verified unless a line says otherwise.

- Paper: Maharana et al., "Evaluating Very Long-Term Conversational Memory of LLM Agents", ACL 2024,
  [arXiv 2402.17753](https://arxiv.org/html/2402.17753)
- Code and data: [snap-research/locomo](https://github.com/snap-research/locomo), file `data/locomo10.json`
- Audit: [dial481/locomo-audit](https://github.com/dial481/locomo-audit)

## What it measures

It tests recall over very long two-person conversations: single facts, facts joined across sessions, dates and
order, world knowledge mixed with the dialogue, and questions with no answer (adversarial).

## Data

- **What the paper describes.** 50 conversations of about 300 turns and 9.2k tokens each, with up to 35 sessions.
- **What everyone scores.** The released `locomo10.json` has 10 conversations and 1,986 questions. Mem0 measured about
  26k tokens per conversation.
- **How it was generated.**
  - Two gpt-3.5-turbo agents with personas taken from MSC.
  - A temporal event graph of up to 25 events over 6 to 12 months.
  - Shared images.
  - Humans edited about 15% of turns and removed or replaced about 19% of images.
- **Released counts.**
  - The categories are single-hop, multi-hop, temporal, open-domain and adversarial: 841, 282, 321, 96 and 446.
  - The file stores categories as numbers 1–5, not names. Counting the file (2026-12-02) gives 282 items in 1,
    321 in 2, 96 in 3, 841 in 4 and 446 in 5. So 1 is multi-hop, 2 temporal, 3 open-domain, 4 single-hop and 5
    adversarial. That order differs from the paper's list, which is why harnesses sometimes mislabel the
    categories.

## Example items

These come from `locomo10.json`, conversation 0, read on 2026-12-02. There is one item per category number.

| `category` | Question | Answer | Evidence |
|---|---|---|---|
| 1 (multi-hop) | What did Caroline research? | Adoption agencies | D2:8 |
| 2 (temporal) | When did Caroline go to the LGBTQ support group? | 7 May 2023 | D1:3 |
| 3 (open-domain) | What fields would Caroline be likely to pursue in her educaton? | Psychology, counseling certification | D1:9, D1:11 |
| 4 (single-hop) | What did the charity race raise awareness for? | mental health | D2:2 |
| 5 (adversarial) | What did Caroline realize after her charity race? | none. `adversarial_answer`: self-care is important | D2:3 |

The typo "educaton" is in the dataset. The category 3 item is one that
[snap-research/locomo#27](https://github.com/snap-research/locomo/issues/27) reports as wrong: the transcript says
"counseling and mental health", not psychology or a certification.

## Scoring and judges

- **The paper.** F1 on normalised answers, with no LLM judge. A human baseline is reported (overall F1 87.9), but the
  paper does not say how it was collected. Each model ran once, at temperature 0.
- **Later harnesses.** They use an LLM judge, the "J" score. The most quoted one, Mem0's, is lenient (see
  [Mem0](mem0.md)). It accepts one correct item out of a list, dates within 14 days and durations within 50%. Its
  answer prompt also forbids "not mentioned".

## How it checks itself

- Annotators edited turns and images. The paper gives no annotator count and no agreement figure.
- Adversarial questions should be flagged "as unanswerable". The paper describes no separate check of those labels.
- No reruns, no contamination check, no cost.

## Known criticism

- **The answer key.**
  - [locomo-audit](https://github.com/dial481/locomo-audit) found 99 of 1,540 answers wrong (6.4%), so the best
    possible score is 93.57%.
  - [snap-research/locomo#27](https://github.com/snap-research/locomo/issues/27), opened 2025-12-06 and still open,
    lists label errors with the transcript line that contradicts each one. The count of 29 errors comes from a
    secondary source and was not checked.
  - We found no reply from Snap (search, 2026-12-02).
- **The lenient judge.** It accepted 62.81% of vague-but-on-topic wrong answers and 10.61% of specific wrong answers
  (locomo-audit). Penfield Labs' write-up of the audit
  ([dev.to](https://dev.to/penfieldlabs/we-audited-locomo-64-of-the-answer-key-is-wrong-and-the-judge-accepts-up-to-63-of-intentionally-33lg))
  is by a memory vendor, so treat it as opinion.
- **A strict judge fails in the other direction.** LazyMem had 3 experts audit 5,068 labels
  ([2607.22690](https://arxiv.org/html/2607.22690), App. F.2). The strict LoCoMo judge agreed 92.2%, with 293 false
  negatives against 1 false positive. The audit also found 19 gold errors in 314 questions.
- **It is short enough to fit in context.** Mem0's own paper has full context at J 72.90% against Mem0 at 66.88%. Zep
  makes the same point (opinion).
- **No knowledge-update questions**, and speaker-attribution and ambiguity errors (Zep, opinion).
- **Almost every harness drops the 446 adversarial questions.** Mem0's paper says "ground truth answers were
  unavailable".

## Results worth knowing

- Letta's agent with plain file tools scores 74.0% with gpt-4o-mini, self-reported (see [Letta](letta.md)).
- Vendor numbers on LoCoMo cannot be compared with each other. They use different judges, answer prompts and top-k.
  Mem0's own number uses top-200 retrieval.

## What we took from it

- Test the judge with planted answers before scoring: a vague wrong one, a specific wrong one, and a correct
  paraphrase.
- Keep unanswerable questions and score them.
- Never put dataset facts, such as years, in the answer prompt.
